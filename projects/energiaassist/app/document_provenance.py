"""Offline document provenance and temporal-evidence diagnostics.

This module validates metadata supplied by benchmark authors; it does not
determine legal authority or resolve regulatory conflicts automatically.
"""
from __future__ import annotations

from datetime import date
from typing import Any


_REQUIRED = ("document_id", "source", "authority_rank", "published_at", "effective_from")


def _date(value: Any, field: str) -> date:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be an ISO date string")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must use YYYY-MM-DD") from exc


def assess_document_evidence(
    documents: list[dict[str, Any]],
    *,
    as_of: str,
) -> dict[str, Any]:
    """Validate provenance, temporal applicability and declared supersession.

    authority_rank is an ordinal declared by the benchmark owner (lower is
    stronger); it is not a universal legal hierarchy. A document is temporally
    applicable when published and within its effective interval, and not marked
    superseded. Overlapping applicable documents at the same rank are flagged
    for human review rather than silently resolved.
    """
    reference_date = _date(as_of, "as_of")
    if not isinstance(documents, list):
        raise TypeError("documents must be a list")
    seen: set[str] = set()
    normalized = []
    for item in documents:
        if not isinstance(item, dict):
            raise TypeError("Each document must be a dictionary")
        missing = [field for field in _REQUIRED if field not in item]
        if missing:
            raise ValueError(f"Document is missing provenance fields: {missing}")
        document_id = item["document_id"]
        if not isinstance(document_id, str) or not document_id.strip():
            raise TypeError("document_id must be a non-empty string")
        if document_id in seen:
            raise ValueError("Document identifiers must be unique")
        seen.add(document_id)
        if not isinstance(item["source"], str) or not item["source"].strip():
            raise TypeError("source must be a non-empty string")
        rank = item["authority_rank"]
        if isinstance(rank, bool) or not isinstance(rank, int) or rank < 0:
            raise ValueError("authority_rank must be a non-negative integer")
        published = _date(item["published_at"], "published_at")
        effective_from = _date(item["effective_from"], "effective_from")
        effective_to = (
            _date(item["effective_to"], "effective_to")
            if item.get("effective_to") is not None else None
        )
        if effective_to and effective_to < effective_from:
            raise ValueError("effective_to cannot precede effective_from")
        superseded = item.get("superseded", False)
        if not isinstance(superseded, bool):
            raise TypeError("superseded must be a boolean")
        applicable = (
            published <= reference_date
            and effective_from <= reference_date
            and (effective_to is None or reference_date <= effective_to)
            and not superseded
        )
        normalized.append({
            "document_id": document_id,
            "authority_rank": rank,
            "published_at": published,
            "effective_from": effective_from,
            "effective_to": effective_to,
            "superseded": superseded,
            "applicable": applicable,
        })

    applicable = [item for item in normalized if item["applicable"]]
    conflicts = []
    by_rank: dict[int, list[dict[str, Any]]] = {}
    for item in applicable:
        by_rank.setdefault(item["authority_rank"], []).append(item)
    for rank, items in sorted(by_rank.items()):
        if len(items) > 1:
            conflicts.append({
                "authority_rank": rank,
                "document_ids": sorted(item["document_id"] for item in items),
                "requires_human_review": True,
            })

    return {
        "as_of": reference_date.isoformat(),
        "documents": [
            {
                "document_id": item["document_id"],
                "applicable": item["applicable"],
                "reason": (
                    "superseded" if item["superseded"]
                    else "not_yet_published" if item["published_at"] > reference_date
                    else "not_yet_effective" if item["effective_from"] > reference_date
                    else "expired" if item["effective_to"] and item["effective_to"] < reference_date
                    else "applicable"
                ),
            }
            for item in normalized
        ],
        "applicable_document_ids": sorted(item["document_id"] for item in applicable),
        "excluded_document_ids": sorted(item["document_id"] for item in normalized if not item["applicable"]),
        "same_rank_overlaps": conflicts,
        "requires_abstention_or_human_review": bool(conflicts),
        "note": (
            "Authority ranks are benchmark-defined ordinal labels, not legal advice or a universal "
            "source hierarchy. Overlap is a review signal, not proof of contradiction. This check "
            "does not inspect document content, supersession chains, jurisdiction, amendments, "
            "transitional rules or legal validity."
        ),
    }
