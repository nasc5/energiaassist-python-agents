from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import sqlite3
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import CollectorRegistry, Counter, Histogram, make_asgi_app
from prometheus_client.core import GaugeMetricFamily
from pydantic import BaseModel, Field

from projects.energiaassist.app.database import (
    close_pool,
    connect,
    initialize,
    open_pool,
)

APP_ENV=os.getenv('APP_ENV','development').lower()
ROOT=Path(__file__).resolve().parents[1]
class OutboxMetricsCollector:
    """Expose durable queue depth from the shared database, including worker replicas."""

    def collect(self):
        metric = GaugeMetricFamily(
            'energiaassist_outbox_events',
            'Outbox events grouped by durable processing status',
            labels=['status'],
        )
        try:
            with connect() as con:
                rows = con.execute(
                    "SELECT status, COUNT(*) AS total FROM outbox_events GROUP BY status"
                ).fetchall()
            counts = {row['status']: row['total'] for row in rows}
            for status in ('pending', 'processing', 'delivered', 'dead'):
                metric.add_metric([status], counts.get(status, 0))
        except Exception:
            logger.exception('outbox_metrics_collection_failed')
        yield metric

metrics_registry = CollectorRegistry()
metrics_registry.register(OutboxMetricsCollector())

@asynccontextmanager
async def lifespan(app):
    open_pool()
    init()
    configure_tracing()
    try:
        yield
    finally:
        close_pool()
app=FastAPI(title='EnergiaAssist API',version='1.0.0',lifespan=lifespan)
REQUESTS=Counter('energiaassist_http_requests_total','HTTP requests',['method','route','status'],registry=metrics_registry)
LATENCY=Histogram('energiaassist_http_request_duration_seconds','HTTP request latency',['method','route'],registry=metrics_registry)
app.mount('/metrics',make_asgi_app(registry=metrics_registry))
logger=logging.getLogger('energiaassist')
@app.middleware('http')
async def observe_requests(request: Request, call_next):
    request_id=request.headers.get('x-request-id') or secrets.token_hex(12)
    started=time.perf_counter()
    try:
        response=await call_next(request)
    except Exception:
        route=request.scope.get('route')
        route_name=getattr(route,'path','unmatched')
        REQUESTS.labels(request.method,route_name,'500').inc()
        LATENCY.labels(request.method,route_name).observe(time.perf_counter()-started)
        logger.exception('request_failed request_id=%s path=%s',request_id,request.url.path)
        raise
    route=request.scope.get('route')
    route_name=getattr(route,'path',request.url.path)
    REQUESTS.labels(request.method,route_name,str(response.status_code)).inc()
    LATENCY.labels(request.method,route_name).observe(time.perf_counter()-started)
    response.headers['X-Request-ID']=request_id
    return response

def configure_tracing():
    endpoint=os.getenv('OTEL_EXPORTER_OTLP_ENDPOINT','').strip()
    if not endpoint:
        return
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    provider=TracerProvider(resource=Resource.create({'service.name':'energiaassist-api'}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()

def db():
    return connect()

def init():
    initialize()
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
@app.get('/ready')
def ready():
    try:
        with db() as con:
            con.execute('SELECT 1').fetchone()
        return {'status':'ready','database':'reachable'}
    except Exception:
        logger.exception('readiness_check_failed')
        raise HTTPException(503,'Banco de dados indisponível')
@app.post('/agent/chat',dependencies=[Depends(require_app_token)])
async def chat(body:ChatIn):
    answer,mode=await run_agent(body.message,body.session_id)
    with db() as c:
        c.execute('insert into messages(session_id,role,content) values(?,?,?)',(body.session_id,'user',body.message))
        c.execute('insert into messages(session_id,role,content) values(?,?,?)',(body.session_id,'assistant',answer))
    return {'session_id':body.session_id,'answer':answer,'mode':mode,'evidence_policy':'no_unverified_claims'}
@app.post('/webhooks/messages')
async def webhook(body:WebhookIn,x_webhook_token:str|None=Header(default=None),channel:str='generic'):
    expected=os.getenv('WEBHOOK_TOKEN','')
    if not expected: raise HTTPException(503,'Autenticação do webhook não configurada')
    if not x_webhook_token or not hmac.compare_digest(x_webhook_token,expected):
        raise HTTPException(401,'Webhook token inválido')
    sid='wa-'+hashlib.sha256(body.sender.encode()).hexdigest()[:20]
    with db() as c:
        cursor=c.execute("""INSERT INTO outbox_events
            (event_id,sender,session_id,message_text,channel)
            VALUES(?,?,?,?,?)
            ON CONFLICT(event_id) DO NOTHING""",(body.event_id,body.sender,sid,body.text,channel))
        row=c.execute("SELECT status FROM outbox_events WHERE event_id=?",(body.event_id,)).fetchone()
    return JSONResponse(status_code=202,content={'event_id':body.event_id,'status':'queued' if cursor.rowcount else (row['status'] if row else 'accepted'),
            'duplicate':cursor.rowcount==0,'session_id':sid})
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
    return await webhook(body,x_webhook_token=os.getenv('WEBHOOK_TOKEN'),channel='whatsapp')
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
