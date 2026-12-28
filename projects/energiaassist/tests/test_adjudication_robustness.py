import pytest

from projects.energiaassist.app.adjudication_robustness import (
    bootstrap_adjudication_robustness,
)


def _annotations():
    rows = []
    pairs = [
        ("c1", "supported", "supported", "regulatory"),
        ("c2", "contradicted", "contradicted", "regulatory"),
        ("c3", "supported", "insufficient_evidence", "technical"),
        ("c4", "insufficient_evidence", "insufficient_evidence", "technical"),
    ]
    for claim_id, left, right, category in pairs:
        rows.extend([
            {"claim_id": claim_id, "reviewer_id": "a", "label": left, "category": category},
            {"claim_id": claim_id, "reviewer_id": "b", "label": right, "category": category},
        ])
    return rows


def test_bootstrap_is_reproducible_and_stratified_by_claim():
    first = bootstrap_adjudication_robustness(
        _annotations(), reviewer_a="a", reviewer_b="b", n_resamples=300, seed=17
    )
    second = bootstrap_adjudication_robustness(
        _annotations(), reviewer_a="a", reviewer_b="b", n_resamples=300, seed=17
    )
    assert first == second
    assert first["paired_claim_count"] == 4
    assert first["category_counts"] == {"regulatory": 2, "technical": 2}
    assert first["observed_agreement"]["estimate"] == pytest.approx(0.75)
    assert first["observed_agreement"]["percentile_interval"]["valid_resamples"] == 300


def test_perfect_unanimity_reports_undefined_kappa_resamples():
    rows = [
        {"claim_id": f"c{i}", "reviewer_id": reviewer, "label": "supported"}
        for i in range(3) for reviewer in ("a", "b")
    ]
    report = bootstrap_adjudication_robustness(
        rows, reviewer_a="a", reviewer_b="b", n_resamples=100
    )
    assert report["cohen_kappa"]["estimate"] is None
    assert report["cohen_kappa"]["undefined_resamples"] == 100
    assert report["cohen_kappa"]["percentile_interval"]["lower"] is None


def test_unmatched_claims_are_reported_not_resampled():
    rows = _annotations() + [
        {"claim_id": "only-a", "reviewer_id": "a", "label": "supported"}
    ]
    report = bootstrap_adjudication_robustness(
        rows, reviewer_a="a", reviewer_b="b", n_resamples=100
    )
    assert report["unmatched_claim_ids"] == ["only-a"]


def test_conflicting_category_and_duplicate_annotations_are_rejected():
    rows = _annotations()
    rows[1]["category"] = "different"
    with pytest.raises(ValueError, match="conflicting categories"):
        bootstrap_adjudication_robustness(rows, reviewer_a="a", reviewer_b="b")
    with pytest.raises(ValueError, match="Duplicate annotation"):
        bootstrap_adjudication_robustness(
            _annotations() + [_annotations()[0]], reviewer_a="a", reviewer_b="b"
        )


def test_invalid_bootstrap_size_is_rejected():
    with pytest.raises(ValueError, match=">= 100"):
        bootstrap_adjudication_robustness(
            _annotations(), reviewer_a="a", reviewer_b="b", n_resamples=99
        )
