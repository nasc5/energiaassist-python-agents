import asyncio
import hashlib
import hmac
import json
import os
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor

# Configure an isolated database before importing application modules.
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "")
os.environ["WEBHOOK_TOKEN"] = "webhook-test-secret"
os.environ["ENERGIAASSIST_DB"] = str(
    tempfile.gettempdir() + f"/energiaassist-test-{uuid.uuid4().hex}.sqlite3"
)

from fastapi.testclient import TestClient

from projects.energiaassist.app import worker
from projects.energiaassist.app.database import IS_POSTGRES

import projects.energiaassist.app.main as agent_module
from projects.energiaassist.app.main import app



def clear_outbox():
    with agent_module.db() as con:
        con.execute("DELETE FROM outbox_events")


def test_chat_greeting_and_history():
    with TestClient(app) as client:
        r=client.post('/agent/chat',json={'session_id':'s1','message':'Olá'})
        assert r.status_code==200 and 'Olá' in r.json()['answer']
        h=client.get('/sessions/s1').json()
        assert len(h['messages'])==2


def test_webhook_is_durably_queued_and_idempotent():
    clear_outbox()
    body={'event_id':f'event-{uuid.uuid4().hex}','sender':'contact-1','text':'Preciso registrar solicitação'}
    with TestClient(app) as client:
        a=client.post('/webhooks/messages',headers={'x-webhook-token':'webhook-test-secret'},json=body)
        b=client.post('/webhooks/messages',headers={'x-webhook-token':'webhook-test-secret'},json=body)
        assert a.status_code==202 and a.json()['status']=='queued'
        assert b.status_code==202 and b.json()['duplicate'] is True
    with agent_module.db() as con:
        row=con.execute("select status,message_text from outbox_events where event_id=?",(body['event_id'],)).fetchone()
        assert row['status']=='pending' and row['message_text']==body['text']
        con.execute('DELETE FROM outbox_events WHERE event_id=?',(body['event_id'],))


def test_whatsapp_webhook_verification(monkeypatch):
    monkeypatch.setenv('WHATSAPP_VERIFY_TOKEN','verify-secret')
    with TestClient(app) as client:
        r=client.get('/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=verify-secret&hub.challenge=123456')
        assert r.status_code==200 and r.text=='123456'


def test_webhook_rejects_missing_or_invalid_token():
    body={'event_id':'event-secure-123','sender':'contact-2','text':'Preciso de ajuda'}
    with TestClient(app) as client:
        assert client.post('/webhooks/messages',json=body).status_code==401
        assert client.post('/webhooks/messages',headers={'x-webhook-token':'wrong'},json=body).status_code==401


def test_whatsapp_signature_validation(monkeypatch):
    monkeypatch.setenv('WHATSAPP_APP_SECRET','meta-test-secret')
    monkeypatch.setenv('WEBHOOK_TOKEN','webhook-test-secret')
    payload={'entry':[{'changes':[{'value':{'messages':[{'from':'5511999999999','id':'wamid.signature-test','text':{'body':'Olá'}}]}}]}]}
    raw=json.dumps(payload,separators=(',',':')).encode()
    signature='sha256='+hmac.new(b'meta-test-secret',raw,hashlib.sha256).hexdigest()
    with TestClient(app) as client:
        r=client.post('/webhooks/whatsapp',content=raw,headers={'content-type':'application/json','x-hub-signature-256':signature})
        assert r.status_code==202, r.text
        bad=client.post('/webhooks/whatsapp',content=raw,headers={'content-type':'application/json','x-hub-signature-256':'sha256=invalid'})
        assert bad.status_code==401
    with agent_module.db() as con:
        con.execute('DELETE FROM outbox_events WHERE event_id=?',('wamid.signature-test',))


def test_worker_claims_and_processes_outbox_event(monkeypatch):
    clear_outbox()
    async def fake_agent(message, session_id):
        return 'Resposta processada', 'test'
    monkeypatch.setattr(worker, 'run_agent', fake_agent)
    body={'event_id':'event-worker-123','sender':'contact-3','text':'Olá'}
    with TestClient(app) as client:
        response=client.post('/webhooks/messages',headers={'x-webhook-token':'webhook-test-secret'},json=body)
        assert response.status_code==202
    event=worker.claim_one()
    assert event and event['event_id']==body['event_id']
    asyncio.run(worker.process(event))
    with agent_module.db() as con:
        row=con.execute("select status,attempts from outbox_events where event_id=?",(body['event_id'],)).fetchone()
        messages=con.execute("select content from messages where session_id=?",(response.json()['session_id'],)).fetchall()
    assert row['status']=='delivered' and row['attempts']==1
    assert [m['content'] for m in messages]==['Olá','Resposta processada']


def test_worker_reclaims_expired_lease():
    clear_outbox()
    with TestClient(app), agent_module.db() as con:
            if IS_POSTGRES:
                con.execute("""insert into outbox_events
                    (event_id,sender,session_id,message_text,status,attempts,locked_until)
                    values(?,?,?,?, 'processing',1,CURRENT_TIMESTAMP - INTERVAL '1 minute')""",
                    ('event-expired-123','sender','session','Olá'))
            else:
                con.execute("""insert into outbox_events
                    (event_id,sender,session_id,message_text,status,attempts,locked_until)
                    values(?,?,?,?, 'processing',1,datetime('now','-1 minute'))""",
                    ('event-expired-123','sender','session','Olá'))
    claimed=worker.claim_one()
    assert claimed and claimed['event_id']=='event-expired-123' and claimed['attempts']==2



def test_readiness_and_prometheus_metrics():
    with TestClient(app) as client:
        ready=client.get('/ready')
        assert ready.status_code==200 and ready.json()['status']=='ready'
        client.get('/health')
        metrics=client.get('/metrics/')
        assert metrics.status_code==200
        assert 'energiaassist_http_requests_total' in metrics.text


def test_concurrent_workers_claim_distinct_events():
    clear_outbox()
    prefix='parallel-'+uuid.uuid4().hex
    with agent_module.db() as con:
        for index in range(8):
            con.execute(
                "INSERT INTO outbox_events(event_id,sender,session_id,message_text) VALUES(?,?,?,?)",
                (f'{prefix}-{index}','sender','session','Olá'),
            )
    with ThreadPoolExecutor(max_workers=8) as pool:
        claimed=list(pool.map(lambda _: worker.claim_one(),range(8)))
    ids=[event['event_id'] for event in claimed if event]
    assert len(ids)==8
    assert len(set(ids))==8


def test_schema_migration_is_versioned_and_queue_metrics_are_exposed():
    with TestClient(app) as client:
        with agent_module.db() as con:
            rows=con.execute("SELECT version,name FROM schema_migrations ORDER BY version").fetchall()
        assert rows and rows[0]["version"] == 1
        assert rows[0]["name"] == "initial_shared_schema"
        metrics=client.get("/metrics/").text
        assert "energiaassist_outbox_events" in metrics
        assert 'status="pending"' in metrics
        assert 'status="dead"' in metrics
