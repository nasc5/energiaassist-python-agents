# Data and validation

The default agent mode is deterministic and local. LLM tool calling requires an OpenAI-compatible endpoint and credentials. WhatsApp webhook verification and outbound delivery require Meta Cloud API configuration. The test suite validates local behavior and idempotency only; no live provider integration is claimed. Demo requests are stored locally, not forwarded to a utility.
