from __future__ import annotations
import hashlib, hmac, json, os, sqlite3, uuid
from contextlib import asynccontextmanager, contextmanager
import httpx
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header, Query, Request, Depends
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
APP_ENV=os.getenv('APP_ENV','development').lower()
ROOT=Path(__file__).resolve().parents[1]; DB=Path(os.getenv('ENERGIAASSIST_DB',str(ROOT/'agent.sqlite3')))
@asynccontextmanager
async def lifespan(app):
    init()
    yield
app=FastAPI(title='EnergiaAssist API',version='1.0.0',lifespan=lifespan)
@contextmanager
def db():
    DB.parent.mkdir(parents=True,exist_ok=True); con=sqlite3.connect(DB); con.row_factory=sqlite3.Row
    try:
        yield con; con.commit()
    except Exception:
        con.rollback(); raise
    finally: con.close()
def init():
    with db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,session_id TEXT,role TEXT,content TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)')
        c.execute('CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY, response TEXT, status TEXT NOT NULL DEFAULT \'completed\', created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, lease_expires_at TEXT)')
        event_columns={row['name'] for row in c.execute('PRAGMA table_info(events)').fetchall()}
        if 'status' not in event_columns: c.execute("ALTER TABLE events ADD COLUMN status TEXT NOT NULL DEFAULT 'completed'")
        if 'updated_at' not in event_columns: c.execute("ALTER TABLE events ADD COLUMN updated_at TEXT")
        if 'lease_expires_at' not in event_columns: c.execute("ALTER TABLE events ADD COLUMN lease_expires_at TEXT")
        c.execute("UPDATE events SET updated_at=COALESCE(updated_at,created_at,CURRENT_TIMESTAMP) WHERE updated_at IS NULL")
        c.execute("UPDATE events SET lease_expires_at=datetime(COALESCE(updated_at,created_at,CURRENT_TIMESTAMP), '+5 minutes') WHERE status='processing' AND lease_expires_at IS NULL")
        c.execute("CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY,session_id TEXT,category TEXT,description TEXT,status TEXT DEFAULT 'open',created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
def require_app_token(x_api_token:str|None=Header(default=None)):
    if APP_ENV != 'production': return
    expected=os.getenv('APP_API_TOKEN','')
    if not expected: raise HTTPException(503,'Autenticação da API não configurada')
    if not x_api_token or not hmac.compare_digest(x_api_token,expected):
        raise HTTPException(401,'Token de API inválido')

class ChatIn(BaseModel):
    session_id:str=Field(min_length=1,max_length=80)
    message:str=Field(min_length=2,max_length=2000)
class WebhookIn(BaseModel):
    event_id:str=Field(min_length=4,max_length=160)
    sender:str=Field(min_length=1,max_length=120)
    text:str=Field(min_length=2,max_length=2000)
def tool_summary():
    grid_db=ROOT.parent/'gridflow'/'data'/'gridflow.sqlite3'
    if not grid_db.exists(): return 'A base GridFlow ainda não foi preparada. Execute o pipeline de dados primeiro.'
    with sqlite3.connect(grid_db) as c:
        latest=c.execute('select max(reference_month) from gd_projects').fetchone()[0]
        n=c.execute('select count(distinct project_id) from gd_projects where reference_month=?',(latest,)).fetchone()[0]
        cap=c.execute('select coalesce(sum(capacity_kw),0) from gd_projects where reference_month=?',(latest,)).fetchone()[0]
    return f'O snapshot local de {latest} contém {n} empreendimentos e {cap:,.1f} kW de potência instalada. Esses números refletem apenas o arquivo carregado localmente.'
def dispatch(message:str,session_id:str)->str:
    q=message.lower()
    if any(k in q for k in ['quantos','total','potência instalada','potencia instalada','empreendimentos','projetos']): return tool_summary()
    if any(k in q for k in ['abrir solicitação','abrir solicitacao','registrar solicitação','registrar solicitacao','problema']):
        req_id=str(uuid.uuid4())
        with db() as c: c.execute('insert into requests(id,session_id,category,description) values(?,?,?,?)',(req_id,session_id,'general',message))
        return f'Solicitação registrada localmente sob o protocolo {req_id}. Este protótipo não encaminha o pedido a uma empresa real.'
    if any(k in q for k in ['oi','olá','ola','bom dia','boa tarde']): return 'Olá! Posso consultar indicadores agregados da base local ou registrar uma solicitação de demonstração. O que você precisa?'
    return 'Consigo ajudar com consultas agregadas da base de geração distribuída ou registrar uma solicitação de demonstração. Para evitar respostas sem evidência, não vou inferir dados que não estejam disponíveis.'
async def run_agent(message:str,session_id:str)->tuple[str,str]:
    base=os.getenv('LLM_BASE_URL','').rstrip('/'); key=os.getenv('LLM_API_KEY',''); model=os.getenv('LLM_MODEL','')
    if not (base and key and model): return dispatch(message,session_id),'deterministic_tools'
    tools=[
      {'type':'function','function':{'name':'get_gd_summary','description':'Consulta contagem e potência agregada da base GridFlow local.','parameters':{'type':'object','properties':{},'additionalProperties':False}}},
      {'type':'function','function':{'name':'create_service_request','description':'Registra uma solicitação de demonstração.','parameters':{'type':'object','properties':{'description':{'type':'string','minLength':3,'maxLength':1000}},'required':['description'],'additionalProperties':False}}}
    ]
    system='Você é um assistente de demonstração do setor elétrico. Use ferramentas quando precisar de dados. Não invente números. Nunca solicite documentos pessoais. Informe que protocolos são apenas locais.'
    headers={'Authorization':f'Bearer {key}'}
    async with httpx.AsyncClient(timeout=35) as client:
        first=await client.post(f'{base}/chat/completions',headers=headers,json={'model':model,'temperature':0,'tools':tools,'tool_choice':'auto','messages':[{'role':'system','content':system},{'role':'user','content':message}]})
        first.raise_for_status(); msg=first.json()['choices'][0]['message']; calls=msg.get('tool_calls') or []
        if not calls: return (msg.get('content') or 'Não foi possível produzir uma resposta.'),'llm'
        tool_messages=[]
        for call in calls:
            name=call['function']['name']; args=json.loads(call['function'].get('arguments') or '{}')
            if name=='get_gd_summary' and not args: result=tool_summary()
            elif name=='create_service_request' and set(args)=={'description'} and isinstance(args['description'],str) and len(args['description'])>=3:
                req_id=str(uuid.uuid4())
                with db() as c: c.execute('insert into requests(id,session_id,category,description) values(?,?,?,?)',(req_id,session_id,'general',args['description']))
                result=f'Solicitação de demonstração registrada sob o protocolo {req_id}.'
            else: result='Ferramenta ou argumentos não autorizados.'
            tool_messages.append({'role':'tool','tool_call_id':call['id'],'content':result})
        second=await client.post(f'{base}/chat/completions',headers=headers,json={'model':model,'temperature':0,'tools':tools,'messages':[{'role':'system','content':system},{'role':'user','content':message},msg,*tool_messages]})
        second.raise_for_status(); final=second.json()['choices'][0]['message'].get('content') or 'A ferramenta foi executada, mas o modelo não retornou uma síntese.'
        return final,'llm_tool_calling'
@app.get('/health')
def health(): return {'status':'ok','service':'energiaassist'}
@app.post('/agent/chat',dependencies=[Depends(require_app_token)])
async def chat(body:ChatIn):
    answer,mode=await run_agent(body.message,body.session_id)
    with db() as c:
        c.execute('insert into messages(session_id,role,content) values(?,?,?)',(body.session_id,'user',body.message))
        c.execute('insert into messages(session_id,role,content) values(?,?,?)',(body.session_id,'assistant',answer))
    return {'session_id':body.session_id,'answer':answer,'mode':mode,'evidence_policy':'no_unverified_claims'}
@app.post('/webhooks/messages')
async def webhook(body:WebhookIn,x_webhook_token:str|None=Header(default=None)):
    expected=os.getenv('WEBHOOK_TOKEN','')
    if not expected: raise HTTPException(503,'Autenticação do webhook não configurada')
    if not x_webhook_token or not hmac.compare_digest(x_webhook_token,expected):
        raise HTTPException(401,'Webhook token inválido')
    sid='wa-'+hashlib.sha256(body.sender.encode()).hexdigest()[:20]
    # Reserva atômica: a chave primária evita processamento concorrente duplicado.
    with db() as c:
        cursor=c.execute("""INSERT OR IGNORE INTO events
            (event_id,response,status,created_at,updated_at,lease_expires_at)
            VALUES(?,?,'processing',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,datetime('now','+5 minutes'))""",
            (body.event_id,'{}'))
        if cursor.rowcount == 0:
            existing=c.execute('select response,status,lease_expires_at from events where event_id=?',(body.event_id,)).fetchone()
            if existing and existing['status']=='completed':
                cached=json.loads(existing['response']); cached['duplicate']=True; return cached
            # A worker that crashed cannot reserve an event forever. Reclaim only
            # after its lease expires; the conditional UPDATE keeps the claim atomic.
            retry=c.execute("""UPDATE events
                SET status='processing',response='{}',updated_at=CURRENT_TIMESTAMP,
                    lease_expires_at=datetime('now','+5 minutes')
                WHERE event_id=? AND (
                    status='failed' OR
                    (status='processing' AND lease_expires_at IS NOT NULL
                     AND lease_expires_at < CURRENT_TIMESTAMP)
                )""",(body.event_id,))
            if retry.rowcount == 0:
                raise HTTPException(202,'Evento já está sendo processado')
    try:
        answer,mode=await run_agent(body.text,sid)
        result={'event_id':body.event_id,'reply':answer,'session_id':sid,'mode':mode,'duplicate':False}
        with db() as c:
            c.execute('insert into messages(session_id,role,content) values(?,?,?)',(sid,'user',body.text))
            c.execute('insert into messages(session_id,role,content) values(?,?,?)',(sid,'assistant',answer))
            c.execute("""UPDATE events SET response=?,status='completed',
                updated_at=CURRENT_TIMESTAMP,lease_expires_at=NULL WHERE event_id=?""",
                (json.dumps(result,ensure_ascii=False),body.event_id))
        return result
    except Exception:
        with db() as c: c.execute("""UPDATE events SET status='failed',
            updated_at=CURRENT_TIMESTAMP,lease_expires_at=NULL
            WHERE event_id=? AND status='processing'""",(body.event_id,))
        raise
@app.get('/sessions/{session_id}',dependencies=[Depends(require_app_token)])
def history(session_id:str):
    with db() as c: rows=c.execute('select role,content,created_at from messages where session_id=? order by id desc limit 50',(session_id,)).fetchall()
    return {'session_id':session_id,'messages':[dict(r) for r in reversed(rows)]}
@app.get('/webhooks/whatsapp',response_class=PlainTextResponse)
def whatsapp_verify(mode:str|None=Query(default=None,alias='hub.mode'),token:str|None=Query(default=None,alias='hub.verify_token'),challenge:str|None=Query(default=None,alias='hub.challenge')):
    expected=os.getenv('WHATSAPP_VERIFY_TOKEN')
    if mode=='subscribe' and expected and token==expected and challenge: return challenge
    raise HTTPException(403,'Falha na verificação do webhook WhatsApp')
@app.post('/webhooks/whatsapp')
async def whatsapp_webhook(request:Request,x_hub_signature_256:str|None=Header(default=None)):
    raw=await request.body()
    app_secret=os.getenv('WHATSAPP_APP_SECRET','')
    if not app_secret: raise HTTPException(503,'Assinatura da Meta não configurada')
    expected='sha256='+hmac.new(app_secret.encode('utf-8'),raw,hashlib.sha256).hexdigest()
    if not x_hub_signature_256 or not hmac.compare_digest(x_hub_signature_256,expected):
        raise HTTPException(401,'Assinatura do webhook inválida')
    try:
        payload=json.loads(raw)
        value=payload['entry'][0]['changes'][0]['value']; message=value['messages'][0]
        sender=message['from']; message_text=message['text']['body']; event_id=message['id']
    except (KeyError,IndexError,TypeError,json.JSONDecodeError):
        raise HTTPException(400,'Payload WhatsApp Cloud API inválido ou sem mensagem de texto')
    body=WebhookIn(event_id=event_id,sender=sender,text=message_text)
    result=await webhook(body,x_webhook_token=os.getenv('WEBHOOK_TOKEN'))
    if not result.get('duplicate'): result['delivery']=await send_whatsapp_message(sender,result['reply'])
    else: result['delivery']={'status':'skipped_duplicate'}
    return result
async def send_whatsapp_message(recipient:str,text:str)->dict:
    token=os.getenv('WHATSAPP_ACCESS_TOKEN'); phone_id=os.getenv('WHATSAPP_PHONE_NUMBER_ID')
    if not token or not phone_id: return {'status':'not_configured','detail':'Configure WHATSAPP_ACCESS_TOKEN e WHATSAPP_PHONE_NUMBER_ID para habilitar envio.'}
    version=os.getenv('WHATSAPP_GRAPH_VERSION','')
    if not version: return {'status':'not_configured','detail':'Defina a versão vigente em WHATSAPP_GRAPH_VERSION.'}
    url=f'https://graph.facebook.com/{version}/{phone_id}/messages'
    payload={'messaging_product':'whatsapp','recipient_type':'individual','to':recipient,'type':'text','text':{'preview_url':False,'body':text[:4000]}}
    async with httpx.AsyncClient(timeout=20) as client:
        response=await client.post(url,headers={'Authorization':f'Bearer {token}'},json=payload)
        response.raise_for_status(); data=response.json()
    return {'status':'sent','message_id':(data.get('messages') or [{}])[0].get('id')}
