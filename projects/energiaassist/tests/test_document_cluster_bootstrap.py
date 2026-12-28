import pytest

from projects.energiaassist.app.document_cluster_bootstrap import (
    bootstrap_document_cluster_agreement,
)


def _rows():
    rows = []
    documents = {
        "doc-a": [("a1", "supported", "supported"), ("a2", "supported", "supported")],
        "doc-b": [("b1", "contradicted", "insufficient_evidence")],
        "doc-c": [("c1", "insufficient_evidence", "insufficient_evidence")],
    }
    for document_id, claims in documents.items():
        category = "regulatory" if document_id != "doc-c" else "technical"
        for claim_id, left, right in claims:
            rows.extend([
                {"document_id": document_id, "claim_id": claim_id, "reviewer_id": "r1", "label": left, "category": category},
                {"document_id": document_id, "claim_id": claim_id, "reviewer_id": "r2", "label": right, "category": category},
            ])
    return rows


def test_document_bootstrap_is_reproducible_and_reports_clusters():
    first = bootstrap_document_cluster_agreement(
        _rows(), reviewer_a="r1", reviewer_b="r2", n_resamples=250, seed=31
    )
    second = bootstrap_document_cluster_agreement(
        _rows(), reviewer_a="r1", reviewer_b="r2", n_resamples=250, seed=31
    )
    assert first == second
    assert first["document_count"] == 3
    assert first["paired_claim_count"] == 4
    assert first["claims_per_document"] == {"doc-a": 2, "doc-b": 1, "doc-c": 1}
    assert first["documents_by_category"] == {"regulatory": 2, "technical": 1}
    assert first["observed_agreement"]["percentile_interval"]["valid_resamples"] == 250


def test_incomplete_claims_are_excluded_and_reported():
    rows = _rows() + [{
        "document_id": "doc-a", "claim_id": "a3", "reviewer_id": "r1",
        "label": "supported", "category": "regulatory",
    }]
    report = bootstrap_document_cluster_agreement(
        rows, reviewer_a="r1", reviewer_b="r2", n_resamples=100
    )
    assert report["unmatched_claims"] == ["doc-a/a3"]
    assert report["paired_claim_count"] == 4


def test_document_category_must_be_consistent():
    rows = _rows()
    rows[1]["category"] = "different"
    with pytest.raises(ValueError, match="Conflicting categories"):
        bootstrap_document_cluster_agreement(rows, reviewer_a="r1", reviewer_b="r2")


def test_duplicate_and_invalid_document_metadata_are_rejected():
    rows = _rows()
    with pytest.raises(ValueError, match="Duplicate annotation"):
        bootstrap_document_cluster_agreement(
            rows + [rows[0]], reviewer_a="r1", reviewer_b="r2"
        )
    bad = _rows()
    bad[0]["document_id"] = ""
    with pytest.raises(ValueError, match="document_id"):
        bootstrap_document_cluster_agreement(bad, reviewer_a="r1", reviewer_b="r2")


def test_unanimous_labels_produce_explicit_undefined_kappa():
    rows = [
        {"document_id": f"d{i}", "claim_id": "c", "reviewer_id": reviewer, "label": "supported"}
        for i in range(3) for reviewer in ("r1", "r2")
    ]
    report = bootstrap_document_cluster_agreement(
        rows, reviewer_a="r1", reviewer_b="r2", n_resamples=100
    )
    assert report["cohen_kappa"]["estimate"] is None
    assert report["cohen_kappa"]["undefined_resamples"] == 100
