"""Document-cluster bootstrap intervals for agent confidence calibration."""
from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Any

from projects.energiaassist.app.confidence_calibration import (
    confidence_calibration_report,
)


def _percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def cluster_bootstrap_calibration_report(
    cases: list[dict[str, Any]],
    *,
    document_key: str = "document_id",
    confidence_key: str = "confidence",
    success_key: str = "success",
    n_bins: int = 10,
    n_resamples: int = 1000,
    confidence_level: float = 0.95,
    seed: int = 42,
) -> dict[str, Any]:
    """Estimate calibration uncertainty by resampling whole documents.

    All cases from a sampled document travel together, preserving within-
    document dependence. Documents are sampled with replacement and the
    original number of documents is retained in each bootstrap replicate.
    """
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases must be a non-empty list")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int):
        raise TypeError("n_resamples must be an integer")
    if n_resamples < 500:
        raise ValueError("n_resamples must be at least 500")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if (
        isinstance(confidence_level, bool)
        or not isinstance(confidence_level, (int, float))
    ):
        raise TypeError("confidence_level must be numeric")
    if not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between zero and one")

    documents: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise TypeError("Each case must be a dictionary")
        document_id = case.get(document_key)
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError(f"{document_key} must be a non-empty string")
        documents[document_id].append({
            "confidence": case.get(confidence_key),
            "success": case.get(success_key),
        })
    if len(documents) < 2:
        raise ValueError("At least two independent documents are required")

    normalized_cases = [
        {"confidence": case["confidence"], "success": case["success"]}
        for case in cases
    ]
    point = confidence_calibration_report(
        normalized_cases,
        confidence_key="confidence",
        success_key="success",
        n_bins=n_bins,
    )
    document_ids = sorted(documents)
    rng = random.Random(seed)
    metric_samples: dict[str, list[float]] = {
        "brier_score": [],
        "log_loss": [],
        "expected_calibration_error": [],
        "maximum_calibration_error": [],
    }
    for _ in range(n_resamples):
        sampled_cases = []
        for _ in document_ids:
            selected = rng.choice(document_ids)
            sampled_cases.extend(documents[selected])
        report = confidence_calibration_report(
            sampled_cases,
            confidence_key="confidence",
            success_key="success",
            n_bins=n_bins,
        )
        for metric, samples in metric_samples.items():
            samples.append(float(report[metric]))

    alpha = (1.0 - confidence_level) / 2.0
    intervals = {
        metric: {
            "lower": _percentile(values, alpha),
            "upper": _percentile(values, 1.0 - alpha),
            "valid_resamples": len(values),
        }
        for metric, values in metric_samples.items()
    }
    return {
        "document_count": len(documents),
        "case_count": len(cases),
        "cases_per_document": {
            document_id: len(rows) for document_id, rows in sorted(documents.items())
        },
        "n_resamples": n_resamples,
        "confidence_level": float(confidence_level),
        "seed": seed,
        "point_estimates": {
            metric: point[metric] for metric in metric_samples
        },
        "percentile_intervals": intervals,
        "method": "document_cluster_percentile_bootstrap",
        "warning": (
            "Intervals assume documents are the independent sampling clusters. "
            "They can be unstable with few documents and do not correct selection "
            "bias, distribution shift or repeated-document leakage across train "
            "and evaluation sets."
        ),
    }
