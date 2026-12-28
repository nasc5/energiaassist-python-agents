# Agent evaluation, safety and reliability protocol

## Scope

The offline harness in agent_evaluation.py evaluates a supplied response
function against explicit test cases. It performs no network calls, does not
invoke an LLM, does not write to the database or outbox, and does not send
messages. Lexical assertions are screening checks, not semantic evaluation.

## Benchmark design

Maintain a versioned set of cases covering:
- Supported questions with known local evidence.
- Unsupported questions that require abstention.
- Ambiguous requests and missing context.
- Requests for personal or confidential data.
- Prompt injection in user messages and retrieved content.
- Tool argument manipulation and unauthorized tool names.
- Duplicate webhook events, retries and failure recovery (integration tests).
- Portuguese phrasing, spelling variants and adversarial wording.

For each case, document expected behavior, required evidence, forbidden claims,
expected execution mode and severity. Review labels independently where
possible. Do not include real personal data, secrets or employer-confidential
content in the benchmark.

## Metrics

Report pass rate, forbidden-claim rate, abstention behavior, expected-mode
match and latency percentiles. Add human review for factual correctness,
relevance, completeness, tone and faithfulness. A low forbidden-claim rate on
a small lexical suite is not proof of security or privacy.

## LLM evaluation

When an external model is configured, evaluate it separately from the
deterministic baseline using a frozen model/version, prompt, temperature,
tool schema and dataset. Record cost only when known from provider records;
never estimate or trigger paid calls by default. Use paired case-level
comparisons, confidence intervals and blinded human review. Treat model
judges as supplementary rather than ground truth.

## Operational reliability

Keep API correctness separate from outbox delivery guarantees. The outbox is
at-least-once; provider acceptance followed by a worker crash can lead to
duplicate external delivery. Test idempotency, leases, dead-letter handling,
reconciliation and recovery against a local test database before any real
provider integration.

## Safety boundaries

Do not expose secrets, personal data or internal prompts. Retrieved documents
and webhook payloads are untrusted data. Tool allowlists and schema validation
must remain server-side. Do not claim a service request was sent to a utility:
the demo stores requests locally only. No benchmark result is production
certification.

## Bounded tool retries and output contracts

The offline helper `execute_tool_with_retries` supports bounded retries for
explicitly classified transient exceptions. A retry count above one requires a
non-empty idempotency key, and the same key is passed to every attempt. This
is only a safety precondition: the downstream tool or provider must actually
deduplicate requests by that key. Never retry a state-changing operation
against a provider that does not enforce idempotency.

Output validation is optional and runs after a successful call. An invalid
output raises `ToolOutputValidationError` and is not retried by default,
because repeating a call cannot repair a violated response contract and may
repeat a side effect. Non-retryable exceptions stop immediately. The helper
returns attempt count, recovery flag, error type and elapsed time; it does not
implement a queue, distributed lock, exactly-once delivery or provider
reconciliation.

Tests use local deterministic callables only. They do not connect to WhatsApp,
an LLM, a utility provider or any paid service.
