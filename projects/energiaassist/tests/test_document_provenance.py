"""Tests for temporal applicability and provenance diagnostics."""
import pytest

from projects.energiaassist.app.document_provenance import assess_document_evidence


def _doc(document_id, **overrides):
    data = {
        "document_id": document_id,
        "source": "Diário Oficial (fixture sintética)",
        "authority_rank": 1,
        "published_at": "2026-01-01",
        "effective_from": "2026-02-01",
        "effective_to": None,
        "superseded": False,
    }
    data.update(overrides)
    return data


def test_excludes_future_expired_and_superseded_documents():
    result = assess_document_evidence(
        [
            _doc("current"),
            _doc("future", published_at="2027-01-01"),
            _doc("not-effective", effective_from="2027-01-01"),
            _doc("expired", effective_to="2026-03-01"),
            _doc("superseded", superseded=True),
        ],
        as_of="2026-06-01",
    )
    assert result["applicable_document_ids"] == ["current"]
    assert result["excluded_document_ids"] == [
        "expired", "future", "not-effective", "superseded"
    ]


def test_same_rank_applicable_documents_are_flagged_not_auto_resolved():
    result = assess_document_evidence(
        [_doc("doc-a"), _doc("doc-b")],
        as_of="2026-06-01",
    )
    assert result["requires_abstention_or_human_review"] is True
    assert result["same_rank_overlaps"][0]["document_ids"] == ["doc-a", "doc-b"]


def test_different_rank_documents_are_not_flagged_as_same_rank_overlap():
    result = assess_document_evidence(
        [_doc("higher", authority_rank=0), _doc("lower", authority_rank=2)],
        as_of="2026-06-01",
    )
    assert result["same_rank_overlaps"] == []
    assert result["requires_abstention_or_human_review"] is False


@pytest.mark.parametrize("documents", [
    [_doc("same"), _doc("same")],
    [_doc("bad-rank", authority_rank=True)],
    [_doc("bad-period", effective_from="2026-05-01", effective_to="2026-04-01")],
    [{"document_id": "incomplete"}],
])
def test_invalid_provenance_metadata_is_rejected(documents):
    with pytest.raises((TypeError, ValueError)):
        assess_document_evidence(documents, as_of="2026-06-01")


def test_invalid_reference_date_is_rejected():
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        assess_document_evidence([], as_of="June 2026")
