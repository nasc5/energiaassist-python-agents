# Threat model

Assets: webhook tokens, LLM credentials, WhatsApp access tokens, session history, service-request records and provider message identifiers.

Threats: forged webhooks, replay attacks, prompt injection, tool argument manipulation, session enumeration, denial of service, credential leakage and unbounded retention of message data.

Controls: signature verification, authenticated endpoints, idempotency keys, schema validation, least-privilege tools, bounded payloads/timeouts, redacted logs, retention limits and secret rotation.

The current demo webhook token is not equivalent to Meta request-signature verification. Do not expose it publicly until provider signatures, rate limiting and abuse monitoring are implemented.
