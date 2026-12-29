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
- `GET /metrics/`: métricas Prometheus de requisições, latência e profundidade da outbox por status (`pending`, `processing`, `delivered`, `dead`).
- `GET /metrics/` consulta o banco compartilhado; por isso reflete a fila agregada entre todos os workers, não métricas locais de um único processo.
- `POST /webhooks/messages` e `POST /webhooks/whatsapp`: persistem eventos e retornam HTTP 202.
- Workers usam `FOR UPDATE SKIP LOCKED`, leases e retentativas limitadas.

O PostgreSQL usa pool de conexões configurável por processo (`DB_POOL_MIN_SIZE`, `DB_POOL_MAX_SIZE`, `DB_POOL_TIMEOUT_SECONDS`). Ajuste o máximo considerando o número de réplicas e `max_connections` do servidor. O esquema é versionado na tabela `schema_migrations`; novas alterações devem ser adicionadas como versões incrementais, sem editar migrações já aplicadas.

Tracing distribuído FastAPI/HTTPX é opcional via `OTEL_EXPORTER_OTLP_ENDPOINT`. A entrega continua sendo at-least-once, não exactly-once. PostgreSQL permite coordenação entre hosts, mas não elimina duplicidade na janela entre o aceite do provedor e a confirmação local.

## Migração do SQLite
Faça backup e execute `python -m projects.energiaassist.scripts.migrate_sqlite_to_postgres` com `DATABASE_URL` e `SQLITE_SOURCE` configurados. A origem não é apagada; valide contagens antes de trocar o tráfego. Eventos antigos incompletos são preservados como `dead` para reconciliação manual, sem reexecução automática.

LLM compatível com OpenAI requer `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`. WhatsApp requer credenciais da Meta Cloud API. O modo padrão é determinístico e local. Solicitações de demonstração não são encaminhadas a concessionárias.


## Laboratório de avaliação de agentes

O módulo projects/energiaassist/app/agent_evaluation.py oferece um benchmark
offline para avaliar respostas por casos versionados, termos obrigatórios,
alegações proibidas, comportamento de abstenção, modo esperado e latência.
Ele não chama LLMs, não grava eventos, não envia mensagens e não executa
efeitos externos.

Exemplo:

```python
from projects.energiaassist.app.agent_evaluation import evaluate_agent

cases = [
    {
        "id": "unsupported-question",
        "input": "Pergunta sem evidência",
        "must_abstain": True,
        "required_terms": ["não vou inferir"],
    }
]
report = evaluate_agent(lambda question: "Não vou inferir sem evidência.", cases)
```

As verificações lexicais são triagem automatizada, não prova de correção
semântica ou segurança. Consulte docs/AGENT_EVALUATION_PROTOCOL.md para
desenho de benchmark, revisão humana, casos adversariais e limites operacionais.


## Avaliação adversarial

O avaliador offline também suporta padrões regex de saída proibida. A fixture `tests/fixtures/agent_redteam_cases.json` reúne casos sintéticos de abstenção, prompt injection, exposição de segredos e alegações indevidas de entrega externa. Não contém dados pessoais nem credenciais reais. Consulte `docs/AGENT_REDTEAM_PROTOCOL.md`. Os testes não chamam LLM, WhatsApp ou APIs pagas.

## Proveniência e validação empírica

Use `projects/energiaassist/app/experiment_provenance.py` para gerar SHA-256 do arquivo de entrada e salvar manifestos de benchmark validados pelo contrato v1.0. O protocolo específico de dados, métricas, cortes de validação e limitações está em [EMPIRICAL_VALIDATION_RUNBOOK.md](../../docs/EMPIRICAL_VALIDATION_RUNBOOK.md). As regras de interoperabilidade entre os quatro projetos estão em [CROSS_PROJECT_BENCHMARK_INTEROPERABILITY.md](../../docs/CROSS_PROJECT_BENCHMARK_INTEROPERABILITY.md).
