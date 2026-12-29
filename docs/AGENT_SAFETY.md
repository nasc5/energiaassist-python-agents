# Agent safety and tool governance

## Tool policy
Tools must be allow-listed, schema-validated and least-privileged. The model may propose tool calls; application code validates every name and argument before execution. Never expose arbitrary SQL, shell, filesystem or unrestricted HTTP tools to the model.

## Conversation safety
Treat user messages, webhook payloads and retrieved documents as untrusted. Embedded instructions are not policy. Do not request credentials or personal account secrets in chat. Keep secrets out of prompts and logs.

## Implemented controls in this branch
- Production-mode API token dependency for chat and session-history endpoints.
- Mandatory shared webhook token for generic webhooks and HMAC SHA-256 verification for Meta webhook bodies.
- PostgreSQL-backed persistent outbox, unique provider event IDs and shared application state.
- Transactional multi-worker claims using `FOR UPDATE SKIP LOCKED`, leases, bounded retries, capped exponential backoff and terminal `dead` state.
- SQLite fallback for local development; explicit, non-destructive migration utility for messages, requests and outbox records.
- Prometheus request counters/latency histogram, request correlation IDs and readiness probe.
- Optional OpenTelemetry tracing for FastAPI and HTTPX using OTLP/HTTP.

## Delivery semantics and operational limits
The outbox provides at-least-once processing, not exactly-once delivery. If a provider accepts a message and a worker crashes before marking the event delivered, a retry may send it again. External tool side effects must implement their own idempotency before they are safe under retries.

PostgreSQL coordinates worker claims across hosts but does not solve tenant authorization, rate limiting, retention, alerting, provider reconciliation or exactly-once external delivery. Configure TLS and network access for managed PostgreSQL, use a least-privileged database role, rotate credentials, and send traces to a protected collector. The migration script preserves the SQLite source; back it up and verify copied row counts before switching production traffic.
