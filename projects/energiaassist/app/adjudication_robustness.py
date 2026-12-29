"""Cluster-aware bootstrap diagnostics for two-reviewer claim adjudication.

Claims, not individual annotations, are the resampling units. When categories
are supplied, resampling is stratified by category to preserve observed group
sizes. Intervals quantify benchmark sampling uncertainty only.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Any

from projects.energiaassist.app.claim_adjudication import _LABELS


def _agreement(labels_a: list[str], labels_b: list[str]) -> tuple[float | None, float | None]:
    n = len(labels_a)
    if n == 0:
        return None, None
    observed = sum(a == b for a, b in zip(labels_a, labels_b, strict=True)) / n
    counts_a, counts_b = Counter(labels_a), Counter(labels_b)
    expected = sum(counts_a[label] * counts_b[label] for label in _LABELS) / (n * n)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return observed, kappa


def _percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def _interval(values: list[float], confidence_level: float) -> dict[str, Any]:
    if not values:
        return {"lower": None, "upper": None, "valid_resamples": 0}
    alpha = (1 - confidence_level) / 2
    return {
        "lower": _percentile(values, alpha),
        "upper": _percentile(values, 1 - alpha),
        "valid_resamples": len(values),
    }


def bootstrap_adjudication_robustness(
    annotations: list[dict[str, Any]],
    *,
    reviewer_a: str,
    reviewer_b: str,
    n_resamples: int = 2000,
    confidence_level: float = 0.95,
    seed: int = 2026,
) -> dict[str, Any]:
    """Estimate percentile intervals by resampling paired claims within groups.

    Optional `category` values must agree between reviewers for a claim.
    Missing categories are assigned to `unspecified`. Kappa replicates with
    expected agreement equal to one are undefined and excluded from its
    interval; their count is reported rather than coerced to a numeric value.
    """
    if not isinstance(annotations, list):
        raise TypeError("annotations must be a list")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int) or n_resamples < 100:
        raise ValueError("n_resamples must be an integer >= 100")
    if not isinstance(confidence_level, (int, float)) or isinstance(confidence_level, bool) or not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between 0 and 1")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if not reviewer_a or not reviewer_b or reviewer_a == reviewer_b:
        raise ValueError("Two distinct non-empty reviewer IDs are required")

    paired: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, str]] = set()
    for item in annotations:
        if not isinstance(item, dict):
            raise TypeError("Each annotation must be a dictionary")
        claim_id, reviewer_id, label = item.get("claim_id"), item.get("reviewer_id"), item.get("label")
        if reviewer_id not in (reviewer_a, reviewer_b):
            continue
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id must be a non-empty string")
        if label not in _LABELS:
            raise ValueError(f"label must be one of {_LABELS}")
        key = (claim_id, reviewer_id)
        if key in seen:
            raise ValueError(f"Duplicate annotation for {reviewer_id}/{claim_id}")
        seen.add(key)
        category = item.get("category", "unspecified")
        if not isinstance(category, str) or not category.strip():
            raise ValueError("category must be a non-empty string when supplied")
        row = paired.setdefault(claim_id, {"labels": {}, "categories": set()})
        row["labels"][reviewer_id] = label
        row["categories"].add(category)

    complete = []
    unmatched = []
    for claim_id, row in paired.items():
        labels = row["labels"]
        if reviewer_a not in labels or reviewer_b not in labels:
            unmatched.append(claim_id)
            continue
        if len(row["categories"]) != 1:
            raise ValueError(f"Reviewers supplied conflicting categories for {claim_id}")
        complete.append({
            "claim_id": claim_id,
            "a": labels[reviewer_a],
            "b": labels[reviewer_b],
            "category": next(iter(row["categories"])),
        })
    if not complete:
        raise ValueError("At least one claim reviewed by both reviewers is required")

    groups: dict[str, list[dict[str, Any]]] = {}
    for row in complete:
        groups.setdefault(row["category"], []).append(row)
    observed_values: list[float] = []
    kappa_values: list[float] = []
    undefined_kappa = 0
    rng = random.Random(seed)
    group_names = sorted(groups)

    for _ in range(n_resamples):
        sample = []
        for group in group_names:
            members = groups[group]
            sample.extend(rng.choice(members) for _ in range(len(members)))
        observed, kappa = _agreement([x["a"] for x in sample], [x["b"] for x in sample])
        if observed is not None:
            observed_values.append(observed)
        if kappa is None:
            undefined_kappa += 1
        else:
            kappa_values.append(kappa)

    point_observed, point_kappa = _agreement(
        [x["a"] for x in complete], [x["b"] for x in complete]
    )
    return {
        "reviewer_pair": [reviewer_a, reviewer_b],
        "paired_claim_count": len(complete),
        "unmatched_claim_ids": sorted(unmatched),
        "category_counts": {name: len(groups[name]) for name in group_names},
        "n_resamples": n_resamples,
        "confidence_level": confidence_level,
        "seed": seed,
        "observed_agreement": {
            "estimate": point_observed,
            "percentile_interval": _interval(observed_values, confidence_level),
        },
        "cohen_kappa": {
            "estimate": point_kappa,
            "percentile_interval": _interval(kappa_values, confidence_level),
            "undefined_resamples": undefined_kappa,
        },
        "interpretation": (
            "Intervals describe sampling uncertainty under a stratified paired-claim "
            "bootstrap of this benchmark. They do not quantify reviewer drift, "
            "semantic truth, document dependence beyond the supplied categories, "
            "or production generalizability. Kappa can be prevalence-sensitive."
        ),
    }
