# Agent safety and tool governance

## Tool policy
Tools must be allow-listed, schema-validated and least-privileged. The model may propose tool calls; application code validates every name and argument before execution. Never expose arbitrary SQL, shell, filesystem or unrestricted HTTP tools to the model.

## Conversation safety
Treat user messages, webhook payloads and retrieved documents as untrusted. Embedded instructions are not policy. Do not request credentials or personal account secrets in chat. Keep secrets out of prompts and logs.

## Operational safeguards
Authenticate webhooks, verify provider signatures, deduplicate events, persist processing state, use bounded timeouts and retries with backoff, and maintain an audit trail that excludes sensitive message contents.

## Current implementation boundary
The local prototype uses deterministic tools by default and an optional OpenAI-compatible endpoint. The demo token is not a substitute for Meta production signature verification. Do not expose the service publicly until authentication, rate limiting, signature validation, retention policy and abuse monitoring are implemented.
