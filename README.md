# EnergiaAssist — Python Agents & API Integrations

[**Open the live interactive demo**](https://nasc5.github.io/energiaassist-python-agents/) · Free GitHub Pages static demonstration.


[![Tests](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/tests.yml) [![Quality and security](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/quality.yml) [![CodeQL](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/nasc5/energiaassist-python-agents/actions/workflows/codeql.yml)

A FastAPI demonstration of a tool-using assistant for energy-sector queries. It combines deterministic local tools with an optional OpenAI-compatible model endpoint, session history and webhook handling.

## Architecture
- PostgreSQL is the shared store for sessions, requests and the durable webhook outbox.
- A separate worker claims events using PostgreSQL `FOR UPDATE SKIP LOCKED`; multiple worker replicas can run concurrently.
- SQLite remains available for local development and tests.
- Prometheus metrics are exposed at `/metrics/`; readiness is exposed at `/ready`.
- Optional OpenTelemetry tracing instruments FastAPI and outbound HTTPX calls when an OTLP/HTTP endpoint is configured.

## Run with Docker Compose
```bash
cp .env.example .env
# Set APP_API_TOKEN, WEBHOOK_TOKEN, POSTGRES_PASSWORD and DATABASE_URL. Keep the credentials in DATABASE_URL identical to POSTGRES_USER/POSTGRES_PASSWORD/POSTGRES_DB.
docker compose up --build
```
Scale workers on the same PostgreSQL database:
```bash
docker compose up --scale worker=3
```

## Local development
Use Python 3.11+:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn projects.energiaassist.app.main:app --reload --port 8020
pytest -q
```
Without `DATABASE_URL`, the application uses SQLite at `ENERGIAASSIST_DB`. Run the worker in a second terminal using the same database configuration:
```bash
python -m projects.energiaassist.app.worker
```

## Existing SQLite data migration
Back up the SQLite file first. Start PostgreSQL, set `DATABASE_URL` and `SQLITE_SOURCE`, then run:
```bash
python -m projects.energiaassist.scripts.migrate_sqlite_to_postgres
```
The utility copies messages, requests and outbox events idempotently and preserves the SQLite source. Verify row counts and application behavior before switching production traffic. It does not migrate the separate GridFlow data store.

## Delivery and scaling guarantees
The outbox provides **at-least-once**, not exactly-once delivery. A provider send can repeat if the worker crashes after provider acceptance but before the database records completion. External tool side effects require their own idempotency keys before being retried safely.

PostgreSQL coordinates concurrent workers across hosts. Add tenant isolation, rate limiting, retention controls, alerting and provider delivery reconciliation before public production exposure. Tracing is opt-in via `OTEL_EXPORTER_OTLP_ENDPOINT`; metrics are available at `/metrics/`.

Demo service requests are stored locally and are not sent to a real utility.

**Author:** Teresa Nascimento · Python · FastAPI · APIs · Agentic Workflows
