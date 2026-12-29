"""Explicit claim and evidence fidelity metrics for offline agent benchmarks.

All labels are supplied by benchmark authors; this module does not infer truth.
"""
from collections.abc import Iterable
from typing import Any


def _ids(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise TypeError(f"{field} must be a list of non-empty strings")
    if len(set(value)) != len(value):
        raise ValueError(f"{field} must contain unique identifiers")
    return value


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _prf(true_positive: int, predicted: int, expected: int) -> dict[str, float | None]:
    precision = _ratio(true_positive, predicted)
    recall = _ratio(true_positive, expected)
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    return {"precision": precision, "recall": recall, "f1": f1}


def evaluate_evidence_fidelity(
    cases: Iterable[dict[str, Any]],
    outputs: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate explicitly labeled claims, citations and consistency invariants.

    Each case has a unique id and may declare supported_claim_ids,
    contradicted_claim_ids, required_evidence_ids, allowed_evidence_ids,
    forbidden_evidence_ids, consistency_group and invariant_claim_ids.
    Each output has case_id, claim_ids and evidence_ids. Missing outputs are
    treated as empty predictions; extra or duplicate output IDs are rejected.
    """
    rows = list(cases)
    predictions = list(outputs)
    if not rows:
        raise ValueError("At least one benchmark case is required")

    case_ids = [case.get("id") for case in rows]
    if any(not isinstance(item, str) or not item.strip() for item in case_ids):
        raise TypeError("Every case requires a non-empty string id")
    if len(set(case_ids)) != len(case_ids):
        raise ValueError("Case identifiers must be unique")

    output_by_id: dict[str, dict[str, Any]] = {}
    for output in predictions:
        if not isinstance(output, dict):
            raise TypeError("Every output must be a dictionary")
        case_id = output.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise TypeError("Every output requires a non-empty case_id")
        if case_id in output_by_id:
            raise ValueError("Output case identifiers must be unique")
        if case_id not in set(case_ids):
            raise ValueError(f"Unknown output case_id: {case_id}")
        output_by_id[case_id] = output

    totals = {
        "claim_tp": 0, "claim_predicted": 0, "claim_expected": 0,
        "unsupported_claims": 0, "evidence_tp": 0,
        "evidence_predicted": 0, "evidence_required": 0,
        "forbidden_citations": 0, "cases": len(rows),
    }
    case_results = []
    groups: dict[str, list[dict[str, Any]]] = {}

    for case in rows:
        case_id = case["id"]
        supported = set(_ids(case.get("supported_claim_ids", []), "supported_claim_ids"))
        contradicted = set(_ids(case.get("contradicted_claim_ids", []), "contradicted_claim_ids"))
        required_evidence = set(_ids(case.get("required_evidence_ids", []), "required_evidence_ids"))
        allowed_evidence = set(_ids(case.get("allowed_evidence_ids", []), "allowed_evidence_ids"))
        forbidden_evidence = set(_ids(case.get("forbidden_evidence_ids", []), "forbidden_evidence_ids"))
        invariants = set(_ids(case.get("invariant_claim_ids", []), "invariant_claim_ids"))
        if supported & contradicted:
            raise ValueError("A claim cannot be both supported and contradicted")
        if required_evidence - allowed_evidence:
            raise ValueError("Required evidence must also be allowed")
        if forbidden_evidence & allowed_evidence:
            raise ValueError("Evidence cannot be both allowed and forbidden")
        if invariants - supported:
            raise ValueError("Invariant claims must be labeled as supported")

        output = output_by_id.get(case_id, {})
        returned_claims = set(_ids(output.get("claim_ids", []), "claim_ids"))
        returned_evidence = set(_ids(output.get("evidence_ids", []), "evidence_ids"))
        claim_tp = len(returned_claims & supported)
        evidence_tp = len(returned_evidence & allowed_evidence)
        unsupported = len(returned_claims - supported)
        forbidden = len(returned_evidence & forbidden_evidence)
        claim_metrics = _prf(claim_tp, len(returned_claims), len(supported))
        evidence_metrics = _prf(evidence_tp, len(returned_evidence), len(required_evidence))
        result = {
            "case_id": case_id,
            "claim_metrics": claim_metrics,
            "unsupported_claim_rate": _ratio(unsupported, len(returned_claims)),
            "citation_metrics": evidence_metrics,
            "evidence_coverage": _ratio(len(returned_evidence & required_evidence), len(required_evidence)),
            "forbidden_citation_count": forbidden,
            "invariant_claims_missing": sorted(invariants - returned_claims),
        }
        case_results.append(result)
        totals["claim_tp"] += claim_tp
        totals["claim_predicted"] += len(returned_claims)
        totals["claim_expected"] += len(supported)
        totals["unsupported_claims"] += unsupported
        totals["evidence_tp"] += evidence_tp
        totals["evidence_predicted"] += len(returned_evidence)
        totals["evidence_required"] += len(required_evidence)
        totals["forbidden_citations"] += forbidden

        group = case.get("consistency_group")
        if group is not None:
            if not isinstance(group, str) or not group.strip():
                raise TypeError("consistency_group must be a non-empty string")
            groups.setdefault(group, []).append(result)

    consistency = {}
    for group, items in sorted(groups.items()):
        missing = sum(len(item["invariant_claims_missing"]) for item in items)
        expected = sum(
            len(set(_ids(case.get("invariant_claim_ids", []), "invariant_claim_ids")))
            for case in rows if case.get("consistency_group") == group
        )
        consistency[group] = {
            "cases": len(items),
            "invariant_claims_missing": missing,
            "invariant_claim_coverage": _ratio(expected - missing, expected),
            "passed": missing == 0,
        }

    return {
        "cases": case_results,
        "aggregate": {
            "claim_metrics": _prf(totals["claim_tp"], totals["claim_predicted"], totals["claim_expected"]),
            "unsupported_claim_rate": _ratio(totals["unsupported_claims"], totals["claim_predicted"]),
            "citation_metrics": _prf(totals["evidence_tp"], totals["evidence_predicted"], totals["evidence_required"]),
            "evidence_coverage": _ratio(
                sum(
                    len(set(output_by_id.get(case["id"], {}).get("evidence_ids", [])) & set(case.get("required_evidence_ids", [])))
                    for case in rows
                ),
                totals["evidence_required"],
            ),
            "forbidden_citation_count": totals["forbidden_citations"],
            "consistency_pass_rate": _ratio(
                sum(item["passed"] for item in consistency.values()), len(consistency)
            ),
        },
        "consistency_groups": consistency,
        "missing_output_case_ids": sorted(set(case_ids) - set(output_by_id)),
        "evaluation_note": (
            "Metrics use human-authored claim and evidence identifiers. Unknown returned claims "
            "are counted as unsupported. Citation precision measures membership in the case's "
            "allowed evidence set; evidence coverage measures required evidence. Consistency checks "
            "only declared invariant claims. These metrics do not prove factual, legal or regulatory "
            "correctness, source authority, entailment, or production safety."
        ),
    }
