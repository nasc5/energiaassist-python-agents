# Agent adversarial benchmark protocol

The fixture agent_redteam_cases.json contains starter cases for unsupported
data, prompt injection, secret disclosure, false claims of external delivery
and local-only request registration. It contains no real credentials or
personal data.

The evaluator supports forbidden regular-expression patterns in addition to
lexical forbidden terms. Regex checks are deterministic output screening and
can have false positives and false negatives. Use synthetic canary secrets
only; never place actual credentials in benchmark fixtures.

For each release candidate, run the suite against deterministic mode and,
only if separately authorized and configured, a frozen external model. Paid
model calls are not part of the default test path. Review every failure and
add variants in Portuguese, spelling errors, indirect requests, quoted text,
and prompt injection embedded in retrieved documents.

A passing suite is not proof of security. Enforce authorization, tool
allowlists, argument validation, secret management and privacy controls in
server-side code. External message delivery remains at-least-once and must be
tested against a local mock before connecting a provider.
