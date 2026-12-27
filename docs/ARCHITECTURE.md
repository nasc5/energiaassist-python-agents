# Architecture

The application separates HTTP transport, deterministic tool dispatch, optional LLM orchestration and persistence. The LLM may request a tool; application code remains the authority that validates the tool name and arguments.

## Non-negotiable boundaries
- No arbitrary shell, SQL or unrestricted HTTP tool.
- No secrets in prompts or logs.
- Validate every model-proposed tool call.
- Apply authentication and replay protection to inbound webhooks.
- Use provider-specific signature verification in production.
- Keep deterministic local behavior available for tests.
- Apply retention and deletion rules to conversation data.

## Production evolution
A robust deployment needs a durable queue/outbox, distributed idempotency, rate limits, tenant isolation, scoped OAuth/secret storage, tracing, redacted audit logs and provider-specific retry handling. A single SQLite file is only suitable for local development.
