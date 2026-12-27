# EnergiaAssist — agente e integrações

API FastAPI para consultas agregadas do setor elétrico, com ferramentas determinísticas, adaptador opcional de tool-calling, histórico de sessão e processamento assíncrono de webhooks via outbox persistente.

## Executar localmente
```bash
pip install -r requirements.txt
uvicorn projects.energiaassist.app.main:app --reload --port 8020
```
Em outro terminal, usando o mesmo arquivo SQLite:
```bash
python -m projects.energiaassist.app.worker
```

Endpoints: `GET /health`, `POST /agent/chat`, `GET /sessions/{session_id}`, `POST /webhooks/messages`, `GET/POST /webhooks/whatsapp`.

Os webhooks retornam HTTP 202 após persistir o evento. O worker processa a mensagem e realiza o envio WhatsApp quando o canal e as credenciais estão configurados. Para Docker Compose, `docker compose up --build` inicia API e worker separados.

## Configuração e garantias
LLM compatível com OpenAI requer `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`. WhatsApp requer credenciais da Meta Cloud API. Configure-as por variáveis de ambiente.

O outbox usa leases, tentativas limitadas e backoff exponencial. A garantia é at-least-once, não exactly-once; falhas em janelas de confirmação podem repetir envios. SQLite com volume compartilhado atende ao protótipo em um único host, mas não é backend recomendado para múltiplos hosts. Para escala horizontal, migrar para PostgreSQL com claims `FOR UPDATE SKIP LOCKED`.

O modo padrão é determinístico e local. Solicitações de demonstração são armazenadas localmente e não são encaminhadas a concessionárias.
