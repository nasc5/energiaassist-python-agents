import pytest

from projects.energiaassist.app.multi_rater_agreement import (
    bootstrap_multi_rater_document_clusters,
    evaluate_multi_rater_agreement,
)


def _balanced():
    rows = []
    labels = {
        "c1": ("supported", "supported", "supported"),
        "c2": ("contradicted", "contradicted", "supported"),
        "c3": ("insufficient_evidence", "insufficient_evidence", "insufficient_evidence"),
        "c4": ("supported", "contradicted", "supported"),
    }
    for i, (unit, values) in enumerate(labels.items()):
        for reviewer, label in zip(("r1", "r2", "r3"), values, strict=True):
            rows.append({
                "document_id": "doc-a" if i < 2 else "doc-b",
                "unit_id": unit,
                "reviewer_id": reviewer,
                "label": label,
            })
    return rows


def test_balanced_three_reviewer_agreement_reports_both_coefficients():
    report = evaluate_multi_rater_agreement(_balanced())
    assert report["reviewer_count"] == 3
    assert report["fleiss_kappa"]["eligible"] is True
    assert report["fleiss_kappa"]["estimate"] is not None
    assert report["krippendorff_alpha_nominal"]["estimate"] is not None
    assert report["unit_count"] == 4


def test_alpha_accepts_missing_ratings_but_fleiss_declines_unbalanced_design():
    rows = _balanced()
    rows = [row for row in rows if not (row["unit_id"] == "c4" and row["reviewer_id"] == "r3")]
    report = evaluate_multi_rater_agreement(rows)
    assert report["fleiss_kappa"]["estimate"] is None
    assert report["fleiss_kappa"]["eligible"] is False
    assert report["krippendorff_alpha_nominal"]["estimate"] is not None
    assert report["krippendorff_alpha_nominal"]["usable_units"] == 4


def test_single_rating_units_are_excluded_from_alpha():
    rows = _balanced()
    rows = [row for row in rows if row["unit_id"] != "c4" or row["reviewer_id"] == "r1"]
    report = evaluate_multi_rater_agreement(rows)
    assert report["krippendorff_alpha_nominal"]["excluded_single_rating_units"] == 1


def test_all_same_label_has_undefined_alpha_and_fleiss():
    rows = [
        {"unit_id": f"c{i}", "reviewer_id": reviewer, "label": "supported"}
        for i in range(4) for reviewer in ("r1", "r2", "r3")
    ]
    report = evaluate_multi_rater_agreement(rows)
    assert report["fleiss_kappa"]["estimate"] is None
    assert report["krippendorff_alpha_nominal"]["estimate"] is None


def test_invalid_duplicate_and_too_few_reviewers_are_rejected():
    rows = _balanced()
    with pytest.raises(ValueError, match="Duplicate annotation"):
        evaluate_multi_rater_agreement(rows + [rows[0]])
    with pytest.raises(ValueError, match="At least three"):
        evaluate_multi_rater_agreement([row for row in rows if row["reviewer_id"] != "r3"])


def test_document_cluster_bootstrap_is_reproducible():
    first = bootstrap_multi_rater_document_clusters(
        _balanced(), n_resamples=150, seed=17
    )
    second = bootstrap_multi_rater_document_clusters(
        _balanced(), n_resamples=150, seed=17
    )
    assert first == second
    assert first["document_count"] == 2
    assert first["krippendorff_alpha_nominal"]["valid_resamples"] == 150



def test_category_diagnostics_and_leave_one_reviewer_out_are_reported():
    rows = _balanced()
    for row in rows:
        row["category"] = "regulatory" if row["unit_id"] in {"c1", "c2"} else "technical"
    report = evaluate_multi_rater_agreement(rows)
    assert report["by_category"]["regulatory"]["unit_count"] == 2
    assert report["by_category"]["technical"]["unit_count"] == 2
    assert set(report["leave_one_reviewer_out"]) == {"r1", "r2", "r3"}
    assert all(
        item["remaining_reviewer_count"] == 2
        for item in report["leave_one_reviewer_out"].values()
    )


def test_conflicting_categories_for_same_unit_are_rejected():
    rows = _balanced()
    rows[0]["category"] = "regulatory"
    rows[1]["category"] = "technical"
    with pytest.raises(ValueError, match="Conflicting categories"):
        evaluate_multi_rater_agreement(rows)



def test_bootstrap_handles_resamples_with_fewer_than_three_distinct_reviewers():
    rows = [
        {"document_id": "d1", "unit_id": "u1", "reviewer_id": "r1", "label": "supported"},
        {"document_id": "d1", "unit_id": "u1", "reviewer_id": "r2", "label": "contradicted"},
        {"document_id": "d2", "unit_id": "u2", "reviewer_id": "r2", "label": "supported"},
        {"document_id": "d2", "unit_id": "u2", "reviewer_id": "r3", "label": "contradicted"},
        {"document_id": "d3", "unit_id": "u3", "reviewer_id": "r1", "label": "supported"},
        {"document_id": "d3", "unit_id": "u3", "reviewer_id": "r3", "label": "contradicted"},
    ]
    report = bootstrap_multi_rater_document_clusters(
        rows, n_resamples=150, seed=9
    )
    assert report["krippendorff_alpha_nominal"]["valid_resamples"] == 150
    assert report["krippendorff_alpha_nominal"]["undefined_resamples"] == 0
