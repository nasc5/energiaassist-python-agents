"""Integrated offline document-quality benchmark.

Combines temporal applicability, citation lineage and independent human
adjudication without collapsing their distinct meanings into one truth score.
"""
from __future__ import annotations

from typing import Any

from projects.energiaassist.app.claim_adjudication import evaluate_claim_adjudications
from projects.energiaassist.app.document_provenance import assess_document_evidence
from projects.energiaassist.app.evidence_lineage import evaluate_evidence_lineage


def evaluate_document_quality_bundle(
    *,
    temporal_documents: list[dict[str, Any]],
    as_of: str,
    lineage: dict[str, Any],
    annotations: list[dict[str, Any]],
    reviewer_a: str,
    reviewer_b: str,
) -> dict[str, Any]:
    """Run three complementary checks and cross-check cited document dates.

    Temporal metadata, lineage consistency and reviewer agreement are
    reported separately. A cited document that is not applicable on as_of is
    flagged for review; this function does not decide legal priority or truth.
    """
    temporal = assess_document_evidence(temporal_documents, as_of=as_of)
    lineage_report = evaluate_evidence_lineage(**lineage)
    adjudication = evaluate_claim_adjudications(
        annotations, reviewer_a=reviewer_a, reviewer_b=reviewer_b
    )

    applicable = set(temporal["applicable_document_ids"])
    known = {item["document_id"] for item in temporal_documents}
    citations = lineage.get("citations", [])
    citation_temporal_checks = []
    for index, citation in enumerate(citations):
        document_id = citation.get("document_id") if isinstance(citation, dict) else None
        if document_id not in known:
            status = "unknown_document"
        elif document_id not in applicable:
            status = "not_applicable_as_of_date"
        else:
            status = "temporally_applicable"
        citation_temporal_checks.append({
            "citation_index": index,
            "document_id": document_id,
            "status": status,
        })

    non_applicable_citations = [
        item for item in citation_temporal_checks
        if item["status"] != "temporally_applicable"
    ]
    return {
        "as_of": as_of,
        "temporal_applicability": temporal,
        "evidence_lineage": lineage_report,
        "human_adjudication": adjudication,
        "citation_temporal_checks": citation_temporal_checks,
        "non_applicable_or_unknown_citation_count": len(non_applicable_citations),
        "review_required": bool(
            temporal["requires_abstention_or_human_review"]
            or not lineage_report["lineage_complete"]
            or adjudication["disagreements"]
            or non_applicable_citations
        ),
        "interpretation": (
            "The dimensions are intentionally separate: temporal metadata "
            "does not prove legal authority; lineage does not prove semantic "
            "entailment; reviewer agreement does not prove truth. Human review "
            "is required for flagged conflicts and disagreements."
        ),
    }
