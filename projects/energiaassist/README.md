# EnergiaAssist — agente e integrações

API FastAPI para consultas agregadas do setor elétrico, com ferramentas determinísticas, adaptador opcional de tool-calling, histórico de sessão e webhooks assíncronos via outbox.

## Banco de dados e execução
PostgreSQL é o backend compartilhado recomendado para ambientes distribuídos. Configure `DATABASE_URL`; API e workers usam a mesma base. Sem essa variável, o projeto usa SQLite para desenvolvimento local.

```bash
pip install -r requirements.txt
uvicorn projects.energiaassist.app.main:app --reload --port 8020
python -m projects.energiaassist.app.worker
```

Com Docker Compose, `docker compose up --build` inicia PostgreSQL, API e worker. É possível escalar workers com `docker compose up --scale worker=3`.

## Operação
- `GET /health`: liveness.
- `GET /ready`: verifica conectividade com o banco.
- `GET /metrics/`: métricas Prometheus de requisições e latência.
- `POST /webhooks/messages` e `POST /webhooks/whatsapp`: persistem eventos e retornam HTTP 202.
- Workers usam `FOR UPDATE SKIP LOCKED`, leases e retentativas limitadas.

Tracing distribuído FastAPI/HTTPX é opcional via `OTEL_EXPORTER_OTLP_ENDPOINT`. A entrega continua sendo at-least-once, não exactly-once. PostgreSQL permite coordenação entre hosts, mas não elimina duplicidade na janela entre o aceite do provedor e a confirmação local.

## Migração do SQLite
Faça backup e execute `python -m projects.energiaassist.scripts.migrate_sqlite_to_postgres` com `DATABASE_URL` e `SQLITE_SOURCE` configurados. A origem não é apagada; valide contagens antes de trocar o tráfego.

LLM compatível com OpenAI requer `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`. WhatsApp requer credenciais da Meta Cloud API. O modo padrão é determinístico e local. Solicitações de demonstração não são encaminhadas a concessionárias.
