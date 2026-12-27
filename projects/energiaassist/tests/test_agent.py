import os, uuid, hashlib, hmac, json
os.environ['WEBHOOK_TOKEN']='webhook-test-secret'
os.environ['ENERGIAASSIST_DB']=f'/tmp/energiaassist-test-{uuid.uuid4().hex}.sqlite3'
from fastapi.testclient import TestClient
from projects.energiaassist.app.main import app
import projects.energiaassist.app.main as agent_module
agent_module.DB = __import__("pathlib").Path(os.environ["ENERGIAASSIST_DB"])
def test_chat_greeting_and_history():
    with TestClient(app) as client:
        r=client.post('/agent/chat',json={'session_id':'s1','message':'Olá'})
        assert r.status_code==200 and 'Olá' in r.json()['answer']
        h=client.get('/sessions/s1').json()
        assert len(h['messages'])==2
def test_webhook_idempotency():
    body={'event_id':'event-12345','sender':'contact-1','text':'Preciso registrar solicitação'}
    with TestClient(app) as client:
        a=client.post('/webhooks/messages',headers={'x-webhook-token':'webhook-test-secret'},json=body).json()
        b=client.post('/webhooks/messages',headers={'x-webhook-token':'webhook-test-secret'},json=body).json()
        assert a['reply']==b['reply'] and b['duplicate'] is True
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
    payload={'entry':[{'changes':[{'value':{'messages':[{'from':'5511999999999','id':'wamid.signature-test','text':{'body':'Olá'}}]}}]}]}
    raw=json.dumps(payload,separators=(',',':')).encode()
    signature='sha256='+hmac.new(b'meta-test-secret',raw,hashlib.sha256).hexdigest()
    with TestClient(app) as client:
        r=client.post('/webhooks/whatsapp',content=raw,headers={'content-type':'application/json','x-hub-signature-256':signature,'x-webhook-token':'webhook-test-secret'})
        assert r.status_code==200, r.text
        bad=client.post('/webhooks/whatsapp',content=raw,headers={'content-type':'application/json','x-hub-signature-256':'sha256=invalid'})
        assert bad.status_code==401


def test_webhook_returns_accepted_for_event_already_processing():
    body={'event_id':'event-processing-123','sender':'contact-3','text':'Preciso de ajuda'}
    with agent_module.db() as con:
        con.execute("insert into events(event_id,response,status) values(?,?,?)",(body['event_id'],'{}','processing'))
    with TestClient(app) as client:
        response=client.post('/webhooks/messages',headers={'x-webhook-token':'webhook-test-secret'},json=body)
        assert response.status_code==202

def test_webhook_reclaims_expired_processing_lease(monkeypatch):
    body={'event_id':'event-expired-lease-123','sender':'contact-4','text':'Olá'}
    async def fake_agent(message, session_id):
        return 'Resposta recuperada', 'deterministic_tools'
    monkeypatch.setattr(agent_module, 'run_agent', fake_agent)
    with agent_module.db() as con:
        con.execute("""INSERT INTO events
            (event_id,response,status,created_at,updated_at,lease_expires_at)
            VALUES(?, '{}', 'processing', datetime('now','-10 minutes'),
                   datetime('now','-10 minutes'), datetime('now','-1 minute'))""",
            (body['event_id'],))
    with TestClient(app) as client:
        response=client.post('/webhooks/messages',
            headers={'x-webhook-token':'webhook-test-secret'},json=body)
        assert response.status_code==200, response.text
        assert response.json()['reply']=='Resposta recuperada'
    with agent_module.db() as con:
        event=con.execute('select status,lease_expires_at from events where event_id=?',
            (body['event_id'],)).fetchone()
        assert event['status']=='completed'
        assert event['lease_expires_at'] is None


def test_webhook_does_not_reclaim_active_processing_lease():
    body={'event_id':'event-active-lease-123','sender':'contact-5','text':'Olá'}
    with agent_module.db() as con:
        con.execute("""INSERT INTO events
            (event_id,response,status,created_at,updated_at,lease_expires_at)
            VALUES(?, '{}', 'processing', CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,
                   datetime('now','+5 minutes'))""",(body['event_id'],))
    with TestClient(app) as client:
        response=client.post('/webhooks/messages',
            headers={'x-webhook-token':'webhook-test-secret'},json=body)
        assert response.status_code==202
