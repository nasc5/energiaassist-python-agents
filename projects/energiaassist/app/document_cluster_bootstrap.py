"""Document-cluster bootstrap for reviewer agreement.

All paired claims from a sampled document travel together. Documents, rather
than claims or individual annotations, are the resampling units.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Any

from projects.energiaassist.app.claim_adjudication import _LABELS


def _metrics(rows: list[dict[str, str]]) -> tuple[float | None, float | None]:
    if not rows:
        return None, None
    left = [row["a"] for row in rows]
    right = [row["b"] for row in rows]
    n = len(rows)
    observed = sum(a == b for a, b in zip(left, right, strict=True)) / n
    left_counts, right_counts = Counter(left), Counter(right)
    expected = sum(left_counts[label] * right_counts[label] for label in _LABELS) / n**2
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return observed, kappa


def _quantile_interval(values: list[float], confidence_level: float) -> dict[str, Any]:
    if not values:
        return {"lower": None, "upper": None, "valid_resamples": 0}
    ordered = sorted(values)
    alpha = (1 - confidence_level) / 2

    def quantile(p: float) -> float:
        position = (len(ordered) - 1) * p
        low = int(position)
        high = min(low + 1, len(ordered) - 1)
        weight = position - low
        return ordered[low] * (1 - weight) + ordered[high] * weight

    return {
        "lower": quantile(alpha),
        "upper": quantile(1 - alpha),
        "valid_resamples": len(values),
    }


def bootstrap_document_cluster_agreement(
    annotations: list[dict[str, Any]],
    *,
    reviewer_a: str,
    reviewer_b: str,
    n_resamples: int = 2000,
    confidence_level: float = 0.95,
    seed: int = 2026,
) -> dict[str, Any]:
    """Bootstrap whole documents, preserving within-document claim dependence.

    Each annotation must include document_id, claim_id, reviewer_id and label.
    Optional category is a document-level stratum and must be consistent across
    all annotations for a document. All claims from a sampled document are
    retained together, including their two reviewer labels.
    """
    if not isinstance(annotations, list):
        raise TypeError("annotations must be a list")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int) or n_resamples < 100:
        raise ValueError("n_resamples must be an integer >= 100")
    if isinstance(confidence_level, bool) or not isinstance(confidence_level, (int, float)) or not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between 0 and 1")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if not reviewer_a or not reviewer_b or reviewer_a == reviewer_b:
        raise ValueError("Two distinct non-empty reviewer IDs are required")

    documents: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, str, str]] = set()
    for item in annotations:
        if not isinstance(item, dict):
            raise TypeError("Each annotation must be a dictionary")
        document_id, claim_id = item.get("document_id"), item.get("claim_id")
        reviewer_id, label = item.get("reviewer_id"), item.get("label")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string")
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id must be a non-empty string")
        if reviewer_id not in (reviewer_a, reviewer_b):
            continue
        if label not in _LABELS:
            raise ValueError(f"label must be one of {_LABELS}")
        key = (document_id, claim_id, reviewer_id)
        if key in seen:
            raise ValueError(f"Duplicate annotation for {document_id}/{claim_id}/{reviewer_id}")
        seen.add(key)
        category = item.get("category", "unspecified")
        if not isinstance(category, str) or not category.strip():
            raise ValueError("category must be a non-empty string")
        doc = documents.setdefault(document_id, {"claims": {}, "categories": set()})
        doc["categories"].add(category)
        claim = doc["claims"].setdefault(claim_id, {})
        claim[reviewer_id] = label

    complete_docs: dict[str, dict[str, Any]] = {}
    unmatched_claims = []
    for document_id, doc in documents.items():
        if len(doc["categories"]) != 1:
            raise ValueError(f"Conflicting categories within document {document_id}")
        rows = []
        for claim_id, labels in doc["claims"].items():
            if reviewer_a in labels and reviewer_b in labels:
                rows.append({"claim_id": claim_id, "a": labels[reviewer_a], "b": labels[reviewer_b]})
            else:
                unmatched_claims.append(f"{document_id}/{claim_id}")
        if rows:
            complete_docs[document_id] = {
                "category": next(iter(doc["categories"])),
                "claims": rows,
            }
    if not complete_docs:
        raise ValueError("At least one document with paired claims is required")

    strata: dict[str, list[str]] = {}
    for document_id, doc in complete_docs.items():
        strata.setdefault(doc["category"], []).append(document_id)
    point_rows = [claim for doc in complete_docs.values() for claim in doc["claims"]]
    point_observed, point_kappa = _metrics(point_rows)
    rng = random.Random(seed)
    observed_values: list[float] = []
    kappa_values: list[float] = []
    undefined_kappa = 0

    for _ in range(n_resamples):
        sampled_rows = []
        for category in sorted(strata):
            members = strata[category]
            for _ in members:
                chosen = rng.choice(members)
                sampled_rows.extend(complete_docs[chosen]["claims"])
        observed, kappa = _metrics(sampled_rows)
        if observed is not None:
            observed_values.append(observed)
        if kappa is None:
            undefined_kappa += 1
        else:
            kappa_values.append(kappa)

    return {
        "reviewer_pair": [reviewer_a, reviewer_b],
        "document_count": len(complete_docs),
        "paired_claim_count": len(point_rows),
        "documents_by_category": {category: len(ids) for category, ids in sorted(strata.items())},
        "claims_per_document": {
            document_id: len(doc["claims"]) for document_id, doc in sorted(complete_docs.items())
        },
        "unmatched_claims": sorted(unmatched_claims),
        "n_resamples": n_resamples,
        "confidence_level": confidence_level,
        "seed": seed,
        "observed_agreement": {
            "estimate": point_observed,
            "percentile_interval": _quantile_interval(observed_values, confidence_level),
        },
        "cohen_kappa": {
            "estimate": point_kappa,
            "percentile_interval": _quantile_interval(kappa_values, confidence_level),
            "undefined_resamples": undefined_kappa,
        },
        "interpretation": (
            "Documents are resampled as clusters, retaining all paired claims within "
            "each selected document. Intervals quantify sampling uncertainty under "
            "this document-cluster bootstrap only; they do not establish semantic "
            "truth, reviewer reliability beyond this sampling frame, or legal validity. "
            "With few independent documents, intervals can be unstable."
        ),
    }
