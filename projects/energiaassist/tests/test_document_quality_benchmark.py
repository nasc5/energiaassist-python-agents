import pytest

from projects.energiaassist.app.document_quality_benchmark import (
    evaluate_document_quality_bundle,
)


def test_integrated_document_quality_keeps_dimensions_separate():
    report = evaluate_document_quality_bundle(
        temporal_documents=[
            {
                "document_id": "doc-a", "source": "synthetic",
                "authority_rank": 1, "published_at": "2025-01-01",
                "effective_from": "2025-02-01",
            },
            {
                "document_id": "doc-old", "source": "synthetic",
                "authority_rank": 1, "published_at": "2024-01-01",
                "effective_from": "2024-01-01", "effective_to": "2024-12-31",
            },
        ],
        as_of="2025-03-01",
        lineage={
            "documents": [{"document_id": "doc-a", "source_version": "v1"}],
            "chunks": [{
                "chunk_id": "chunk-a", "document_id": "doc-a",
                "source_version": "v1", "page": 2, "excerpt_hash": "hash-a",
            }],
            "claims": [{"claim_id": "claim-a", "answer_id": "answer-a"}],
            "answers": [{"answer_id": "answer-a"}],
            "citations": [{
                "answer_id": "answer-a", "claim_id": "claim-a",
                "chunk_id": "chunk-a", "document_id": "doc-a",
                "source_version": "v1", "page": 2, "excerpt_hash": "hash-a",
            }],
        },
        annotations=[
            {"claim_id": "claim-a", "reviewer_id": "r1",
             "label": "supported", "evidence_ids": ["doc-a:p2"]},
            {"claim_id": "claim-a", "reviewer_id": "r2",
             "label": "contradicted", "evidence_ids": ["doc-a:p2"]},
        ],
        reviewer_a="r1", reviewer_b="r2",
    )
    assert report["temporal_applicability"]["applicable_document_ids"] == ["doc-a"]
    assert report["evidence_lineage"]["lineage_complete"] is True
    assert report["human_adjudication"]["observed_agreement"] == 0
    assert report["non_applicable_or_unknown_citation_count"] == 0
    assert report["review_required"] is True


def test_integrated_benchmark_flags_citation_to_expired_document():
    report = evaluate_document_quality_bundle(
        temporal_documents=[{
            "document_id": "expired", "source": "synthetic",
            "authority_rank": 1, "published_at": "2020-01-01",
            "effective_from": "2020-01-01", "effective_to": "2020-12-31",
        }],
        as_of="2021-01-01",
        lineage={
            "documents": [{"document_id": "expired", "source_version": "v1"}],
            "chunks": [{
                "chunk_id": "c", "document_id": "expired",
                "source_version": "v1", "page": 1, "excerpt_hash": "h",
            }],
            "claims": [{"claim_id": "cl", "answer_id": "a"}],
            "answers": [{"answer_id": "a"}],
            "citations": [{
                "answer_id": "a", "claim_id": "cl", "chunk_id": "c",
                "document_id": "expired", "source_version": "v1",
                "page": 1, "excerpt_hash": "h",
            }],
        },
        annotations=[
            {"claim_id": "cl", "reviewer_id": "r1",
             "label": "supported", "evidence_ids": ["expired:p1"]},
            {"claim_id": "cl", "reviewer_id": "r2",
             "label": "supported", "evidence_ids": ["expired:p1"]},
        ],
        reviewer_a="r1", reviewer_b="r2",
    )
    assert report["citation_temporal_checks"][0]["status"] == "not_applicable_as_of_date"
    assert report["review_required"] is True


def test_bundle_requires_review_for_same_rank_temporal_overlap():
    report = evaluate_document_quality_bundle(
        temporal_documents=[
            {"document_id": "d1", "source": "s1", "authority_rank": 1,
             "published_at": "2020-01-01", "effective_from": "2020-01-01"},
            {"document_id": "d2", "source": "s2", "authority_rank": 1,
             "published_at": "2020-01-01", "effective_from": "2020-01-01"},
        ],
        as_of="2021-01-01",
        lineage={"documents": [], "chunks": [], "claims": [], "answers": [], "citations": []},
        annotations=[], reviewer_a="r1", reviewer_b="r2",
    )
    assert report["review_required"] is True
    assert report["human_adjudication"]["cohen_kappa"] is None
