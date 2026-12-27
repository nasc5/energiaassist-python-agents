# EnergiaAssist — Python Agents & API Integrations

A FastAPI demonstration of a tool-using assistant for energy-sector queries. It combines deterministic local tools with an optional OpenAI-compatible model endpoint, session history and webhook handling.

## Features
- Chat endpoint with evidence-oriented responses.
- Local aggregate query tool and demonstration service-request tool.
- Optional model tool-calling adapter.
- Durable SQLite outbox for inbound webhook events, with a separately runnable worker.
- Atomic event deduplication, processing leases, bounded retries, exponential backoff and dead-letter state.
- WhatsApp Cloud API signature verification and asynchronous outbound delivery.

## Run locally
Use Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
uvicorn projects.energiaassist.app.main:app --reload --port 8020
```

Run the worker in a second terminal using the same `ENERGIAASSIST_DB`:
```bash
python -m projects.energiaassist.app.worker
```

Or run API and worker together with Docker Compose:
```bash
cp .env.example .env
# Set APP_API_TOKEN and WEBHOOK_TOKEN before starting.
docker compose up --build
```

Webhook requests are accepted with HTTP 202 after the event is persisted. The worker generates the response and, for WhatsApp events, sends it through the configured Meta Cloud API. Configure integrations only through environment variables; see `.env.example`.

## Delivery and scaling guarantees
The outbox is persistent and retries transient failures with capped exponential backoff. A lease allows another worker to reclaim work after a crash. The design is **at-least-once**, not exactly-once: a crash after a provider accepts a WhatsApp message but before the database records completion can cause a repeated send. Tool side effects also need their own idempotency keys before enabling retries for non-idempotent external actions.

The included SQLite backend is intended for a single host and shared local volume. SQLite serializes writers and is not the recommended coordination store for horizontally scaled hosts. For multi-host production, migrate the outbox and application state to PostgreSQL and claim jobs with `SELECT ... FOR UPDATE SKIP LOCKED`; add tenant isolation, rate limiting, metrics/tracing, retention controls and provider delivery reconciliation before public deployment.

Demo service requests are stored locally and are not sent to a real utility.

**Author:** Teresa Nascimento · Python · FastAPI · APIs · Agentic Workflows
