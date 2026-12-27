import os, uuid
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
        a=client.post('/webhooks/messages',json=body).json()
        b=client.post('/webhooks/messages',json=body).json()
        assert a['reply']==b['reply'] and b['duplicate'] is True
def test_whatsapp_webhook_verification(monkeypatch):
    monkeypatch.setenv('WHATSAPP_VERIFY_TOKEN','verify-secret')
    with TestClient(app) as client:
        r=client.get('/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=verify-secret&hub.challenge=123456')
        assert r.status_code==200 and r.text=='123456'
