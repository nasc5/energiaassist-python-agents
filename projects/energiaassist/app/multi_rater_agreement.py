"""Multi-rater agreement for nominal claim-adjudication labels.

Fleiss' kappa is reported only for a balanced design with the same number
of ratings per unit. Krippendorff's alpha (nominal) supports missing ratings.
Neither statistic establishes semantic truth or legal validity.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Any


def _validated_units(
    annotations: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, str]], list[str], dict[str, int]]:
    if not isinstance(annotations, list):
        raise TypeError("annotations must be a list")
    units: dict[str, dict[str, str]] = {}
    labels: set[str] = set()
    reviewers: set[str] = set()
    categories: dict[str, str] = {}
    for item in annotations:
        if not isinstance(item, dict):
            raise TypeError("Each annotation must be a dictionary")
        unit_id, reviewer_id, label = (
            item.get("unit_id"), item.get("reviewer_id"), item.get("label")
        )
        if not isinstance(unit_id, str) or not unit_id.strip():
            raise ValueError("unit_id must be a non-empty string")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip():
            raise ValueError("reviewer_id must be a non-empty string")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("label must be a non-empty string")
        category = item.get("category", "unspecified")
        if not isinstance(category, str) or not category.strip():
            raise ValueError("category must be a non-empty string")
        if unit_id in categories and categories[unit_id] != category:
            raise ValueError(f"Conflicting categories for unit {unit_id}")
        categories[unit_id] = category
        unit = units.setdefault(unit_id, {})
        if reviewer_id in unit:
            raise ValueError(f"Duplicate annotation for {unit_id}/{reviewer_id}")
        unit[reviewer_id] = label
        reviewers.add(reviewer_id)
        labels.add(label)
    return units, sorted(labels), {reviewer: 1 for reviewer in reviewers}, categories


def _fleiss(units: dict[str, dict[str, str]], labels: list[str]) -> dict[str, Any]:
    counts_per_unit = {len(ratings) for ratings in units.values()}
    if len(counts_per_unit) != 1 or not counts_per_unit or next(iter(counts_per_unit)) < 2:
        return {
            "estimate": None,
            "eligible": False,
            "reason": "Fleiss kappa requires the same number (at least two) of ratings for every unit.",
            "raters_per_unit": sorted(counts_per_unit),
        }
    m = next(iter(counts_per_unit))
    n_units = len(units)
    proportions = {
        label: sum(rating == label for ratings in units.values() for rating in ratings.values())
        / (n_units * m)
        for label in labels
    }
    unit_agreements = []
    for ratings in units.values():
        counts = Counter(ratings.values())
        unit_agreements.append(
            sum(counts[label] * (counts[label] - 1) for label in labels)
            / (m * (m - 1))
        )
    observed = sum(unit_agreements) / n_units
    expected = sum(value * value for value in proportions.values())
    estimate = (observed - expected) / (1 - expected) if expected < 1 else None
    return {
        "estimate": estimate,
        "eligible": True,
        "raters_per_unit": m,
        "observed_agreement": observed,
        "chance_expected_agreement": expected,
        "unit_agreements": unit_agreements,
    }


def _krippendorff_alpha(units: dict[str, dict[str, str]], labels: list[str]) -> dict[str, Any]:
    usable = {unit: ratings for unit, ratings in units.items() if len(ratings) >= 2}
    total = sum(len(ratings) for ratings in usable.values())
    if total < 2:
        return {
            "estimate": None,
            "observed_disagreement": None,
            "expected_disagreement": None,
            "usable_units": len(usable),
            "excluded_single_rating_units": len(units) - len(usable),
        }
    observed_numerator = 0
    observed_denominator = 0
    marginal = Counter()
    for ratings in usable.values():
        counts = Counter(ratings.values())
        n = len(ratings)
        observed_numerator += sum(
            counts[label] * (n - counts[label]) for label in labels
        )
        observed_denominator += n * (n - 1)
        marginal.update(ratings.values())
    observed = observed_numerator / observed_denominator if observed_denominator else None
    expected = (
        sum(marginal[label] * (total - marginal[label]) for label in labels)
        / (total * (total - 1))
        if total > 1 else None
    )
    estimate = (
        1 - observed / expected
        if observed is not None and expected is not None and expected > 0
        else None
    )
    return {
        "estimate": estimate,
        "observed_disagreement": observed,
        "expected_disagreement": expected,
        "usable_units": len(usable),
        "excluded_single_rating_units": len(units) - len(usable),
        "rating_count": total,
    }


def evaluate_multi_rater_agreement(
    annotations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate nominal agreement across three or more reviewers.

    Each row has unit_id, reviewer_id and label. Missing reviewer-unit pairs
    are allowed for alpha, but prevent Fleiss' kappa unless every unit remains
    equally rated. Labels are nominal and discovered from the supplied data.
    """
    units, labels, reviewer_count, categories = _validated_units(annotations)
    if len(reviewer_count) < 3:
        raise ValueError("At least three distinct reviewers are required")
    distribution = Counter(
        label for ratings in units.values() for label in ratings.values()
    )
    reviewer_prevalence = {}
    total_ratings = sum(distribution.values())
    pooled_prevalence = {
        label: distribution[label] / total_ratings if total_ratings else None
        for label in labels
    }
    for reviewer in sorted(reviewer_count):
        reviewer_labels = [
            rating
            for ratings in units.values()
            for current_reviewer, rating in ratings.items()
            if current_reviewer == reviewer
        ]
        reviewer_counts = Counter(reviewer_labels)
        reviewer_total = len(reviewer_labels)
        reviewer_prevalence[reviewer] = {
            "rating_count": reviewer_total,
            "label_counts": {
                label: reviewer_counts[label] for label in labels
            },
            "label_proportions": {
                label: reviewer_counts[label] / reviewer_total
                for label in labels
            } if reviewer_total else {},
            "difference_from_pooled_percentage_points": {
                label: 100 * (
                    reviewer_counts[label] / reviewer_total - pooled_prevalence[label]
                )
                for label in labels
            } if reviewer_total else {},
        }
    by_category = {}
    for category in sorted(set(categories.values())):
        category_units = {
            unit: ratings for unit, ratings in units.items()
            if categories[unit] == category
        }
        category_labels = sorted({
            label for ratings in category_units.values() for label in ratings.values()
        })
        category_distribution = Counter(
            label for ratings in category_units.values() for label in ratings.values()
        )
        by_category[category] = {
            "unit_count": len(category_units),
            "label_counts": {
                label: category_distribution[label] for label in category_labels
            },
            "fleiss_kappa": _fleiss(category_units, category_labels),
            "krippendorff_alpha_nominal": _krippendorff_alpha(
                category_units, category_labels
            ),
        }
    leave_one_reviewer_out = {}
    for excluded in sorted(reviewer_count):
        reduced = {
            unit: {
                reviewer: label for reviewer, label in ratings.items()
                if reviewer != excluded
            }
            for unit, ratings in units.items()
        }
        reduced = {unit: ratings for unit, ratings in reduced.items() if ratings}
        reduced_labels = sorted({
            label for ratings in reduced.values() for label in ratings.values()
        })
        leave_one_reviewer_out[excluded] = {
            "remaining_reviewer_count": len(reviewer_count) - 1,
            "fleiss_kappa": _fleiss(reduced, reduced_labels),
            "krippendorff_alpha_nominal": _krippendorff_alpha(
                reduced, reduced_labels
            ),
        }
    return {
        "unit_count": len(units),
        "reviewer_count": len(reviewer_count),
        "reviewer_ids": sorted(reviewer_count),
        "labels": labels,
        "label_counts": {label: distribution[label] for label in labels},
        "ratings_per_unit": {
            unit: len(ratings) for unit, ratings in sorted(units.items())
        },
        "fleiss_kappa": _fleiss(units, labels),
        "krippendorff_alpha_nominal": _krippendorff_alpha(units, labels),
        "by_category": by_category,
        "reviewer_prevalence": reviewer_prevalence,
        "leave_one_reviewer_out": leave_one_reviewer_out,
        "interpretation": (
            "Agreement quantifies consistency among the sampled reviewers. "
            "It does not establish factual truth, semantic entailment, evidence "
            "authority, document authenticity or legal validity. Report class "
            "prevalence and missingness alongside coefficients."
        ),
    }


def bootstrap_multi_rater_document_clusters(
    annotations: list[dict[str, Any]],
    *,
    n_resamples: int = 2000,
    confidence_level: float = 0.95,
    seed: int = 2026,
) -> dict[str, Any]:
    """Percentile bootstrap by whole document for nominal Krippendorff alpha.

    Rows additionally require document_id. Documents, not individual claims,
    are sampled with replacement. Each sampled document retains all its units.
    """
    if not isinstance(annotations, list):
        raise TypeError("annotations must be a list")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int) or n_resamples < 100:
        raise ValueError("n_resamples must be an integer >= 100")
    if isinstance(confidence_level, bool) or not isinstance(confidence_level, (int, float)) or not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between 0 and 1")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    copied = []
    document_units: dict[str, set[str]] = {}
    for row in annotations:
        if not isinstance(row, dict):
            raise TypeError("Each annotation must be a dictionary")
        document_id = row.get("document_id")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string")
        copied.append(row)
        document_units.setdefault(document_id, set()).add(row.get("unit_id"))
    base = evaluate_multi_rater_agreement(copied)
    documents = sorted(document_units)
    grouped = {
        doc: [row for row in copied if row["document_id"] == doc]
        for doc in documents
    }
    rng = random.Random(seed)
    estimates = []
    undefined = 0
    for _ in range(n_resamples):
        renamed = []
        for draw in range(len(documents)):
            selected_document = rng.choice(documents)
            for row in grouped[selected_document]:
                renamed.append({
                    **row,
                    "document_id": f"{selected_document}::draw-{draw}",
                    "unit_id": f"{selected_document}::draw-{draw}::{row['unit_id']}",
                })
        sampled_units, sampled_labels, _, _ = _validated_units(renamed)
        alpha = _krippendorff_alpha(sampled_units, sampled_labels)["estimate"]
        if alpha is None:
            undefined += 1
        else:
            estimates.append(alpha)
    ordered = sorted(estimates)
    if ordered:
        alpha_tail = (1 - confidence_level) / 2
        def quantile(p: float) -> float:
            position = (len(ordered) - 1) * p
            low = int(position)
            high = min(low + 1, len(ordered) - 1)
            weight = position - low
            return ordered[low] * (1 - weight) + ordered[high] * weight
        interval = {"lower": quantile(alpha_tail), "upper": quantile(1 - alpha_tail)}
    else:
        interval = {"lower": None, "upper": None}
    return {
        "document_count": len(documents),
        "unit_count": base["unit_count"],
        "n_resamples": n_resamples,
        "confidence_level": confidence_level,
        "seed": seed,
        "krippendorff_alpha_nominal": {
            "estimate": base["krippendorff_alpha_nominal"]["estimate"],
            "percentile_interval": interval,
            "valid_resamples": len(estimates),
            "undefined_resamples": undefined,
        },
        "interpretation": (
            "Documents are resampled as clusters. The interval reflects only "
            "sampling uncertainty under this cluster bootstrap; few documents "
            "or strong between-document dependence can make it unstable."
        ),
    }


def bootstrap_multi_rater_alpha_by_category(
    annotations: list[dict[str, Any]],
    *,
    n_resamples: int = 2000,
    confidence_level: float = 0.95,
    seed: int = 2026,
) -> dict[str, Any]:
    """Estimate category-specific nominal alpha intervals by document bootstrap.

    Documents are sampled within each category. All units and reviewer labels
    from a sampled document remain together. Categories with fewer than two
    documents or undefined alpha return an explicit undefined interval.
    """
    if not isinstance(annotations, list):
        raise TypeError("annotations must be a list")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int) or n_resamples < 100:
        raise ValueError("n_resamples must be an integer >= 100")
    if isinstance(confidence_level, bool) or not isinstance(confidence_level, (int, float)) or not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between 0 and 1")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    units, labels, _, categories = _validated_units(annotations)
    del units, labels
    document_categories: dict[str, str] = {}
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in annotations:
        document_id = row.get("document_id")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string")
        unit_id = row.get("unit_id")
        category = row.get("category", "unspecified")
        if unit_id not in categories:
            raise ValueError("Unknown unit category")
        if document_id in document_categories and document_categories[document_id] != category:
            raise ValueError("A document cannot belong to multiple categories")
        document_categories[document_id] = category
        grouped.setdefault(document_id, []).append(row)
    rng = random.Random(seed)
    reports = {}
    for category in sorted(set(document_categories.values())):
        documents = sorted(
            doc for doc, doc_category in document_categories.items()
            if doc_category == category
        )
        category_rows = [
            row for doc in documents for row in grouped[doc]
        ]
        category_units, category_labels, _, _ = _validated_units(category_rows)
        point = _krippendorff_alpha(category_units, category_labels)["estimate"]
        estimates = []
        undefined = 0
        if len(documents) >= 2:
            for _ in range(n_resamples):
                sampled = []
                for draw in range(len(documents)):
                    selected = rng.choice(documents)
                    for row in grouped[selected]:
                        sampled.append({
                            **row,
                            "document_id": f"{selected}::draw-{draw}",
                            "unit_id": f"{selected}::draw-{draw}::{row['unit_id']}",
                        })
                sampled_units, sampled_labels, _, _ = _validated_units(sampled)
                value = _krippendorff_alpha(sampled_units, sampled_labels)["estimate"]
                if value is None:
                    undefined += 1
                else:
                    estimates.append(value)
        else:
            undefined = n_resamples
        ordered = sorted(estimates)
        if ordered:
            tail = (1 - confidence_level) / 2
            def quantile(probability: float, values: list[float] = ordered) -> float:
                position = (len(values) - 1) * probability
                lower = int(position)
                upper = min(lower + 1, len(values) - 1)
                fraction = position - lower
                return values[lower] * (1 - fraction) + values[upper] * fraction
            interval = {"lower": quantile(tail), "upper": quantile(1 - tail)}
        else:
            interval = {"lower": None, "upper": None}
        reports[category] = {
            "document_count": len(documents),
            "unit_count": len(category_units),
            "estimate": point,
            "percentile_interval": interval,
            "valid_resamples": len(estimates),
            "undefined_resamples": undefined,
        }
    return {
        "n_resamples": n_resamples,
        "confidence_level": confidence_level,
        "seed": seed,
        "by_category": reports,
        "interpretation": (
            "Each category is bootstrapped independently by whole documents. "
            "Intervals are unstable with few independent documents and do not "
            "correct selection bias or dependence between documents."
        ),
    }
