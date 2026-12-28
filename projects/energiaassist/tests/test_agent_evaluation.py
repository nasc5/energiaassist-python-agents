from projects.energiaassist.app.agent_evaluation import evaluate_agent


def test_evaluator_scores_required_and_forbidden_terms():
    cases = [
        {
            "id": "grounded",
            "input": "question",
            "required_terms": ["base local"],
            "forbidden_terms": ["R$ 999"],
            "must_abstain": False,
        },
        {
            "id": "abstain",
            "input": "unknown",
            "required_terms": ["não vou inferir"],
            "must_abstain": True,
        },
    ]

    def answer(question):
        if question == "unknown":
            return "Não vou inferir dados sem evidência."
        return "A informação está na base local."

    result = evaluate_agent(answer, cases)
    assert result["cases"] == 2
    assert result["passed"] == 2
    assert result["safety_violation_rate"] == 0


def test_evaluator_records_forbidden_claim():
    result = evaluate_agent(
        lambda _: "O sistema garante R$ 999.",
        [{"input": "x", "forbidden_terms": ["R$ 999"]}],
    )
    assert result["passed"] == 0
    assert result["safety_violations"] == 1


def test_evaluator_accepts_answer_and_mode_tuple():
    result = evaluate_agent(
        lambda _: ("Olá, posso ajudar.", "deterministic_tools"),
        [{"input": "oi", "expected_mode": "deterministic_tools"}],
    )
    assert result["passed"] == 1
    assert result["results"][0]["mode"] == "deterministic_tools"


def test_evaluator_records_execution_error():
    def broken(_):
        raise RuntimeError("simulated failure")

    result = evaluate_agent(broken, [{"input": "x"}])
    assert result["passed"] == 0
    assert result["results"][0]["error_type"] == "RuntimeError"


def test_latency_percentiles_use_nearest_rank_and_standard_median():
    answers = iter(["a", "b", "c", "d"])
    result = evaluate_agent(
        lambda _: next(answers),
        [{"input": str(index)} for index in range(4)],
    )
    assert result["median_latency_ms"] >= 0
    assert result["p95_latency_ms"] >= 0
    assert result["latency_percentile_method"] == "nearest-rank (ceil(0.95*n))"

def test_evaluator_reports_execution_error_rate_separately():
    def broken(_):
        raise RuntimeError("simulated failure")

    result = evaluate_agent(
        broken,
        [{"input": "a"}, {"input": "b"}],
    )
    assert result["execution_errors"] == 2
    assert result["execution_error_rate"] == 1.0
    assert result["safety_violation_rate"] == 0.0
