"""GD9.6a offline PM view model from the exact documentary quartet, no I/O."""
import json

from scripts import skogssikt_documented_storage_register as base
from scripts import skogssikt_documented_storage_extension as extension
from scripts import skogssikt_recovery_priority as priority
from scripts import skogssikt_recovery_gate_review as gates


def _empty():
    result = dict.fromkeys(base.AUTHORITY, False)
    result.update(schema_version=1, classification="unavailable", decision="HOLD",
                  coverage="unknown", evidence_mode="documentary_only",
                  documented_on=None, current_inventory_verified=False,
                  customer_readiness="unknown", operation_allowed=False,
                  owner_approval=False, summary=None, datasets=[], routes=[],
                  source_pins=None)
    return result


def project_storage_overview(base_raw, extension_raw, proposal_raw, matrix_raw):
    """Project verified fixed inputs; never publish partial, stale or live claims.

    Exact historical pins establish consistency, not authenticity or freshness.
    No extra sources, external lookup, data operations, or mutable approvals.
    """
    result = _empty()
    gate = gates.inspect_recovery_gates(base_raw, extension_raw, proposal_raw, matrix_raw)
    if gate["classification"] != "documentary_recovery_gate_review":
        return result
    register = extension.inspect_extended_register(base_raw, extension_raw)
    plan = priority.inspect_recovery_proposal(base_raw, extension_raw, proposal_raw)
    # Parse only after upstream validation of every exact byte sequence.
    original, supplement, proposal = (json.loads(raw) for raw in
                                      (base_raw, extension_raw, proposal_raw))
    groups = {}
    for origin, document in (("base", original), ("extension", supplement)):
        for row in document["rows"]:
            groups.setdefault(row["alias"], []).append({
                "register": origin, "kind": row["kind"],
                "documented_custody_roles": list(row["custody"]),
                "historical_observations": row["observations"],
                "historical_scoped_metrics": row["metrics"],
                "historical_restore": row["historical_restore"],
            })
    if list(groups) != register["current_unknown_aliases"]:
        return result
    datasets = []
    for row in proposal["rows"]:
        alias = row["alias"]
        datasets.append({
            "alias": alias, "kind": groups[alias][0]["kind"],
            "documentary_scopes": groups[alias],
            "proposed_priority": row["priority"],
            "proposed_rpo_hours": row["proposed_rpo_hours"],
            "proposed_rto_hours": row["proposed_rto_hours"],
            "historical_restore_scope": row["historical_restore_scope"],
            "next_documentary_review": row["next_review"],
            "current_availability": "unknown", "current_freshness": "unknown",
            "absence": "unknown", "independent_backup": "unknown",
            "actual_rpo": "unknown", "actual_rto": "unknown",
            "customer_readiness": "unknown",
            "decision": "HOLD", "operation_allowed": False,
        })
    result.update(
        classification="documentary_pm_storage_overview",
        coverage=register["coverage"], documented_on=original["documented_on"],
        source_pins={"base": base.REGISTER_PIN, "extension": extension.EXTENSION_PIN,
                     "proposal": priority.PLAN_PIN, "gates": gates.MATRIX_PIN},
        summary={
            "documented_aliases": len(datasets),
            "source_analysis_aliases": register["source_analysis_count"],
            "synthetic_aliases": register["synthetic_count"],
            "supplemental_scopes": register["supplemental_scope_count"],
            "historical_scoped_restore_aliases": len(register["historical_scoped_restore_aliases"]),
            "current_unknown_aliases": len(register["current_unknown_aliases"]),
            "proposed_priority_counts": plan["priority_counts"],
            "routes": gate["route_count"],
            "requirements_per_route": gate["gate_count_per_route"],
            "unresolved_gate_requirements": gate["unresolved_total"],
            "unknown_gate_requirements": sum(r["unknown_count"] for r in gate["routes"]),
            "not_granted_owner_dispositions": sum(r["not_granted_count"] for r in gate["routes"]),
            "verified_current_gate_passes": gate["current_gate_pass_count"],
        },
        datasets=datasets, routes=gate["routes"])
    return result
