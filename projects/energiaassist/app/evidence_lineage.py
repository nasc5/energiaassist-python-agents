"""Deterministic end-to-end document-to-answer lineage checks.

Identifiers and excerpt hashes establish traceability only; they do not prove
semantic entailment, source authority, authenticity or legal validity.
"""
from __future__ import annotations

from typing import Any


def _records(value: Any, name: str, id_field: str) -> dict[str, dict[str, Any]]:
    if not isinstance(value, list):
        raise TypeError(f"{name} must be a list")
    result: dict[str, dict[str, Any]] = {}
    for item in value:
        if not isinstance(item, dict):
            raise TypeError(f"Each {name} item must be a dictionary")
        identifier = item.get(id_field)
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError(f"{name}.{id_field} must be a non-empty string")
        if identifier in result:
            raise ValueError(f"Duplicate {name} identifier: {identifier}")
        result[identifier] = item
    return result


def evaluate_evidence_lineage(
    *,
    documents: list[dict[str, Any]],
    chunks: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    answers: list[dict[str, Any]],
    citations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate document -> chunk -> claim -> answer citation relationships.

    Required fields:
    documents(document_id, source_version)
    chunks(chunk_id, document_id, source_version, page, excerpt_hash)
    claims(claim_id, answer_id)
    answers(answer_id)
    citations(answer_id, claim_id, chunk_id, document_id, source_version, page,
              excerpt_hash)

    A citation is valid only when every referenced entity exists and its
    document/version/page/hash agrees with the chunk metadata.
    """
    docs = _records(documents, "documents", "document_id")
    chunk_map = _records(chunks, "chunks", "chunk_id")
    claim_map = _records(claims, "claims", "claim_id")
    answer_map = _records(answers, "answers", "answer_id")
    if not isinstance(citations, list):
        raise TypeError("citations must be a list")

    for chunk_id, chunk in chunk_map.items():
        doc_id = chunk.get("document_id")
        if doc_id not in docs:
            raise ValueError(f"Chunk {chunk_id} references unknown document {doc_id}")
        for field in ("source_version", "page", "excerpt_hash"):
            if field not in chunk or chunk[field] in (None, ""):
                raise ValueError(f"Chunk {chunk_id} is missing {field}")
        if chunk["source_version"] != docs[doc_id].get("source_version"):
            raise ValueError(f"Chunk {chunk_id} source_version differs from its document")

    for claim_id, claim in claim_map.items():
        if claim.get("answer_id") not in answer_map:
            raise ValueError(f"Claim {claim_id} references unknown answer")

    invalid: list[dict[str, Any]] = []
    cited_claims: set[str] = set()
    cited_chunks: set[str] = set()
    valid_citations = 0
    seen_citations: set[tuple[Any, ...]] = set()
    for index, citation in enumerate(citations):
        if not isinstance(citation, dict):
            raise TypeError("Each citation must be a dictionary")
        key = tuple(citation.get(field) for field in (
            "answer_id", "claim_id", "chunk_id", "document_id",
            "source_version", "page", "excerpt_hash",
        ))
        if key in seen_citations:
            invalid.append({"index": index, "reason": "duplicate_citation"})
            continue
        seen_citations.add(key)
        reason = None
        answer_id, claim_id = citation.get("answer_id"), citation.get("claim_id")
        chunk_id, doc_id = citation.get("chunk_id"), citation.get("document_id")
        chunk = chunk_map.get(chunk_id)
        if answer_id not in answer_map:
            reason = "unknown_answer"
        elif claim_id not in claim_map:
            reason = "unknown_claim"
        elif claim_map[claim_id]["answer_id"] != answer_id:
            reason = "claim_answer_mismatch"
        elif chunk is None:
            reason = "unknown_chunk"
        elif doc_id not in docs:
            reason = "unknown_document"
        elif chunk["document_id"] != doc_id:
            reason = "chunk_document_mismatch"
        elif citation.get("source_version") != chunk["source_version"]:
            reason = "source_version_mismatch"
        elif citation.get("page") != chunk["page"]:
            reason = "page_mismatch"
        elif citation.get("excerpt_hash") != chunk["excerpt_hash"]:
            reason = "excerpt_hash_mismatch"
        if reason:
            invalid.append({"index": index, "reason": reason})
        else:
            valid_citations += 1
            cited_claims.add(claim_id)
            cited_chunks.add(chunk_id)

    claims_with_evidence = len(cited_claims)
    claim_count = len(claim_map)
    chunk_count = len(chunk_map)
    return {
        "counts": {
            "documents": len(docs), "chunks": chunk_count,
            "claims": claim_count, "answers": len(answer_map),
            "citations": len(citations), "valid_citations": valid_citations,
        },
        "claim_evidence_coverage": (
            claims_with_evidence / claim_count if claim_count else None
        ),
        "chunk_citation_coverage": (
            len(cited_chunks) / chunk_count if chunk_count else None
        ),
        "orphan_claim_ids": sorted(set(claim_map) - cited_claims),
        "orphan_chunk_ids": sorted(set(chunk_map) - cited_chunks),
        "invalid_citations": invalid,
        "invalid_citation_rate": (
            len(invalid) / len(citations) if citations else None
        ),
        "lineage_complete": not invalid and not (set(claim_map) - cited_claims),
        "interpretation": (
            "Identifier and metadata consistency only; no semantic entailment, "
            "source authenticity, authority, effective-date or legal-validity "
            "verification is performed."
        ),
    }
