# EnergiaAssist — Python Agents & API Integrations

A FastAPI demonstration of a tool-using assistant for energy-sector queries. It combines deterministic local tools with an optional OpenAI-compatible model endpoint, session history and webhook handling.

## Features
- Chat endpoint with evidence-oriented responses.
- Local aggregate query tool and demonstration service-request tool.
- Optional model tool-calling adapter.
- Webhook event idempotency.
- WhatsApp Cloud API webhook verification and optional outbound messaging.
- SQLite persistence for local development.

## Run locally
Use Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
uvicorn projects.energiaassist.app.main:app --reload --port 8020
pytest -q
```

Configure integrations only through environment variables. See `.env.example` and `projects/energiaassist/README.md`.

## Scope and limitations
The default mode is deterministic and local. LLM and WhatsApp delivery require credentials and have not been represented as live integrations. Demo service requests are stored locally and are not sent to a real utility.

**Author:** Teresa Nascimento · Python · FastAPI · APIs · Agentic Workflows
