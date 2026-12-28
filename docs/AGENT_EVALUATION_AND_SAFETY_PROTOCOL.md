# Agent Evaluation, Reliability and Safety Protocol

## Purpose

This protocol defines an offline-first evaluation approach for tool-using assistants. Passing a benchmark does not establish that an agent is safe for unrestricted or public production use.

## 1. Define the task and allowed actions

For each agent, specify its purpose, inputs, outputs, permitted tools, prohibited actions, data access and escalation/abstention conditions. Use least privilege. Separate read-only analysis from state-changing actions and require explicit authorization for external side effects.

## 2. Build deterministic offline cases

Maintain versioned test cases covering normal requests, missing information, ambiguous intent, unsupported claims, tool errors, timeouts, malformed tool outputs, duplicate requests, retries and partial failures. Use deterministic stubs for external systems so core tests run without paid APIs or live accounts.

Label simulated outputs and synthetic fixtures. Do not describe offline benchmark results as real-world service performance.

## 3. Quality and evidence

Measure task success, factual support, correct tool selection, argument validity, output schema compliance, appropriate clarification and abstention. Require the agent to distinguish retrieved facts from assumptions and to avoid claiming that an action succeeded before the tool confirms success.

## 4. Reliability and idempotency

Measure latency distributions (not only averages), timeout rate, tool error rate, retry count, recovery rate and duplicate side effects. Retries must be bounded and use exponential backoff where appropriate. Only retry state-changing operations when an idempotency contract or provider-side deduplication makes it safe.

Document delivery semantics explicitly. An outbox commonly provides at-least-once delivery; it does not guarantee exactly-once external effects.

## 5. Security and red-team coverage

Test prompt injection in user input and retrieved content, secret disclosure attempts, unauthorized tool invocation, privilege escalation, unsafe URL/file inputs, cross-session data leakage and forged tool results. Treat model-generated tool arguments as untrusted and validate them server-side.

Use allowlists and authorization checks for tools. Redaction patterns and keyword filters are defense-in-depth signals, not complete data-loss prevention or prompt-injection defenses.

## 6. Human authorization and external effects

Before sending messages, creating bookings, changing records, publishing data or incurring costs, require the relevant user authorization. Clearly communicate the exact action and its consequences. Never imply an external action occurred when only a local simulation or draft was produced.

## 7. Evaluation design and reporting

Keep a held-out adversarial set. Report per-category results, not only one aggregate score. Separate execution errors from safety violations and task-quality failures. Record benchmark version, case IDs, code commit, model/provider configuration, tool stubs and random seed.

For latency, report p50, p95 and sample size. For rates, include numerator and denominator. Investigate regressions by category before changing thresholds.

## Minimum release checklist

- Tool inventory, permissions and prohibited actions documented.
- Server-side validation of tool inputs and outputs.
- Explicit authorization for consequential external actions.
- Bounded retries and safe idempotency behavior.
- Offline tests for missing evidence, injection and secret requests.
- Execution failures separated from safety failures.
- Held-out tests and reproducible configuration.
- Operational limits, retention and monitoring documented.

## Interpretation limits

A finite test suite cannot prove safety. Passing tests provide evidence only for the scenarios, configurations and versions tested. Human oversight, least privilege and production monitoring remain necessary.