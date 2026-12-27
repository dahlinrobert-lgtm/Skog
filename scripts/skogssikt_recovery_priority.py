"""Inert GD9.5a documentary recovery proposal, never a recovery controller."""
import hashlib
import json

from scripts import skogssikt_documented_storage_register as base
from scripts import skogssikt_documented_storage_extension as extension

MAX_PLAN_BYTES = 16384
PLAN_PIN = "f9dbfd72e0c4f973ef53234e9f7a82561b3943fd534b065bb2747cdcee13476e"
PRIORITY_PROFILES = {
    "P1": (24, (48, 72), ("admitted_history",)),
    "P2": (168, (168,), ("versioned_reference", "analysis_outputs")),
    "HOLD": (None, (None,), ("not_qualified",)),
    "TEST_ONLY": (None, (None,), ("synthetic_only",)),
}
REVIEW_CODES = ("keep_synthetic_only","review_existing_restore_receipt","review_rights_and_exact_scope","verify_archive_and_rebuild_inputs","verify_backup_scope_and_freshness","verify_chain_and_independent_copy","verify_history_custody","verify_original_and_index_separately","verify_pilot_versions","verify_versioned_original","verify_zip_and_rest_scope_separately",)
RESTORE_SCOPES = {"national-harvest": "git_five_snapshots",
                  "nvr": "usb_20261113_restore",
                  "police-events-raw-archive": "azure_restore_20261111"}


def _require(condition):
    if not condition:
        raise ValueError("invalid_recovery_proposal")


def _keys(obj, keys):
    _require(type(obj) is dict and set(obj) == set(keys))


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result)
        result[key] = value
    return result


def _bad_constant(_):
    raise ValueError("invalid_recovery_proposal")


def _validate(plan, prior):
    _keys(plan, ("schema_version", "scope", "status", "coverage", "register_pins", "rows"))
    _require(type(plan["schema_version"]) is int and plan["schema_version"] == 1)
    _require(plan["scope"] == "gd9_5a_documentary_recovery_proposal"
             and plan["status"] == "proposal_only" and plan["coverage"] == "partial")
    _require(plan["register_pins"] == {"base": base.REGISTER_PIN, "extension": extension.EXTENSION_PIN})
    aliases = prior["current_unknown_aliases"]
    _require(set(prior["historical_scoped_restore_aliases"]) == set(RESTORE_SCOPES))
    rows = plan["rows"]
    _require(type(rows) is list and len(rows) == len(aliases) and len(aliases) == 21)
    for alias, row in zip(aliases, rows):
        _keys(row, ("alias", "priority", "scope", "next_review", "proposed_rpo_hours",
                    "proposed_rto_hours", "historical_restore_scope", "actual_rpo", "actual_rto",
                    "independent_backup", "current_availability", "owner_approval", "operation_allowed"))
        _require(row["alias"] == alias)
        priority = row["priority"]
        _require(type(priority) is str and priority in PRIORITY_PROFILES)
        rpo, rtos, scopes = PRIORITY_PROFILES[priority]
        _require(type(row["scope"]) is str and row["scope"] in scopes)
        _require(type(row["next_review"]) is str and row["next_review"] in REVIEW_CODES)
        _require((priority == "TEST_ONLY") == (alias == "ai-workspace-synthetic"))
        _require((priority == "HOLD") == (alias in ("lm-property", "sentinel-laser", "viltdata-kill-statistics")))
        _require(row["proposed_rpo_hours"] == rpo and type(row["proposed_rpo_hours"]) is type(rpo))
        rto = row["proposed_rto_hours"]
        _require(rto in rtos and type(rto) is type(rtos[0]))
        _require(row["historical_restore_scope"] == RESTORE_SCOPES.get(alias))
        _require(all(row[k] == "unknown" for k in ("actual_rpo", "actual_rto",
                                                   "independent_backup", "current_availability")))
        _require(row["owner_approval"] is False and row["operation_allowed"] is False)


def inspect_recovery_proposal(base_raw, extension_raw, plan_raw):
    """Check exact trio; no I/O, execution, evidence upgrade or actual RPO/RTO."""
    result = dict.fromkeys(base.AUTHORITY, False)
    result.update(decision="HOLD", classification="invalid_proposal_trio",
                  coverage="unknown", priority_counts=None, actual_rpo="unknown",
                  actual_rto="unknown", owner_approval=False, operation_allowed=False)
    prior = extension.inspect_extended_register(base_raw, extension_raw)
    if prior["classification"] != "documentary_register_pair_for_review":
        return result
    if type(plan_raw) is not bytes or not 0 < len(plan_raw) <= MAX_PLAN_BYTES:
        return result
    try:
        plan = json.loads(plan_raw.decode("utf-8"), object_pairs_hook=_pairs,
                          parse_constant=_bad_constant)
        _validate(plan, prior)
        if hashlib.sha256(plan_raw).hexdigest() != PLAN_PIN:
            return result
    except (ValueError, TypeError, RecursionError, OverflowError):
        return result
    counts = dict.fromkeys(PRIORITY_PROFILES, 0)
    for row in plan["rows"]:
        counts[row["priority"]] += 1
    result.update(classification="documentary_recovery_proposal_for_review",
                  coverage="partial", priority_counts=counts)
    return result
