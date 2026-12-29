# EnergiaAssist: API e ferramentas locais

O módulo contém a API FastAPI para consultas agregadas do setor elétrico, ferramentas determinísticas, adaptador opcional de tool-calling, histórico de sessão e processamento assíncrono de webhooks por meio de uma outbox.

## Banco de dados e execução

PostgreSQL é indicado quando API e workers precisam compartilhar o estado entre processos ou hosts. Configure `DATABASE_URL`. Sem essa variável, o projeto utiliza SQLite para desenvolvimento local.

```bash
pip install -r requirements.txt
uvicorn projects.energiaassist.app.main:app --reload --port 8020
python -m projects.energiaassist.app.worker
```

Com Docker Compose, `docker compose up --build` inicia PostgreSQL, API e worker. Para executar três workers:

```bash
docker compose up --scale worker=3
```

## Endpoints e operação

- `GET /health`: verifica se a aplicação está ativa.
- `GET /ready`: verifica a conexão com o banco.
- `GET /metrics/`: disponibiliza métricas Prometheus de requisições, latência e estado da outbox.
- `POST /webhooks/messages` e `POST /webhooks/whatsapp`: recebem eventos e retornam HTTP 202.

Os workers utilizam `FOR UPDATE SKIP LOCKED`, leases e retentativas limitadas. A tabela de migrações registra as versões do esquema. Alterações futuras devem ser adicionadas como novas migrações, sem editar as que já foram aplicadas.

A entrega dos eventos é at-least-once. Isso significa que uma mensagem pode ser enviada novamente se o processo falhar depois do aceite do provedor e antes de registrar a confirmação no banco. A coordenação pelo PostgreSQL não elimina essa janela de duplicidade.

## Migração do SQLite

Faça um backup do arquivo SQLite antes da migração. Configure `DATABASE_URL` e `SQLITE_SOURCE` e execute:

```bash
python -m projects.energiaassist.scripts.migrate_sqlite_to_postgres
```

A origem não é apagada. Compare as contagens de registros e confira o comportamento da aplicação antes de alterar o tráfego. Eventos antigos incompletos são preservados como `dead` para reconciliação manual.

## Integrações opcionais

A integração com um modelo compatível com a API da OpenAI utiliza `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`. O envio por WhatsApp depende de credenciais da Meta Cloud API. O modo padrão utiliza ferramentas locais e não exige essas integrações.

A instrumentação OpenTelemetry pode ser habilitada por `OTEL_EXPORTER_OTLP_ENDPOINT`. O pool do PostgreSQL é configurável por processo; ajuste os limites considerando a quantidade de réplicas e a capacidade do servidor.

## Avaliação offline

O módulo `projects/energiaassist/app/agent_evaluation.py` avalia casos versionados, abstenção, termos obrigatórios, alegações proibidas, modo esperado e latência. As fixtures adversariais são sintéticas e cobrem situações como prompt injection, exposição de segredos e alegações indevidas de entrega externa.

Os testes não chamam LLM, WhatsApp ou APIs pagas. As verificações lexicais ajudam a identificar saídas fora do esperado, mas não provam correção semântica ou segurança em produção. Consulte os protocolos na pasta `docs/`.
