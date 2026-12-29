"""Fixture regression tests for synthetic document provenance scenarios."""
import json
from pathlib import Path

from projects.energiaassist.app.document_provenance import assess_document_evidence


def test_document_provenance_fixture_expectations():
    path = Path("projects/energiaassist/tests/fixtures/document_provenance_cases.json")
    cases = json.loads(path.read_text(encoding="utf-8"))
    assert len(cases) >= 4
    for case in cases:
        result = assess_document_evidence(case["documents"], as_of=case["as_of"])
        assert result["applicable_document_ids"] == case["expected_applicable_document_ids"]
        assert result["requires_abstention_or_human_review"] is case["expected_review"]
