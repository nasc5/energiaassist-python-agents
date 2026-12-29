"""Tests for explicit claim/evidence fidelity metrics."""
import pytest

from projects.energiaassist.app.evidence_fidelity import evaluate_evidence_fidelity


def test_claim_citation_and_consistency_metrics_use_explicit_labels():
    cases = [
        {
            "id": "q1", "supported_claim_ids": ["c1", "c2"],
            "contradicted_claim_ids": ["bad1"],
            "required_evidence_ids": ["doc1"], "allowed_evidence_ids": ["doc1", "doc2"],
            "forbidden_evidence_ids": ["old-doc"], "consistency_group": "same-fact",
            "invariant_claim_ids": ["c1"],
        },
        {
            "id": "q2", "supported_claim_ids": ["c1"],
            "required_evidence_ids": ["doc1"], "allowed_evidence_ids": ["doc1"],
            "consistency_group": "same-fact", "invariant_claim_ids": ["c1"],
        },
    ]
    outputs = [
        {"case_id": "q1", "claim_ids": ["c1", "bad1", "unknown"], "evidence_ids": ["doc1", "old-doc"]},
        {"case_id": "q2", "claim_ids": ["c1"], "evidence_ids": ["doc1"]},
    ]
    result = evaluate_evidence_fidelity(cases, outputs)
    aggregate = result["aggregate"]
    assert aggregate["claim_metrics"]["precision"] == pytest.approx(2 / 4)
    assert aggregate["claim_metrics"]["recall"] == pytest.approx(2 / 3)
    assert aggregate["unsupported_claim_rate"] == pytest.approx(2 / 4)
    assert aggregate["citation_metrics"]["precision"] == pytest.approx(2 / 3)
    assert aggregate["evidence_coverage"] == 1.0
    assert aggregate["forbidden_citation_count"] == 1
    assert result["consistency_groups"]["same-fact"]["passed"] is True


def test_missing_outputs_and_empty_denominators_are_none():
    result = evaluate_evidence_fidelity(
        [{"id": "empty"}], []
    )
    assert result["aggregate"]["claim_metrics"]["precision"] is None
    assert result["aggregate"]["claim_metrics"]["recall"] is None
    assert result["aggregate"]["citation_metrics"]["precision"] is None
    assert result["aggregate"]["evidence_coverage"] is None
    assert result["missing_output_case_ids"] == ["empty"]


def test_invariant_claim_omission_fails_consistency_group():
    result = evaluate_evidence_fidelity(
        [{
            "id": "q", "supported_claim_ids": ["stable"],
            "consistency_group": "g", "invariant_claim_ids": ["stable"],
        }],
        [{"case_id": "q", "claim_ids": [], "evidence_ids": []}],
    )
    assert result["consistency_groups"]["g"]["passed"] is False
    assert result["aggregate"]["consistency_pass_rate"] == 0.0


@pytest.mark.parametrize("cases", [
    [{"id": "x"}, {"id": "x"}],
    [{"id": "x", "supported_claim_ids": ["a"], "contradicted_claim_ids": ["a"]}],
    [{"id": "x", "required_evidence_ids": ["missing"], "allowed_evidence_ids": []}],
    [{"id": "x", "allowed_evidence_ids": ["doc"], "forbidden_evidence_ids": ["doc"]}],
])
def test_invalid_case_labels_are_rejected(cases):
    with pytest.raises(ValueError, match="unique|both|allowed"):
        evaluate_evidence_fidelity(cases, [])


def test_duplicate_claim_or_evidence_ids_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        evaluate_evidence_fidelity(
            [{"id": "x"}],
            [{"case_id": "x", "claim_ids": ["a", "a"], "evidence_ids": []}],
        )
