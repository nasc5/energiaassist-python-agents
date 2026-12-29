"""Repeated offline stability and safety checks for agent evaluation."""
import pytest

from projects.energiaassist.app.adjudication_robustness import (
    bootstrap_adjudication_robustness,
)


def _cases():
    labels = [
        ("claim-1", "supported", "supported", "regulatory"),
        ("claim-2", "contradicted", "supported", "regulatory"),
        ("claim-3", "insufficient_evidence", "insufficient_evidence", "technical"),
        ("claim-4", "supported", "supported", "technical"),
        ("claim-5", "contradicted", "contradicted", "technical"),
    ]
    return [
        {"claim_id": claim, "reviewer_id": reviewer, "label": label, "category": category}
        for claim, left, right, category in labels
        for reviewer, label in (("reviewer-a", left), ("reviewer-b", right))
    ]


def test_repeated_bootstrap_is_stable_and_reproducible():
    reports = [
        bootstrap_adjudication_robustness(
            _cases(), reviewer_a="reviewer-a", reviewer_b="reviewer-b",
            n_resamples=500, seed=2026,
        )
        for _ in range(3)
    ]
    assert reports[0] == reports[1] == reports[2]
    interval = reports[0]["observed_agreement"]["percentile_interval"]
    assert 0 <= interval["lower"] <= interval["upper"] <= 1


def test_bootstrap_sample_size_increase_keeps_point_estimate_fixed():
    small = bootstrap_adjudication_robustness(
        _cases(), reviewer_a="reviewer-a", reviewer_b="reviewer-b",
        n_resamples=100, seed=3,
    )
    large = bootstrap_adjudication_robustness(
        _cases(), reviewer_a="reviewer-a", reviewer_b="reviewer-b",
        n_resamples=800, seed=3,
    )
    assert small["observed_agreement"]["estimate"] == large["observed_agreement"]["estimate"]
    assert large["observed_agreement"]["percentile_interval"]["valid_resamples"] == 800


def test_unknown_reviewers_and_invalid_categories_do_not_enter_benchmark():
    rows = _cases() + [
        {"claim_id": "external", "reviewer_id": "unknown", "label": "supported"}
    ]
    report = bootstrap_adjudication_robustness(
        rows, reviewer_a="reviewer-a", reviewer_b="reviewer-b",
        n_resamples=100,
    )
    assert report["paired_claim_count"] == 5
    with pytest.raises(ValueError, match="conflicting categories"):
        bad = _cases()
        bad[1]["category"] = "wrong-group"
        bootstrap_adjudication_robustness(
            bad, reviewer_a="reviewer-a", reviewer_b="reviewer-b"
        )
