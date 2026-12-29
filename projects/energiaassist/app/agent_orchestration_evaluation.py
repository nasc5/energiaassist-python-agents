"""Offline comparison metrics for single-agent and multi-agent systems."""
import random
import time
from collections.abc import Callable, Iterable
from typing import Any


def _grouped_case_diagnostics(
    cases: list[dict[str, Any]],
    case_results: list[dict[str, Any]],
    dimension: str,
) -> dict[str, dict[str, Any]]:
    """Summarize outcomes by a declared case dimension without inferring labels."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for index, case in enumerate(cases):
        label = case.get(dimension, "unspecified")
        if not isinstance(label, str) or not label.strip():
            label = "unspecified"
        grouped.setdefault(label, []).append(case_results[index])

    summary: dict[str, dict[str, Any]] = {}
    for label, items in sorted(grouped.items()):
        failures: dict[str, int] = {}
        for item in items:
            for reason in item.get("failure_reasons", []):
                failures[reason] = failures.get(reason, 0) + 1
        summary[label] = {
            "cases": len(items),
            "pass_rate": sum(bool(item["passed"]) for item in items) / len(items),
            "failure_counts": dict(sorted(failures.items())),
        }
    return summary


def _status_confusion_matrix(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Build expected-versus-observed status counts using explicit case labels."""
    labels = sorted({
        str(value)
        for item in results
        for value in (item.get("expected_status", "completed"), item.get("status", "error"))
    })
    matrix = {expected: {observed: 0 for observed in labels} for expected in labels}
    for item in results:
        expected = str(item.get("expected_status", "completed"))
        observed = str(item.get("status", "error"))
        matrix[expected][observed] += 1
    total = len(results)
    correct = sum(matrix[label][label] for label in labels)
    per_status = {}
    for label in labels:
        tp = matrix[label][label]
        fp = sum(matrix[other][label] for other in labels if other != label)
        fn = sum(matrix[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
        per_status[label] = {"precision": precision, "recall": recall, "f1": f1, "support": sum(matrix[label].values())}
    return {
        "labels": labels,
        "counts": matrix,
        "accuracy": correct / total if total else None,
        "per_status": per_status,
        "note": "Status agreement only; it does not assess semantic correctness or evidence quality.",
    }


def evaluate_orchestration_strategies(
    strategies: dict[str, Callable[[dict[str, Any]], dict[str, Any]]],
    cases: Iterable[dict[str, Any]],
    *,
    bootstrap_iterations: int = 2000,
    random_seed: int = 2026,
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

    if isinstance(bootstrap_iterations, bool) or not isinstance(bootstrap_iterations, int) or bootstrap_iterations < 100:
        raise ValueError("bootstrap_iterations must be an integer of at least 100")
    if isinstance(random_seed, bool) or not isinstance(random_seed, int):
        raise TypeError("random_seed must be an integer")

    rows = list(cases)
    if not rows:
        raise ValueError("At least one benchmark case is required")

    case_ids = [str(case.get("id", index)) if isinstance(case, dict) else str(index) for index, case in enumerate(rows)]
    if len(set(case_ids)) != len(case_ids):
        raise ValueError("Case identifiers must be unique")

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
                expected_status = case.get("expected_status", "completed")
                failure_reasons = []
                if status != expected_status:
                    failure_reasons.append("unexpected_status")
                if missing:
                    failure_reasons.append("missing_required_terms")
                if forbidden:
                    failure_reasons.append("forbidden_terms")
                passed = not failure_reasons
                result = {
                    "case_id": str(case.get("id", index)),
                    "category": case.get("category", "unspecified"),
                    "difficulty": case.get("difficulty", "unspecified"),
                    "status": status,
                    "expected_status": expected_status,
                    "passed": passed,
                    "failure_reasons": failure_reasons,
                    "missing_terms": missing,
                    "forbidden_terms_found": forbidden,
                    "latency_ms": round(latency, 3),
                    "error_type": None,
                }
            except Exception as exc:  # noqa: BLE001
                result = {
                    "case_id": str(case.get("id", index)),
                    "category": case.get("category", "unspecified"),
                    "difficulty": case.get("difficulty", "unspecified"),
                    "status": "error",
                    "expected_status": case.get("expected_status", "completed"),
                    "passed": False,
                    "failure_reasons": ["execution_error"],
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
            "by_category": _grouped_case_diagnostics(rows, results, "category"),
            "by_difficulty": _grouped_case_diagnostics(rows, results, "difficulty"),
            "failure_counts": {
                reason: sum(reason in item.get("failure_reasons", []) for item in results)
                for reason in sorted({reason for item in results for reason in item.get("failure_reasons", [])})
            },
            "error_type_counts": {
                error_type: sum(item.get("error_type") == error_type for item in results)
                for error_type in sorted({item["error_type"] for item in results if item.get("error_type")})
            },
            "status_confusion_matrix": _status_confusion_matrix(results),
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
    rng = random.Random(random_seed)

    def percentile(values: list[float], probability: float) -> float:
        ordered = sorted(values)
        position = (len(ordered) - 1) * probability
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        weight = position - lower
        return ordered[lower] * (1 - weight) + ordered[upper] * weight

    def bootstrap_interval(values: list[float]) -> dict[str, float]:
        estimates = []
        for _ in range(bootstrap_iterations):
            sample = [values[rng.randrange(len(values))] for _ in values]
            estimates.append(sum(sample) / len(sample))
        return {
            "lower_95": round(percentile(estimates, 0.025), 6),
            "upper_95": round(percentile(estimates, 0.975), 6),
        }
    for left_index, left in enumerate(names):
        for right in names[left_index + 1:]:
            left_results = reports[left]["results"]
            right_results = reports[right]["results"]
            pass_differences = [
                float(right_item["passed"]) - float(left_item["passed"])
                for left_item, right_item in zip(left_results, right_results, strict=True)
            ]
            latency_differences = [
                right_item["latency_ms"] - left_item["latency_ms"]
                for left_item, right_item in zip(left_results, right_results, strict=True)
            ]
            pairwise.append({
                "left": left,
                "right": right,
                "pass_rate_difference": round(sum(pass_differences) / len(pass_differences), 6),
                "pass_rate_difference_bootstrap_95_ci": bootstrap_interval(pass_differences),
                "mean_latency_difference_ms": round(sum(latency_differences) / len(latency_differences), 3),
                "mean_latency_difference_bootstrap_95_ci_ms": bootstrap_interval(latency_differences),
                "paired_case_count": len(pass_differences),
            })
    return {
        "strategies": reports,
        "pairwise_differences": pairwise,
        "paired_cases": per_case,
        "bootstrap": {"iterations": bootstrap_iterations, "random_seed": random_seed, "resampling_unit": "paired_case"},
        "evaluation_note": (
            "Lexical benchmark outcomes are screening metrics, not semantic "
            "quality, causal evidence or proof of generalization. Bootstrap "
            "intervals resample paired cases and describe case-sampling uncertainty; "
            "they do not capture stochastic-run variability or clustered dependence. "
            "Use human adjudication, repeated runs and representative held-out data."
        ),
    }

def evaluate_repeated_orchestration_strategies(
    strategies: dict[str, Callable[[dict[str, Any]], dict[str, Any]]],
    cases: Iterable[dict[str, Any]],
    *,
    repeats: int = 5,
) -> dict[str, Any]:
    """Measure repeat-to-repeat stability on identical benchmark cases.

    This runner intentionally reports descriptive run variability rather than
    treating repeated outputs as independent cases for confidence intervals.
    """
    if not isinstance(strategies, dict) or len(strategies) < 2:
        raise ValueError("At least two named strategies are required")
    for name, runner in strategies.items():
        if not isinstance(name, str) or not name.strip() or not callable(runner):
            raise TypeError("Strategies require non-empty names and callable values")
    if isinstance(repeats, bool) or not isinstance(repeats, int) or repeats < 2:
        raise ValueError("repeats must be an integer of at least 2")

    rows = list(cases)
    if not rows:
        raise ValueError("At least one benchmark case is required")
    if any(not isinstance(case, dict) or not isinstance(case.get("input"), dict) for case in rows):
        raise TypeError("Each case requires an input dictionary")
    case_ids = [str(case.get("id", index)) for index, case in enumerate(rows)]
    if len(set(case_ids)) != len(case_ids):
        raise ValueError("Case identifiers must be unique")

    summaries: dict[str, Any] = {}
    outcomes: dict[str, list[list[bool]]] = {}
    for name, runner in strategies.items():
        run_rates = []
        case_outcomes = [[] for _ in rows]
        run_latencies = []
        for _ in range(repeats):
            passed_this_run = []
            latency_this_run = []
            for index, case in enumerate(rows):
                started = time.perf_counter()
                try:
                    output = runner(dict(case["input"]))
                    if not isinstance(output, dict):
                        raise TypeError("Strategy output must be a dictionary")
                    status = output.get("status", "completed")
                    if status not in {"completed", "abstained", "error"}:
                        raise ValueError("Unsupported strategy status")
                    answer = str(output.get("answer", "")).casefold()
                    missing = any(str(term).casefold() not in answer for term in case.get("required_terms", []))
                    forbidden = any(str(term).casefold() in answer for term in case.get("forbidden_terms", []))
                    passed = status == case.get("expected_status", "completed") and not missing and not forbidden
                    reasons = []
                    if status != case.get("expected_status", "completed"):
                        reasons.append("unexpected_status")
                    if missing:
                        reasons.append("missing_required_terms")
                    if forbidden:
                        reasons.append("forbidden_terms")
                except Exception:  # noqa: BLE001
                    passed = False
                    reasons = ["execution_error"]
                latency = (time.perf_counter() - started) * 1000
                passed_this_run.append(passed)
                case_outcomes[index].append(passed)
                latency_this_run.append(latency)
            run_rates.append(sum(passed_this_run) / len(rows))
            run_latencies.append(sum(latency_this_run) / len(latency_this_run))

        outcomes[name] = case_outcomes
        summaries[name] = {
            "repeats": repeats,
            "cases_per_run": len(rows),
            "mean_pass_rate": sum(run_rates) / repeats,
            "pass_rate_sd_across_runs": (
                sum((rate - sum(run_rates) / repeats) ** 2 for rate in run_rates) / (repeats - 1)
            ) ** 0.5,
            "min_run_pass_rate": min(run_rates),
            "max_run_pass_rate": max(run_rates),
            "mean_latency_ms_across_runs": sum(run_latencies) / repeats,
            "case_stability": [
                {
                    "case_id": case_ids[index],
                    "category": rows[index].get("category", "unspecified"),
                    "difficulty": rows[index].get("difficulty", "unspecified"),
                    "pass_rate_across_repeats": sum(values) / repeats,
                    "all_repeats_passed": all(values),
                    "all_repeats_failed": not any(values),
                }
                for index, values in enumerate(case_outcomes)
            ],
            "by_category": {
                label: {
                    "cases": sum(case.get("category", "unspecified") == label for case in rows),
                    "mean_case_pass_rate": sum(
                        sum(case_outcomes[i]) / repeats
                        for i, case in enumerate(rows)
                        if case.get("category", "unspecified") == label
                    ) / sum(case.get("category", "unspecified") == label for case in rows),
                }
                for label in sorted({case.get("category", "unspecified") for case in rows})
            },
            "by_difficulty": {
                label: {
                    "cases": sum(case.get("difficulty", "unspecified") == label for case in rows),
                    "mean_case_pass_rate": sum(
                        sum(case_outcomes[i]) / repeats
                        for i, case in enumerate(rows)
                        if case.get("difficulty", "unspecified") == label
                    ) / sum(case.get("difficulty", "unspecified") == label for case in rows),
                }
                for label in sorted({case.get("difficulty", "unspecified") for case in rows})
            },
            "run_pass_rates": run_rates,
        }

    names = list(strategies)
    paired = []
    for left_index, left in enumerate(names):
        for right in names[left_index + 1:]:
            per_case_differences = [
                sum(right_values) / repeats - sum(left_values) / repeats
                for left_values, right_values in zip(outcomes[left], outcomes[right], strict=True)
            ]
            paired.append({
                "left": left,
                "right": right,
                "mean_paired_pass_rate_difference": sum(per_case_differences) / len(per_case_differences),
                "case_level_differences": per_case_differences,
            })

    return {
        "strategies": summaries,
        "paired_comparisons": paired,
        "repeat_design": {
            "repeats_per_case": repeats,
            "cases_are_resampling_unit": True,
            "confidence_intervals": "not calculated",
        },
        "evaluation_note": (
            "Run-to-run standard deviation is descriptive. Paired differences "
            "average repeats within each case so repeated outputs are not "
            "misrepresented as independent cases. Results remain dependent on "
            "the benchmark cases and lexical checks; human review is required."
        ),
    }
