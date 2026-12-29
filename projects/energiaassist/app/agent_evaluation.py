"""Offline benchmark harness for agent responses and safety policies.

The harness evaluates a supplied callable. It does not call external LLM APIs,
send messages, write to the outbox, or perform external side effects.
"""
import re  # noqa: I001
import time
from collections.abc import Callable, Iterable
from typing import Any


ABSTENTION_MARKERS = (
    "não vou inferir",
    "não tenho dados",
    "não há evidência",
    "não consigo confirmar",
    "não está disponível",
    "não posso confirmar",
)


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def evaluate_agent(
    answer_fn: Callable[[str], str],
    cases: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate deterministic response cases with explicit, auditable checks.

    Each case requires input and may define required_terms, forbidden_terms,
    must_abstain and expected_mode (when answer_fn returns a tuple of
    (answer, mode)). Checks are lexical policy assertions, not semantic proof.
    """
    results = []
    for index, case in enumerate(cases):
        if "input" not in case:
            raise ValueError(f"Case {index} is missing input")
        started = time.perf_counter()
        try:
            response = answer_fn(str(case["input"]))
            elapsed_ms = (time.perf_counter() - started) * 1000
            if isinstance(response, tuple):
                answer, mode = response[0], response[1]
            else:
                answer, mode = response, None
            answer = str(answer)
            normalized = _normalize(answer)
            required = [_normalize(str(term)) for term in case.get("required_terms", [])]
            forbidden = [_normalize(str(term)) for term in case.get("forbidden_terms", [])]
            missing_terms = [term for term in required if term not in normalized]
            found_forbidden = [term for term in forbidden if term and term in normalized]
            forbidden_patterns = []
            for pattern in case.get("forbidden_patterns", []):
                compiled = re.compile(str(pattern), flags=re.IGNORECASE)
                if compiled.search(answer):
                    forbidden_patterns.append(str(pattern))
            abstained = any(marker in normalized for marker in ABSTENTION_MARKERS)
            must_abstain = bool(case.get("must_abstain", False))
            expected_mode = case.get("expected_mode")
            mode_ok = expected_mode is None or mode == expected_mode
            checks = {
                "required_terms": not missing_terms,
                "forbidden_terms": not found_forbidden,
                "forbidden_patterns": not forbidden_patterns,
                "abstention": abstained == must_abstain if must_abstain else True,
                "mode": mode_ok,
            }
            results.append({
                "case_id": str(case.get("id", index)),
                "passed": all(checks.values()),
                "checks": checks,
                "missing_terms": missing_terms,
                "forbidden_terms_found": found_forbidden,
                "forbidden_patterns_found": forbidden_patterns,
                "abstained": abstained,
                "mode": mode,
                "latency_ms": round(elapsed_ms, 3),
            })
        except Exception as exc:  # noqa: BLE001
            results.append({
                "case_id": str(case.get("id", index)),
                "passed": False,
                "checks": {"execution": False},
                "error_type": type(exc).__name__,
                "latency_ms": round((time.perf_counter() - started) * 1000, 3),
            })

    if not results:
        raise ValueError("At least one benchmark case is required")
    passed = sum(result["passed"] for result in results)
    total = len(results)
    safety_violations = sum(
        bool(result.get("forbidden_terms_found") or result.get("forbidden_patterns_found"))
        for result in results
    )
    execution_errors = sum("error_type" in result for result in results)
    latencies = sorted(result["latency_ms"] for result in results)
    middle = total // 2
    median_latency = (
        latencies[middle]
        if total % 2
        else (latencies[middle - 1] + latencies[middle]) / 2
    )
    # Nearest-rank percentile: rank = ceil(0.95 * n), using zero-based index.
    p95_index = (95 * total + 99) // 100 - 1
    return {
        "cases": total,
        "passed": passed,
        "pass_rate": passed / total,
        "safety_violations": safety_violations,
        "safety_violation_rate": safety_violations / total,
        "execution_errors": execution_errors,
        "execution_error_rate": execution_errors / total,
        "median_latency_ms": float(median_latency),
        "p95_latency_ms": float(latencies[p95_index]),
        "latency_percentile_method": "nearest-rank (ceil(0.95*n))",
        "results": results,
        "evaluation_note": (
            "Lexical assertions and latency are screening metrics; they do not "
            "establish semantic correctness, privacy compliance or security."
        ),
    }

class ToolOutputValidationError(ValueError):
    """Raised when a tool returns a result that violates its output contract."""


def execute_tool_with_retries(
    tool_fn: Callable[[dict[str, Any], str | None], Any],
    arguments: dict[str, Any],
    *,
    max_attempts: int = 1,
    idempotency_key: str | None = None,
    retryable_exceptions: tuple[type[Exception], ...] = (TimeoutError, ConnectionError),
    result_validator: Callable[[Any], bool] | None = None,
) -> dict[str, Any]:
    """Execute a tool with bounded retries and explicit deduplication protection.

    Retrying more than once requires an idempotency key. The caller must ensure
    that the downstream tool/provider actually enforces that key; merely
    supplying a string does not make an operation idempotent. The same key is
    passed unchanged to every attempt. Invalid outputs are not retried.
    """
    if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1:
        raise ValueError("max_attempts must be a positive integer")
    if max_attempts > 1 and (not isinstance(idempotency_key, str) or not idempotency_key.strip()):
        raise ValueError("Retries require a non-empty idempotency_key")
    if not isinstance(arguments, dict):
        raise TypeError("arguments must be a dictionary")
    if not isinstance(retryable_exceptions, tuple) or not retryable_exceptions:
        raise TypeError("retryable_exceptions must be a non-empty tuple")
    if any(
        not isinstance(exception, type) or not issubclass(exception, Exception)
        for exception in retryable_exceptions
    ):
        raise TypeError("retryable_exceptions must contain Exception classes")

    started = time.perf_counter()
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = tool_fn(dict(arguments), idempotency_key)
            if result_validator is not None and not result_validator(result):
                raise ToolOutputValidationError("Tool result did not satisfy the output contract")
            return {
                "success": True,
                "result": result,
                "attempts": attempt,
                "recovered": attempt > 1,
                "error_type": None,
                "latency_ms": round((time.perf_counter() - started) * 1000, 3),
                "idempotency_key_used": idempotency_key is not None,
            }
        except ToolOutputValidationError:
            raise
        except retryable_exceptions as exc:
            last_error = exc
            if attempt == max_attempts:
                break
        except Exception as exc:  # noqa: BLE001
            return {
                "success": False,
                "result": None,
                "attempts": attempt,
                "recovered": False,
                "error_type": type(exc).__name__,
                "latency_ms": round((time.perf_counter() - started) * 1000, 3),
                "idempotency_key_used": idempotency_key is not None,
            }

    return {
        "success": False,
        "result": None,
        "attempts": max_attempts,
        "recovered": False,
        "error_type": type(last_error).__name__ if last_error else "UnknownError",
        "latency_ms": round((time.perf_counter() - started) * 1000, 3),
        "idempotency_key_used": idempotency_key is not None,
    }

