# EnergiaAssist: API e ferramentas para consultas do setor elétrico

[Demonstração no navegador](https://nasc5.github.io/energiaassist-python-agents/)

[![Testes](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/tests.yml) [![Qualidade e segurança](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/quality.yml) [![CodeQL](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/codeql.yml)

O EnergiaAssist é uma API em FastAPI que organiza consultas do setor elétrico por meio de ferramentas locais. O modo padrão utiliza operações determinísticas e não depende de um modelo de linguagem. A integração com um endpoint compatível com a API da OpenAI é opcional.

A aplicação mantém histórico de sessão e utiliza uma outbox para processar eventos de forma assíncrona. PostgreSQL é indicado para execução com mais de um processo ou worker. SQLite permanece disponível para desenvolvimento local e testes.

## Estrutura da aplicação

- API FastAPI para receber e organizar solicitações.
- Ferramentas locais com resultados determinísticos.
- Orquestração sequencial e validação das transferências entre etapas.
- PostgreSQL compartilhado entre API e workers.
- Worker separado para processar eventos pendentes.
- Métricas Prometheus em `/metrics/` e verificação de prontidão em `/ready`.
- Integração opcional com OpenTelemetry.

O worker utiliza `FOR UPDATE SKIP LOCKED`, leases e retentativas limitadas para coordenar o processamento entre instâncias.

## Execução com Docker Compose

Copie o arquivo de exemplo e configure as variáveis necessárias:

```bash
cp .env.example .env
docker compose up --build
```

Defina `APP_API_TOKEN`, `WEBHOOK_TOKEN`, `POSTGRES_PASSWORD` e `DATABASE_URL` no arquivo local. As credenciais da URL devem corresponder às variáveis do PostgreSQL.

Para iniciar mais de um worker:

```bash
docker compose up --scale worker=3
```

## Desenvolvimento local

Requer Python 3.11 ou superior.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn projects.energiaassist.app.main:app --reload --port 8020
pytest -q
```

Sem `DATABASE_URL`, a aplicação utiliza SQLite no caminho definido por `ENERGIAASSIST_DB`. Para executar o worker localmente, abra outro terminal e utilize a mesma configuração de banco:

```bash
python -m projects.energiaassist.app.worker
```

## Entrega de eventos

A outbox oferece garantia at-least-once, não exactly-once. Se o worker cair depois que o provedor aceitar uma mensagem, mas antes de o banco registrar a confirmação, o envio poderá ser repetido. Operações externas que aceitam retentativas precisam de chaves de idempotência próprias.

O PostgreSQL coordena workers em hosts diferentes, mas não elimina todas as possibilidades de duplicidade entre o aceite do provedor e a confirmação local. Antes de expor integrações publicamente, é necessário configurar isolamento por cliente, limites de requisição, retenção, alertas e reconciliação das entregas.

## Integrações opcionais

O uso de um modelo de linguagem compatível com a API da OpenAI depende de `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL`. A integração com WhatsApp depende das credenciais da Meta Cloud API. Nenhuma dessas integrações é necessária para executar o modo determinístico local.

As solicitações feitas na demonstração não são encaminhadas a concessionárias ou prestadores de serviço.

## Avaliação offline

O módulo `projects/energiaassist/app/agent_evaluation.py` avalia casos versionados, abstenção, termos obrigatórios, alegações proibidas, modo esperado e latência. Os testes adversariais utilizam fixtures sintéticas. Não enviam mensagens, não chamam modelos e não executam efeitos externos.

Essas verificações ajudam a identificar comportamentos indesejados, mas não comprovam correção semântica nem segurança em produção. Consulte os protocolos na pasta `projects/energiaassist/docs/`.

**Autora:** Teresa Nascimento
