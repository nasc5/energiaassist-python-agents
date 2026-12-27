# EnergiaAssist — agente e integrações

API FastAPI de demonstração para consultas agregadas do setor elétrico, com ferramentas determinísticas, adaptador opcional de tool-calling, histórico de sessão e webhooks idempotentes.

## Executar
```bash
pip install -r requirements.txt
uvicorn projects.energiaassist.app.main:app --reload --port 8020
```
Endpoints: `GET /health`, `POST /agent/chat`, `GET /sessions/{session_id}`, `POST /webhooks/messages`, `GET/POST /webhooks/whatsapp`.

## Integrações opcionais
LLM compatível com OpenAI requer `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`. WhatsApp requer credenciais da Meta Cloud API. O modo padrão é determinístico e local. Solicitações são armazenadas localmente e não são encaminhadas a concessionárias.
