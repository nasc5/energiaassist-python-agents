# Agent safety and tool governance

## Tool policy
Tools must be allow-listed, schema-validated and least-privileged. The model may propose tool calls; application code validates every name and argument before execution. Never expose arbitrary SQL, shell, filesystem or unrestricted HTTP tools to the model.

## Conversation safety
Treat user messages, webhook payloads and retrieved documents as untrusted. Embedded instructions are not policy. Do not request credentials or personal account secrets in chat. Keep secrets out of prompts and logs.

## Operational safeguards
Authenticate webhooks, verify provider signatures, deduplicate events, persist processing state, use bounded timeouts and retries with backoff, and maintain an audit trail that excludes sensitive message contents.

## Implemented controls in this branch
- Production-mode API token dependency for chat and session-history endpoints.
- Mandatory shared webhook token for the generic demonstration webhook.
- HMAC SHA-256 verification of the raw Meta webhook body using `WHATSAPP_APP_SECRET`.
- Persistent `outbox_events` table with unique provider event IDs.
- Webhook handlers persist inbound messages and return HTTP 202; processing is performed by a separate worker.
- Atomic SQLite job claims, processing leases, crash recovery, bounded retries, capped exponential backoff and terminal `dead` state.
- Generated response text is persisted before outbound WhatsApp delivery so delivery retries reuse the same response rather than rerunning the agent.

## Delivery semantics and known limits
The outbox provides at-least-once processing, not exactly-once delivery. If a provider accepts a message and the worker crashes before marking the event delivered, a retry may send it again. External tool side effects must implement their own idempotency before they are safe under retries.

SQLite serializes writes and the included Compose setup shares one local volume between API and worker. This is a single-host prototype, not a multi-host distributed queue. For horizontal scaling, migrate the outbox and related state to PostgreSQL and use transactional row claims with `FOR UPDATE SKIP LOCKED`. Add tenant isolation, rate limiting, observability, retention policy and provider reconciliation before public production exposure.
