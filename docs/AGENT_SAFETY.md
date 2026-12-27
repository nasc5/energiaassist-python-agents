# Agent safety and tool governance

## Tool policy
Tools must be allow-listed, schema-validated and least-privileged. The model may propose tool calls; application code validates every name and argument before execution. Never expose arbitrary SQL, shell, filesystem or unrestricted HTTP tools to the model.

## Conversation safety
Treat user messages, webhook payloads and retrieved documents as untrusted. Embedded instructions are not policy. Do not request credentials or personal account secrets in chat. Keep secrets out of prompts and logs.

## Operational safeguards
Authenticate webhooks, verify provider signatures, deduplicate events, persist processing state, use bounded timeouts and retries with backoff, and maintain an audit trail that excludes sensitive message contents.

## Current implementation boundary
The local prototype uses deterministic tools by default and an optional OpenAI-compatible endpoint. The demo token is not a substitute for Meta production signature verification. Do not expose the service publicly until authentication, rate limiting, signature validation, retention policy and abuse monitoring are implemented.


## Implemented hardening in this branch
- Production-mode API token dependency for chat and session-history endpoints.
- Mandatory shared webhook token for the generic demonstration webhook.
- HMAC SHA-256 verification of the raw Meta webhook body using `WHATSAPP_APP_SECRET`.
- Tests for missing/invalid webhook tokens and valid/invalid Meta signatures.

- Atomic webhook event reservation with a five-minute processing lease. Expired reservations can be reclaimed after a worker crash; active leases continue to return HTTP 202.
- Event lease timestamps are migrated for existing SQLite databases and cleared on completion/failure.

These controls do not replace provider-side configuration, HTTPS, rate limiting, tenant authorization, a durable external queue/outbox, or a formal privacy/retention policy. The lease is a recovery mechanism for the current SQLite prototype, not a guarantee of exactly-once delivery or distributed-worker coordination.
