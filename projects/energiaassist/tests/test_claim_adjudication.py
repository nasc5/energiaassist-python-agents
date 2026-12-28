import pytest

import json
from pathlib import Path

from projects.energiaassist.app.claim_adjudication import evaluate_claim_adjudications


FIXTURE = Path(__file__).parent / "fixtures" / "claim_adjudication_cases.json"


def test_two_reviewer_agreement_and_disagreement_report():
    annotations = json.loads(FIXTURE.read_text(encoding="utf-8"))
    report = evaluate_claim_adjudications(
        annotations, reviewer_a="reviewer-a", reviewer_b="reviewer-b"
    )
    assert report["common_claim_count"] == 3
    assert report["observed_agreement"] == pytest.approx(2 / 3)
    assert report["cohen_kappa"] is not None
    assert report["unmatched_claim_ids"]["reviewer-a"] == ["claim-only-a"]
    assert report["disagreements"] == [{
        "claim_id": "claim-2",
        "reviewer-a": "contradicted",
        "reviewer-b": "insufficient_evidence",
    }]


def test_empty_overlap_returns_none_metrics():
    report = evaluate_claim_adjudications(
        [{"claim_id": "a", "reviewer_id": "reviewer-a",
          "label": "supported", "evidence_ids": []}],
        reviewer_a="reviewer-a", reviewer_b="reviewer-b"
    )
    assert report["common_claim_count"] == 0
    assert report["observed_agreement"] is None
    assert report["cohen_kappa"] is None


def test_duplicate_reviewer_claim_annotation_is_rejected():
    annotation = {"claim_id": "a", "reviewer_id": "reviewer-a",
                  "label": "supported", "evidence_ids": []}
    with pytest.raises(ValueError, match="Duplicate annotation"):
        evaluate_claim_adjudications(
            [annotation, annotation],
            reviewer_a="reviewer-a", reviewer_b="reviewer-b"
        )


def test_unknown_label_is_rejected():
    with pytest.raises(ValueError, match="label must be"):
        evaluate_claim_adjudications(
            [{"claim_id": "a", "reviewer_id": "reviewer-a",
              "label": "maybe", "evidence_ids": []}],
            reviewer_a="reviewer-a", reviewer_b="reviewer-b"
        )
