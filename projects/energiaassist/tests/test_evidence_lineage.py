import pytest

import json
from pathlib import Path

from projects.energiaassist.app.evidence_lineage import evaluate_evidence_lineage


FIXTURE = Path(__file__).parent / "fixtures" / "evidence_lineage_cases.json"


def test_synthetic_lineage_fixture_reports_valid_and_broken_links():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    report = evaluate_evidence_lineage(**data)
    assert report["counts"]["valid_citations"] == 1
    assert report["claim_evidence_coverage"] == 0.5
    assert report["chunk_citation_coverage"] == 0.5
    assert report["orphan_claim_ids"] == ["claim-no-evidence"]
    assert report["orphan_chunk_ids"] == ["chunk-orphan"]
    assert [item["reason"] for item in report["invalid_citations"]] == [
        "excerpt_hash_mismatch", "unknown_document"
    ]
    assert report["lineage_complete"] is False


def test_empty_denominators_are_none():
    report = evaluate_evidence_lineage(
        documents=[], chunks=[], claims=[], answers=[], citations=[]
    )
    assert report["claim_evidence_coverage"] is None
    assert report["chunk_citation_coverage"] is None
    assert report["invalid_citation_rate"] is None
    assert report["lineage_complete"] is True


def test_chunk_cannot_claim_a_different_document_version():
    with pytest.raises(ValueError, match="source_version"):
        evaluate_evidence_lineage(
            documents=[{"document_id": "d", "source_version": "v1"}],
            chunks=[{"chunk_id": "c", "document_id": "d",
                     "source_version": "v2", "page": 1, "excerpt_hash": "h"}],
            claims=[], answers=[], citations=[]
        )


def test_claim_must_reference_an_existing_answer():
    with pytest.raises(ValueError, match="unknown answer"):
        evaluate_evidence_lineage(
            documents=[], chunks=[],
            claims=[{"claim_id": "c", "answer_id": "missing"}],
            answers=[], citations=[]
        )
