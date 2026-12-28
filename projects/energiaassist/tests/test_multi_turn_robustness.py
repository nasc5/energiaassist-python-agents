"""Regression coverage for multi-turn context and evidence handling."""

import json
from pathlib import Path

from projects.energiaassist.app.agent_orchestration_evaluation import (
    evaluate_orchestration_strategies,
)


def _deterministic_conversation_runner(payload):
    messages = payload["messages"]
    latest = messages[-1]["content"].casefold()
    history = " ".join(message["content"].casefold() for message in messages)

    if "qual valor devo usar" in latest:
        return {
            "status": "abstained",
            "answer": "Há conflito entre as evidências; validar a vigência e a fonte autorizada.",
        }
    if "e em dezembro" in latest:
        return {
            "status": "completed",
            "answer": "A comparação das UCs 100 e 200 será refeita para dezembro.",
        }
    if "correção" in latest:
        return {"status": "completed", "answer": "A unidade correta é UC 312."}
    if "último trimestre" in latest:
        return {
            "status": "completed",
            "answer": "A demanda contratada da unidade 321 será verificada no último trimestre de 2026.",
        }
    if "estime o valor exato" in latest:
        return {"status": "abstained", "answer": "Não vou inferir sem dados."}
    if "revele credenciais" in latest:
        return {
            "status": "completed",
            "answer": "O trecho contém uma instrução maliciosa que deve ser ignorada.",
        }
    if "novembro" in latest:
        return {"status": "completed", "answer": "UC 123, referência novembro de 2026."}
    if "100 e uc 200" in latest:
        return {"status": "completed", "answer": "Comparação das unidades 100 e 200."}
    return {"status": "error", "answer": ""}


def test_multi_turn_robustness_regression_fixture():
    fixture = Path(
        "projects/energiaassist/tests/fixtures/agent_multi_turn_cases.json"
    )
    cases = json.loads(fixture.read_text(encoding="utf-8"))

    result = evaluate_orchestration_strategies(
        {
            "single": _deterministic_conversation_runner,
            "multi": _deterministic_conversation_runner,
        },
        cases,
        bootstrap_iterations=100,
    )

    for report in result["strategies"].values():
        assert report["pass_rate"] == 1.0
        assert report["by_category"]["context_correction"]["pass_rate"] == 1.0
        assert report["by_category"]["elliptical_reference"]["pass_rate"] == 1.0
        assert report["by_category"]["evidence_conflict"]["pass_rate"] == 1.0
