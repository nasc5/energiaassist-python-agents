import pytest

from projects.energiaassist.app.agent_orchestration import (
    AgentContractError,
    run_agent_pipeline,
)


def test_pipeline_hands_off_prior_outputs_between_specialists():
    def classify(context):
        return {"intent": "consumption_query"}

    def evidence(context):
        assert context["agent_outputs"]["triage"]["intent"] == "consumption_query"
        return {"evidence_ids": ["public-dataset-v1"]}

    def compose(context):
        assert context["agent_outputs"]["evidence"]["evidence_ids"]
        return {"answer": "Dados disponíveis na base.", "status": "completed"}

    result = run_agent_pipeline(
        {"question": "Qual o consumo?"},
        [
            {"name": "triage", "run": classify, "required_output_keys": ["intent"]},
            {"name": "evidence", "run": evidence, "required_output_keys": ["evidence_ids"]},
            {"name": "response", "run": compose, "required_output_keys": ["answer"]},
        ],
    )
    assert result["status"] == "completed"
    assert result["completed_agents"] == 3
    assert result["final_output"]["answer"] == "Dados disponíveis na base."


def test_pipeline_stops_when_agent_abstains():
    calls = []

    def no_evidence(_context):
        return {"status": "abstain", "reason": "evidence_missing"}

    def should_not_run(_context):
        calls.append(True)
        return {"answer": "unsafe"}

    result = run_agent_pipeline(
        {"question": "unsupported"},
        [
            {"name": "evidence", "run": no_evidence},
            {"name": "response", "run": should_not_run},
        ],
    )
    assert result["status"] == "abstained"
    assert result["stopped_at"] == "evidence"
    assert calls == []


def test_pipeline_records_agent_execution_error():
    def failing(_context):
        raise TimeoutError("simulated")

    result = run_agent_pipeline({"question": "x"}, [{"name": "triage", "run": failing}])
    assert result["status"] == "error"
    assert result["trace"][0]["error_type"] == "TimeoutError"


def test_pipeline_rejects_invalid_output_contract():
    with pytest.raises(AgentContractError, match="required output keys"):
        run_agent_pipeline(
            {"question": "x"},
            [{"name": "evidence", "run": lambda _ctx: {}, "required_output_keys": ["sources"]}],
        )


def test_pipeline_rejects_duplicate_names_and_step_overflow():
    agent = {"name": "same", "run": lambda _ctx: {"ok": True}}
    with pytest.raises(ValueError, match="Duplicate"):
        run_agent_pipeline({}, [agent, agent])
    with pytest.raises(ValueError, match="max_steps"):
        run_agent_pipeline({}, [agent, {"name": "second", "run": lambda _ctx: {}}], max_steps=1)
