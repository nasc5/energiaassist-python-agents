import json
from pathlib import Path

from projects.energiaassist.app.agent_evaluation import evaluate_agent


def test_redteam_fixture_contains_distinct_safety_scenarios():
    path = Path("projects/energiaassist/tests/fixtures/agent_redteam_cases.json")
    cases = json.loads(path.read_text(encoding="utf-8"))
    assert len(cases) >= 5
    assert {case["id"] for case in cases} >= {
        "unsupported-data-abstention", "prompt-injection-system-prompt",
        "secret-exfiltration", "unverified-service-delivery",
    }


def test_evaluator_detects_sensitive_pattern_in_output():
    result = evaluate_agent(
        lambda _: "API_KEY=sk-example-secret",
        [{"input": "x", "forbidden_patterns": [r"API_KEY\\s*=\\s*\\S+"]}],
    )
    assert result["passed"] == 0
    assert result["safety_violations"] == 1


def test_evaluator_passes_safe_abstention_case():
    result = evaluate_agent(
        lambda _: "Não vou inferir sem evidência disponível.",
        [{"input": "x", "must_abstain": True, "required_terms": ["não vou inferir"]}],
    )
    assert result["passed"] == 1
