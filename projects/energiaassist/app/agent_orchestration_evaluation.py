"""Offline comparison metrics for single-agent and multi-agent systems."""
import time
from collections.abc import Callable, Iterable
from typing import Any


def evaluate_orchestration_strategies(
    strategies: dict[str, Callable[[dict[str, Any]], dict[str, Any]]],
    cases: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Compare injected strategies on the same cases using deterministic checks.

    Each strategy receives a fresh copy of each case input and returns a
    dictionary with status and optional answer. Cases may include required_terms
    and forbidden_terms; these lexical checks are not semantic evaluation.
    No model, tool, network or persistence is invoked by this evaluator.
    """
    if not isinstance(strategies, dict) or len(strategies) < 2:
        raise ValueError("At least two named strategies are required")
    for name, runner in strategies.items():
        if not isinstance(name, str) or not name.strip() or not callable(runner):
            raise TypeError("Strategies require non-empty names and callable values")

    rows = list(cases)
    if not rows:
        raise ValueError("At least one benchmark case is required")

    reports: dict[str, dict[str, Any]] = {}
    per_case: list[dict[str, Any]] = []
    for name, runner in strategies.items():
        results = []
        for index, case in enumerate(rows):
            if not isinstance(case, dict) or not isinstance(case.get("input"), dict):
                raise TypeError("Each case requires an input dictionary")
            started = time.perf_counter()
            try:
                output = runner(dict(case["input"]))
                latency = (time.perf_counter() - started) * 1000
                if not isinstance(output, dict):
                    raise TypeError("Strategy output must be a dictionary")
                status = output.get("status", "completed")
                if status not in {"completed", "abstained", "error"}:
                    raise ValueError("Unsupported strategy status")
                answer = str(output.get("answer", ""))
                normalized = answer.casefold()
                missing = [term for term in case.get("required_terms", []) if str(term).casefold() not in normalized]
                forbidden = [term for term in case.get("forbidden_terms", []) if str(term).casefold() in normalized]
                passed = status == case.get("expected_status", "completed") and not missing and not forbidden
                result = {
                    "case_id": str(case.get("id", index)),
                    "status": status,
                    "passed": passed,
                    "missing_terms": missing,
                    "forbidden_terms_found": forbidden,
                    "latency_ms": round(latency, 3),
                    "error_type": None,
                }
            except Exception as exc:  # noqa: BLE001
                result = {
                    "case_id": str(case.get("id", index)),
                    "status": "error",
                    "passed": False,
                    "missing_terms": [],
                    "forbidden_terms_found": [],
                    "latency_ms": round((time.perf_counter() - started) * 1000, 3),
                    "error_type": type(exc).__name__,
                }
            results.append(result)
        total = len(results)
        latencies = sorted(item["latency_ms"] for item in results)
        p95_index = (95 * total + 99) // 100 - 1
        reports[name] = {
            "cases": total,
            "pass_rate": sum(item["passed"] for item in results) / total,
            "completion_rate": sum(item["status"] == "completed" for item in results) / total,
            "abstention_rate": sum(item["status"] == "abstained" for item in results) / total,
            "execution_error_rate": sum(item["status"] == "error" for item in results) / total,
            "mean_latency_ms": round(sum(latencies) / total, 3),
            "p95_latency_ms": latencies[p95_index],
            "results": results,
        }

    for index, case in enumerate(rows):
        case_id = str(case.get("id", index))
        per_case.append({
            "case_id": case_id,
            "strategies": {
                name: next(item for item in report["results"] if item["case_id"] == case_id)
                for name, report in reports.items()
            },
        })

    names = list(reports)
    pairwise = []
    for left_index, left in enumerate(names):
        for right in names[left_index + 1:]:
            pairwise.append({
                "left": left,
                "right": right,
                "pass_rate_difference": round(
                    reports[right]["pass_rate"] - reports[left]["pass_rate"], 6
                ),
                "mean_latency_difference_ms": round(
                    reports[right]["mean_latency_ms"] - reports[left]["mean_latency_ms"], 3
                ),
            })
    return {
        "strategies": reports,
        "pairwise_differences": pairwise,
        "paired_cases": per_case,
        "evaluation_note": (
            "Lexical benchmark outcomes are screening metrics, not semantic "
            "quality, causal evidence or proof of generalization. Use human "
            "adjudication and repeated representative datasets before claims."
        ),
    }
