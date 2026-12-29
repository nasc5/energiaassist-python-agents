"""Calibration diagnostics for agent-reported confidence scores."""
from __future__ import annotations

import math


def confidence_calibration_report(
    cases,
    *,
    confidence_key: str = "confidence",
    success_key: str = "success",
    n_bins: int = 10,
) -> dict[str, object]:
    """Compute Brier score, log loss, ECE and maximum calibration error.

    Confidence is interpreted as the agent's probability that the case is
    successful. Bins are fixed-width on [0, 1], with 1 included in the last
    bin. Calibration is descriptive and does not establish correctness.
    """
    if isinstance(n_bins, bool) or not isinstance(n_bins, int) or n_bins < 2:
        raise ValueError("n_bins must be an integer >= 2")
    rows = list(cases)
    if not rows:
        raise ValueError("At least one case is required")
    probabilities = []
    outcomes = []
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("Each case must be a dictionary")
        probability = row.get(confidence_key)
        outcome = row.get(success_key)
        if isinstance(probability, bool) or not isinstance(probability, (int, float)):
            raise TypeError("confidence must be numeric")
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("confidence must be finite and between 0 and 1")
        if not isinstance(outcome, bool):
            raise TypeError("success must be boolean")
        probabilities.append(float(probability))
        outcomes.append(1.0 if outcome else 0.0)

    count = len(rows)
    brier = sum((p - y) ** 2 for p, y in zip(probabilities, outcomes)) / count
    epsilon = 1e-15
    log_loss = -sum(
        y * math.log(min(1 - epsilon, max(epsilon, p)))
        + (1 - y) * math.log(min(1 - epsilon, max(epsilon, 1 - p)))
        for p, y in zip(probabilities, outcomes)
    ) / count
    bins = []
    ece = 0.0
    maximum_error = 0.0
    for index in range(n_bins):
        lower = index / n_bins
        upper = (index + 1) / n_bins
        selected = [
            (p, y) for p, y in zip(probabilities, outcomes)
            if lower <= p < upper or (index == n_bins - 1 and p == 1.0)
        ]
        if not selected:
            bins.append({
                "lower": lower, "upper": upper, "count": 0,
                "mean_confidence": None, "observed_success_rate": None,
                "absolute_gap": None,
            })
            continue
        mean_confidence = sum(p for p, _ in selected) / len(selected)
        observed_rate = sum(y for _, y in selected) / len(selected)
        gap = abs(mean_confidence - observed_rate)
        ece += len(selected) / count * gap
        maximum_error = max(maximum_error, gap)
        bins.append({
            "lower": lower, "upper": upper, "count": len(selected),
            "mean_confidence": mean_confidence,
            "observed_success_rate": observed_rate,
            "absolute_gap": gap,
        })
    return {
        "n_cases": count,
        "brier_score": brier,
        "log_loss": log_loss,
        "expected_calibration_error": ece,
        "maximum_calibration_error": maximum_error,
        "bins": bins,
        "warning": "ECE and bin-level gaps depend on binning and sample composition. Report sample size and assess calibration on an untouched, representative evaluation set.",
    }
