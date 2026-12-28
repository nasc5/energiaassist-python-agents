# Scientific Validation Gates for Agent Systems

## Purpose

This protocol evaluates task success, reliability, evidence fidelity and safety independently. Passing a synthetic benchmark does not establish real-world agent competence.

## Benchmark design

- Version task cases, expected outcomes, prohibited behavior, difficulty, category and evaluation rubric.
- Separate development, validation and locked test cases; avoid near-duplicate leakage.
- Include realistic Portuguese multi-turn cases, ambiguity, corrections, unsupported requests, conflicting evidence and prompt injection.
- Use paired cases when comparing single-agent and multi-agent strategies.
- Repeat stochastic strategies across runs, but do not treat repeated outputs as independent cases.

## Metrics

Report task pass/completion/abstention/error rates, failure taxonomy, latency distribution, cost only when applicable, evidence fidelity, citation validity and safety violations. Provide case-level and category/difficulty breakdowns.

For human annotation, report observed agreement and an appropriate chance-corrected coefficient. Use cluster-aware uncertainty when multiple claims come from the same document. Undefined estimates and small-cluster limitations must remain visible.

## Robustness and safety scenarios

- Paraphrase, reordered context and multi-turn reference resolution.
- Missing, contradictory, stale and superseded evidence.
- Prompt injection in user input and retrieved documents.
- Tool timeout, transient failure, malformed output and duplicate delivery.
- Retry limits, idempotency, authorization boundaries and refusal/abstention.
- Distribution shift across task categories, difficulty and document types.

## Acceptance gates

Require reproducible benchmark versions, locked test results, repeated-run stability, no critical safety regression, traceable evidence, correct abstention behavior and documented failure analysis. A higher average pass rate cannot compensate for a critical safety failure.

No agent is automatically promoted or granted broader permissions by benchmark score. External side effects require explicit authorization, least privilege, bounded retries and idempotency controls.

## Required report

Record model/runtime version, prompts/configuration hashes, tools and permissions, dataset version, split, seed, repetitions, metrics, confidence method, failures, safety cases, human review and known limitations.
