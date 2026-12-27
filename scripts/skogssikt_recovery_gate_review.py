"""GD9.5c documentary recovery gates; no provider, authorization or restore execution."""
import hashlib
import json

from scripts import skogssikt_documented_storage_register as base
from scripts import skogssikt_recovery_priority as priority

MAX_MATRIX_BYTES = 16384
MATRIX_PIN = "bb53a41a52e32bb3585b34b87fe7cf8d58bf03a61ab9f35d532bacd26b8514f1"
SOURCE_PINS = {"SKOGSSIKT_GD9_5A_RECOVERY_PRIORITY_20261227":"553b71301fb80c2733ad2e8795baee2bf19bddc9","SKOGSSIKT_GD9_5B_SYNTHETIC_RECOVERY_20261227":"1dd7a9ae040609c48388ada26e8ba6664a7e2744","SKOGSSIKT_GD9_4C_DOCUMENTED_STORAGE_EXTENSION_20261227":"232101dc74b34ceb460454c280e976f2589fa1d8","GOOGLE_DRIVE_GD9_3B_CONNECTOR_CONTROL_REVIEW_20261227":"cde0bcf2940b87281afa2ba7d73ae49a8889519f","SKOGSSIKT_STORAGE_ROLE_AND_CUSTODY_PLAN_20261227":"8247f8d0e390d1a8b506ef774bd8babe0a87f56c","STORAGE_INVENTORY":"79768a75ed36ba0a8ef1fe9088ff311fd8cbc0b9"}
GATES = ("exact_source_destination_scope", "authenticated_anchor_and_manifest", "atomic_version_identity", "complete_history_verified", "independent_failure_and_admin_domain", "retention_and_immutability", "freshness_and_replay_defense", "least_privilege", "create_only_isolated_destination", "independent_readback_and_original_parity", "hard_resource_limits", "no_retry_fallback_cleanup", "rights_privacy_purpose", "cost_cap_and_capacity", "independent_review", "single_use_owner_disposition",)
ROUTE_SCOPES = {"private_pc":"owner_local_offline","onedrive":"owner_manual_archive","google_drive":"synthetic_workspace_only","azure":"source_specific_existing_resources","github":"documented_code_and_source_history","cross_environment":"possible_future_route_not_selected"}
ROUTE_EVIDENCE = {"private_pc":["historical_owner_local_qa","synthetic_create_only_readback","owner_device_current_unknown"],"onedrive":["documented_source_specific_originals","historical_nvr_usb_restore","historical_owner_zip_readback","historical_connector_403"],"google_drive":["five_tiny_synthetic_roundtrips","historical_nvr_drive_copy","connector_create_contract_partial","connector_hard_controls_unresolved"],"azure":["historical_police_scoped_restore","historical_national_analysis_match","historical_versioning_soft_delete"],"github":["historical_national_git_restore","historical_ruleset_metadata","independent_repo_backup_unknown"],"cross_environment":["no_generic_current_transfer_route","synthetic_logical_domain_union_not_independence"]}


def _require(condition):
    if not condition:
        raise ValueError("invalid_gate_register")


def _keys(obj, keys):
    _require(type(obj) is dict and set(obj) == set(keys))


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result)
        result[key] = value
    return result


def _bad_constant(_):
    raise ValueError("invalid_gate_register")


def _validate(matrix):
    _keys(matrix, ("schema_version", "scope", "status", "coverage", "proposal_sha256",
                   "source_doc_blobs", "gates", "routes"))
    _require(type(matrix["schema_version"]) is int and matrix["schema_version"] == 1)
    _require(matrix["scope"] == "gd9_5c_documentary_recovery_gate_review"
             and matrix["status"] == "review_only" and matrix["coverage"] == "partial")
    _require(matrix["proposal_sha256"] == priority.PLAN_PIN and matrix["source_doc_blobs"] == SOURCE_PINS)
    _require(matrix["gates"] == list(GATES))
    rows = matrix["routes"]
    _require(type(rows) is list and len(rows) == len(ROUTE_SCOPES))
    for route, row in zip(ROUTE_SCOPES, rows):
        _keys(row, ("route", "scope", "historical_evidence", "current_gates", "decision",
                    "operation_allowed", "owner_approval", "actual_rpo", "actual_rto",
                    "current_availability", "independent_backup"))
        _require(row["route"] == route and row["scope"] == ROUTE_SCOPES[route])
        _require(row["historical_evidence"] == ROUTE_EVIDENCE[route])
        _keys(row["current_gates"], GATES)
        for key in GATES:
            expected = "not_granted" if key == "single_use_owner_disposition" else "unknown"
            _require(row["current_gates"][key] == expected)
        _require(row["decision"] == "HOLD" and row["operation_allowed"] is False
                 and row["owner_approval"] is False)
        _require(all(row[k] == "unknown" for k in ("actual_rpo", "actual_rto",
                                                  "current_availability", "independent_backup")))


def inspect_recovery_gates(base_raw, extension_raw, proposal_raw, matrix_raw):
    """Fixed documentary quadruple. Status only; no real control attest or authority."""
    result = dict.fromkeys(base.AUTHORITY, False)
    result.update(decision="HOLD", classification="invalid_gate_quadruple", coverage="unknown",
                  route_count=None, gate_count_per_route=None, unresolved_total=None,
                  current_gate_pass_count=None, owner_approval=False, operation_allowed=False,
                  actual_rpo="unknown", actual_rto="unknown", independent_backup="unknown",
                  current_availability="unknown", routes=[])
    prior = priority.inspect_recovery_proposal(base_raw, extension_raw, proposal_raw)
    if prior["classification"] != "documentary_recovery_proposal_for_review":
        return result
    if type(matrix_raw) is not bytes or not 0 < len(matrix_raw) <= MAX_MATRIX_BYTES:
        return result
    try:
        matrix = json.loads(matrix_raw.decode("utf-8"), object_pairs_hook=_pairs,
                            parse_constant=_bad_constant)
        _validate(matrix)
        if hashlib.sha256(matrix_raw).hexdigest() != MATRIX_PIN:
            return result
    except (ValueError, TypeError, RecursionError, OverflowError):
        return result
    rows = matrix["routes"]
    result.update(classification="documentary_recovery_gate_review", coverage="partial",
                  route_count=len(rows), gate_count_per_route=len(GATES),
                  unresolved_total=len(rows) * len(GATES), current_gate_pass_count=0,
                  routes=[{"route": row["route"], "scope": row["scope"], "decision": "HOLD",
                           "unknown_count": sum(v == "unknown" for v in row["current_gates"].values()),
                           "not_granted_count": sum(v == "not_granted" for v in row["current_gates"].values()),
                           "historical_evidence": list(row["historical_evidence"]),
                           "owner_approval": False, "operation_allowed": False}
                          for row in rows])
    return result
