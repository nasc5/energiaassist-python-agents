"""Human-adjudication metrics for claim-to-evidence review.

This module measures reviewer agreement; it does not infer semantic support.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

_LABELS = ("supported", "contradicted", "insufficient_evidence")


def evaluate_claim_adjudications(
    annotations: list[dict[str, Any]],
    *,
    reviewer_a: str,
    reviewer_b: str,
) -> dict[str, Any]:
    """Compare two independent reviewers on overlapping claim identifiers.

    Each annotation contains claim_id, reviewer_id, label, and evidence_ids.
    Labels must follow the declared three-class rubric. Evidence IDs and
    optional rationale are retained for audit but are not semantically judged.
    """
    if not isinstance(annotations, list):
        raise TypeError("annotations must be a list")
    if not reviewer_a or not reviewer_b or reviewer_a == reviewer_b:
        raise ValueError("Two distinct non-empty reviewer IDs are required")
    by_reviewer: dict[str, dict[str, dict[str, Any]]] = {
        reviewer_a: {}, reviewer_b: {}
    }
    for item in annotations:
        if not isinstance(item, dict):
            raise TypeError("Each annotation must be a dictionary")
        claim_id, reviewer_id, label = (
            item.get("claim_id"), item.get("reviewer_id"), item.get("label")
        )
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id must be a non-empty string")
        if reviewer_id not in by_reviewer:
            continue
        if label not in _LABELS:
            raise ValueError(f"label must be one of {_LABELS}")
        evidence_ids = item.get("evidence_ids", [])
        if not isinstance(evidence_ids, list) or any(
            not isinstance(value, str) or not value.strip()
            for value in evidence_ids
        ):
            raise TypeError("evidence_ids must be a list of non-empty strings")
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("evidence_ids must not contain duplicates")
        if claim_id in by_reviewer[reviewer_id]:
            raise ValueError(f"Duplicate annotation for {reviewer_id}/{claim_id}")
        by_reviewer[reviewer_id][claim_id] = {
            "label": label,
            "evidence_ids": sorted(evidence_ids),
            "rationale": item.get("rationale"),
        }

    common = sorted(set(by_reviewer[reviewer_a]) & set(by_reviewer[reviewer_b]))
    confusion = {expected: {observed: 0 for observed in _LABELS} for expected in _LABELS}
    disagreements = []
    for claim_id in common:
        left, right = by_reviewer[reviewer_a][claim_id], by_reviewer[reviewer_b][claim_id]
        confusion[left["label"]][right["label"]] += 1
        if left["label"] != right["label"]:
            disagreements.append({
                "claim_id": claim_id,
                reviewer_a: left["label"],
                reviewer_b: right["label"],
            })

    n = len(common)
    observed_agreement = (
        sum(confusion[label][label] for label in _LABELS) / n if n else None
    )
    if n:
        left_counts = Counter(by_reviewer[reviewer_a][key]["label"] for key in common)
        right_counts = Counter(by_reviewer[reviewer_b][key]["label"] for key in common)
        expected_agreement = sum(
            left_counts[label] * right_counts[label] for label in _LABELS
        ) / (n * n)
        kappa = (
            (observed_agreement - expected_agreement) / (1 - expected_agreement)
            if expected_agreement < 1 else None
        )
    else:
        expected_agreement, kappa = None, None

    return {
        "reviewers": [reviewer_a, reviewer_b],
        "common_claim_count": n,
        "unmatched_claim_ids": {
            reviewer_a: sorted(set(by_reviewer[reviewer_a]) - set(common)),
            reviewer_b: sorted(set(by_reviewer[reviewer_b]) - set(common)),
        },
        "labels": list(_LABELS),
        "confusion_matrix": confusion,
        "observed_agreement": observed_agreement,
        "chance_expected_agreement": expected_agreement,
        "cohen_kappa": kappa,
        "disagreements": disagreements,
        "interpretation": (
            "Agreement measures consistency between reviewers, not truth or "
            "semantic entailment. Resolve disagreements through documented "
            "adjudication and preserve the original independent labels."
        ),
    }
