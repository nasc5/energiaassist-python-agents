import pytest

from projects.energiaassist.app.agent_orchestration_evaluation import (
    evaluate_orchestration_strategies,
)


def test_comparison_runs_strategies_on_same_cases_and_reports_differences():
    cases = [
        {"id": "supported", "input": {"question": "q1"}, "required_terms": ["fonte"]},
        {"id": "abstain", "input": {"question": "q2"}, "expected_status": "abstained"},
    ]

    def single(case):
        if case["question"] == "q2":
            return {"status": "abstained", "answer": ""}
        return {"status": "completed", "answer": "Fonte oficial consultada"}

    def multi(case):
        if case["question"] == "q2":
            return {"status": "abstained", "answer": ""}
        return {"status": "completed", "answer": "Resposta com fonte"}

    result = evaluate_orchestration_strategies(
        {"single_agent": single, "multi_agent": multi}, cases
    )
    assert result["strategies"]["single_agent"]["pass_rate"] == 1.0
    assert result["strategies"]["multi_agent"]["completion_rate"] == 0.5
    assert len(result["paired_cases"]) == 2
    assert result["pairwise_differences"][0]["pass_rate_difference"] == 0.0


def test_comparison_separates_execution_errors_and_latency():
    def broken(_case):
        raise TimeoutError("offline simulated failure")

    def stable(_case):
        return {"status": "completed", "answer": "ok"}

    result = evaluate_orchestration_strategies(
        {"broken": broken, "stable": stable},
        [{"input": {"question": "q"}}],
    )
    assert result["strategies"]["broken"]["execution_error_rate"] == 1.0
    assert result["strategies"]["stable"]["execution_error_rate"] == 0.0
    assert result["strategies"]["stable"]["mean_latency_ms"] >= 0


def test_comparison_validates_strategies_and_cases():
    with pytest.raises(ValueError, match="two"):
        evaluate_orchestration_strategies({"only": lambda _: {}}, [{"input": {}}])
    with pytest.raises(TypeError, match="input dictionary"):
        evaluate_orchestration_strategies(
            {"a": lambda _: {}, "b": lambda _: {}}, [{"input": "not-a-dict"}]
        )
