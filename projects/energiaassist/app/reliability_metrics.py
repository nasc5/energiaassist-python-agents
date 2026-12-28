"""Reliability summaries with Wilson intervals for binary agent outcomes."""
from __future__ import annotations

import math


def _wilson(successes: int, total: int, z: float) -> tuple[float, float]:
    if total == 0:
        return (0.0, 1.0)
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    radius = z * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    ) / denominator
    return max(0.0, center - radius), min(1.0, center + radius)


def reliability_report(
    cases,
    *,
    category_key: str = "category",
    success_key: str = "success",
    confidence_z: float = 1.959963984540054,
    minimum_cases: int = 30,
) -> dict[str, object]:
    """Summarize binary success by category with Wilson confidence intervals.

    Each case must contain a non-empty category and a boolean success flag.
    Small groups are marked insufficient; the interval is still returned to
    make uncertainty visible. These intervals describe benchmark samples and
    do not guarantee future production reliability.
    """
    if not math.isfinite(confidence_z) or confidence_z <= 0:
        raise ValueError("confidence_z must be finite and positive")
    if isinstance(minimum_cases, bool) or not isinstance(minimum_cases, int) or minimum_cases < 1:
        raise ValueError("minimum_cases must be a positive integer")
    rows = list(cases)
    if not rows:
        raise ValueError("At least one case is required")
    grouped: dict[str, list[bool]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("Each case must be a dictionary")
        category = row.get(category_key)
        success = row.get(success_key)
        if not isinstance(category, str) or not category.strip():
            raise ValueError("Each case requires a non-empty category")
        if not isinstance(success, bool):
            raise TypeError("success must be boolean")
        grouped.setdefault(category, []).append(success)

    output = {}
    for category, outcomes in sorted(grouped.items()):
        total = len(outcomes)
        successes = sum(outcomes)
        lower, upper = _wilson(successes, total, confidence_z)
        output[category] = {
            "cases": total,
            "successes": successes,
            "failures": total - successes,
            "success_rate": successes / total,
            "wilson_interval": {"lower": lower, "upper": upper, "confidence_z": confidence_z},
            "sample_status": "sufficient_for_screening" if total >= minimum_cases else "insufficient_sample",
        }
    return {
        "total_cases": len(rows),
        "overall_success_rate": sum(row[success_key] for row in rows) / len(rows),
        "minimum_cases": minimum_cases,
        "by_category": output,
        "warning": "Wilson intervals quantify binomial sampling uncertainty; they do not establish semantic correctness or guarantee production performance.",
    }
