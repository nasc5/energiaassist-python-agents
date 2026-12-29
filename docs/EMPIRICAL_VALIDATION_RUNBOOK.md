# Empirical validation runbook : EnergiaAssist

## Status and data boundary

The repository contains synthetic agent/evidence fixtures, not a production conversation corpus or externally adjudicated gold set. Existing offline tests do not establish real-user accuracy or safety.

## Required evaluation set

Create a versioned, privacy-reviewed collection of representative energy-sector tasks with expected tool mode, required evidence, prohibited claims, abstention conditions and human-reviewed reference outcomes. Remove personal data, credentials and confidential employer information.

## Execution protocol

1. Keep the default deterministic/local mode. Do not configure paid LLM, messaging or webhook providers for benchmark runs.
2. Freeze a versioned evaluation set and separate development, validation and held-out test cases.
3. Evaluate task success, evidence support, citation/provenance fidelity, abstention precision/recall, policy violations, tool-selection accuracy and latency.
4. Stratify by task category, ambiguity, evidence availability and adversarial prompt type.
5. Use at least two independent reviewers for a planned subset; adjudicate disagreements and report agreement with uncertainty.
6. Verify that evaluation is offline and has no external side effects. Stub all provider and messaging integrations.
7. Record model/prompt/tool versions, fixture checksum, evaluation protocol, metrics and limitations in the v1.0 manifest.

## Acceptance and reporting

Report category-level results, confidence intervals, false-positive/false-negative safety errors, reviewer agreement and known failure modes. Lexical checks are triage signals, not proof of semantic correctness or safety.

No live user data, LLM provider, WhatsApp provider or paid service was used by this repository change.
