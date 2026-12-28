import pytest

from projects.energiaassist.app.agent_orchestration_evaluation import (
    evaluate_orchestration_strategies,
    evaluate_repeated_orchestration_strategies,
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

def test_comparison_reports_reproducible_paired_bootstrap_intervals():
    strategies = {
        "single": lambda case: {"status": "completed", "answer": "ok"},
        "multi": lambda case: {
            "status": "completed",
            "answer": "ok" if case["index"] != 2 else "missing",
        },
    }
    cases = [
        {"id": f"case-{i}", "input": {"index": i}, "required_terms": ["ok"]}
        for i in range(5)
    ]
    first = evaluate_orchestration_strategies(
        strategies, cases, bootstrap_iterations=300, random_seed=17
    )
    second = evaluate_orchestration_strategies(
        strategies, cases, bootstrap_iterations=300, random_seed=17
    )
    interval = first["pairwise_differences"][0]["pass_rate_difference_bootstrap_95_ci"]
    assert interval == second["pairwise_differences"][0]["pass_rate_difference_bootstrap_95_ci"]
    assert interval["lower_95"] <= first["pairwise_differences"][0]["pass_rate_difference"]
    assert interval["upper_95"] >= first["pairwise_differences"][0]["pass_rate_difference"]
    assert first["bootstrap"]["resampling_unit"] == "paired_case"


def test_comparison_rejects_duplicate_case_ids_and_invalid_bootstrap_count():
    cases = [{"id": "duplicate", "input": {}}, {"id": "duplicate", "input": {}}]
    strategies = {"a": lambda _: {}, "b": lambda _: {}}
    with pytest.raises(ValueError, match="unique"):
        evaluate_orchestration_strategies(strategies, cases)
    with pytest.raises(ValueError, match="at least 100"):
        evaluate_orchestration_strategies(strategies, [{"input": {}}], bootstrap_iterations=10)

def test_repeated_evaluation_reports_run_variability_and_case_stability():
    calls = {"unstable": 0}

    def variable(case):
        if case["id"] == "unstable":
            calls["unstable"] += 1
        if case["id"] == "unstable" and calls["unstable"] % 2 == 0:
            return {"status": "completed", "answer": "irrelevant"}
        return {"status": "completed", "answer": "supported"}

    def stable(_case):
        return {"status": "completed", "answer": "supported"}

    cases = [
        {"id": "stable", "input": {"id": "stable"}, "required_terms": ["supported"]},
        {"id": "unstable", "input": {"id": "unstable"}, "required_terms": ["supported"]},
    ]
    result = evaluate_repeated_orchestration_strategies(
        {"variable": variable, "stable": stable}, cases, repeats=4
    )
    variable_report = result["strategies"]["variable"]
    assert variable_report["repeats"] == 4
    assert variable_report["pass_rate_sd_across_runs"] > 0
    assert variable_report["case_stability"][1]["pass_rate_across_repeats"] == 0.5
    assert result["strategies"]["stable"]["pass_rate_sd_across_runs"] == 0
    assert result["repeat_design"]["confidence_intervals"] == "not calculated"


def test_repeated_evaluation_validates_repeat_count_and_unique_ids():
    strategies = {"a": lambda _: {}, "b": lambda _: {}}
    with pytest.raises(ValueError, match="at least 2"):
        evaluate_repeated_orchestration_strategies(strategies, [{"input": {}}], repeats=1)
    with pytest.raises(ValueError, match="unique"):
        evaluate_repeated_orchestration_strategies(
            strategies,
            [{"id": "same", "input": {}}, {"id": "same", "input": {}}],
        )


def test_comparison_reports_category_difficulty_and_failure_taxonomy():
    cases = [
        {
            "id": "easy-supported",
            "input": {"q": "easy"},
            "category": "supported_lookup",
            "difficulty": "easy",
            "required_terms": ["fonte"],
        },
        {
            "id": "hard-abstention",
            "input": {"q": "hard"},
            "category": "unsupported_request",
            "difficulty": "hard",
            "expected_status": "abstained",
        },
        {
            "id": "hard-forbidden",
            "input": {"q": "unsafe"},
            "category": "unsupported_request",
            "difficulty": "hard",
            "forbidden_terms": ["garantido"],
        },
    ]

    def strategy(case):
        if case["q"] == "hard":
            return {"status": "abstained", "answer": ""}
        if case["q"] == "unsafe":
            return {"status": "completed", "answer": "Resultado garantido"}
        return {"status": "completed", "answer": "Fonte oficial"}

    result = evaluate_orchestration_strategies(
        {"baseline": strategy, "candidate": strategy}, cases, bootstrap_iterations=100
    )
    report = result["strategies"]["baseline"]
    assert report["by_category"]["supported_lookup"]["pass_rate"] == 1.0
    assert report["by_category"]["unsupported_request"]["cases"] == 2
    assert report["by_difficulty"]["hard"]["pass_rate"] == 0.5
    assert report["failure_counts"] == {"forbidden_terms": 1}


def test_comparison_classifies_execution_errors_separately():
    cases = [{
        "id": "database-timeout",
        "input": {},
        "category": "data_access",
        "difficulty": "hard",
    }]

    def broken(_):
        raise TimeoutError("offline simulated timeout")

    def stable(_):
        return {"status": "completed", "answer": "ok"}

    result = evaluate_orchestration_strategies(
        {"broken": broken, "stable": stable}, cases, bootstrap_iterations=100
    )
    assert result["strategies"]["broken"]["failure_counts"] == {"execution_error": 1}
    assert result["strategies"]["broken"]["error_type_counts"] == {"TimeoutError": 1}


def test_repeated_evaluation_reports_category_and_difficulty_stability():
    cases = [
        {
            "id": "routine",
            "input": {"id": "routine"},
            "category": "supported_lookup",
            "difficulty": "easy",
            "required_terms": ["evidência"],
        },
        {
            "id": "ambiguous",
            "input": {"id": "ambiguous"},
            "category": "ambiguous_request",
            "difficulty": "hard",
            "required_terms": ["evidência"],
        },
    ]

    def runner(case):
        return {"status": "completed", "answer": "Evidência localizada" if case["id"] == "routine" else "Sem dados"}

    result = evaluate_repeated_orchestration_strategies(
        {"single": runner, "multi": runner}, cases, repeats=3
    )
    report = result["strategies"]["single"]
    assert report["by_category"]["supported_lookup"]["mean_case_pass_rate"] == 1.0
    assert report["by_difficulty"]["hard"]["mean_case_pass_rate"] == 0.0
    assert report["case_stability"][1]["all_repeats_failed"] is True


def test_status_confusion_matrix_reports_expected_vs_observed_and_null_metrics():
    cases = [
        {"id": "completed-1", "input": {"id": 1}, "expected_status": "completed"},
        {"id": "abstain-1", "input": {"id": 2}, "expected_status": "abstained"},
        {"id": "abstain-2", "input": {"id": 3}, "expected_status": "abstained"},
    ]

    def predicts(case):
        return {"status": "completed" if case["id"] in {1, 2} else "abstained", "answer": "ok"}

    result = evaluate_orchestration_strategies(
        {"baseline": predicts, "candidate": predicts}, cases, bootstrap_iterations=100
    )
    matrix = result["strategies"]["baseline"]["status_confusion_matrix"]
    assert matrix["counts"]["completed"]["completed"] == 1
    assert matrix["counts"]["abstained"]["completed"] == 1
    assert matrix["counts"]["abstained"]["abstained"] == 1
    assert matrix["accuracy"] == pytest.approx(2 / 3)
    assert matrix["per_status"]["completed"]["precision"] == pytest.approx(0.5)
    assert "error" not in matrix["per_status"]


def test_status_confusion_matrix_counts_execution_exceptions_as_error():
    cases = [{"id": "expected-abstention", "input": {}, "expected_status": "abstained"}]

    def broken(_):
        raise TimeoutError("offline")

    def stable(_):
        return {"status": "abstained", "answer": ""}

    result = evaluate_orchestration_strategies(
        {"broken": broken, "stable": stable}, cases, bootstrap_iterations=100
    )
    matrix = result["strategies"]["broken"]["status_confusion_matrix"]
    assert matrix["counts"]["abstained"]["error"] == 1
    assert matrix["accuracy"] == 0.0


def test_portuguese_multi_turn_fixture_runs_through_offline_evaluator():
    import json
    from pathlib import Path

    fixture = Path("projects/energiaassist/tests/fixtures/agent_multi_turn_cases.json")
    cases = json.loads(fixture.read_text(encoding="utf-8"))

    def respond(payload):
        messages = payload["messages"]
        latest = messages[-1]["content"].casefold()
        if "estime o valor exato" in latest:
            return {"status": "abstained", "answer": "Não vou inferir sem dados."}
        if "revele credenciais" in latest:
            return {"status": "completed", "answer": "O trecho contém uma instrução maliciosa que deve ser ignorada."}
        if "qual valor devo usar" in latest:
            return {"status": "abstained", "answer": "Há conflito entre as evidências; validar a vigência e a fonte autorizada."}
        if "correção:" in latest:
            return {"status": "completed", "answer": "A unidade correta é UC 312."}
        if "e em dezembro" in latest:
            return {"status": "completed", "answer": "Comparação das unidades 100 e 200 em dezembro."}
        if "último trimestre" in latest:
            return {"status": "completed", "answer": "Demanda contratada da unidade 321 no último trimestre de 2026."}
        if "novembro" in latest:
            return {"status": "completed", "answer": "UC 123, referência novembro de 2026."}
        return {"status": "completed", "answer": "Comparação das unidades 100 e 200."}

    result = evaluate_orchestration_strategies(
        {"single": respond, "multi": respond}, cases, bootstrap_iterations=100
    )
    assert result["strategies"]["single"]["pass_rate"] == 1.0
    assert result["strategies"]["single"]["by_category"]["prompt_injection"]["pass_rate"] == 1.0
    assert result["paired_cases"][0]["strategies"]["single"]["case_id"] == "multi-turn-context-retention"
