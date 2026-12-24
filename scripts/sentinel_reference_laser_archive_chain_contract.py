"""Pure synthetic retained selection/target/archive/restore chain.

Existing contracts use invented byte observations. Replay binds their
identities; no storage or provider client, actual transfer, or authorization.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_archive_chain_contract"}')
    raise SystemExit(2)

import hashlib
import json

from . import sentinel_reference_laser_archive_selection_contract as selection
from . import sentinel_reference_laser_archive_target_contract as route
from . import sentinel_reference_laser_archive_restore_contract as restore
from . import sentinel_reference_laser_private_archive_contract as archive
from . import sentinel_reference_laser_ftps_inventory_contract as inventory

RECOVERY_KEYS = {"generation", "archive_before", "archive_after", "working_before",
                 "working_after", "observations", "capacity", "inventories_complete"}


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=True).encode("ascii")).hexdigest()


def _report(reason, retained=None, recovered=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_only": True,
            "synthetic_retained_receipt": retained, "synthetic_chain_receipt": recovered,
            "actual_selection_verified": False, "actual_archive_verified": False,
            "actual_recovery_verified": False, "actual_target_capacity_verified": False,
            "actual_storage_write_authorized": False, "actual_download_authorized": False,
            "actual_restore_authorized": False, "owner_approval_consumed": False,
            "network_requests": 0, "storage_writes": 0}


def _retained(transcript, selected_pin, fixture, copies, plan, manifest, local, target):
    checked = selection.verify_synthetic_binding(transcript, selected_pin, fixture, copies)
    if checked["reason"] != "synthetic_archive_binding_complete":
        raise inventory.Stop(checked["reason"])
    # The existing route envelope has a fixed fixture generation and size-only
    # manifest. Require that generation, and bind both digests separately.
    if fixture["generation"] != route.PLAN["generation"]:
        raise inventory.Stop("chain_route_generation_mismatch")
    sizes = [row["declared_bytes"] for row in sorted(fixture["entries"],
                                                   key=lambda row: row["name"])]
    routed = route.rehearse_target(plan, manifest, sizes, local, target)
    if routed["reason"] != "synthetic_private_archive_envelope":
        raise inventory.Stop("chain_private_target_required")
    cap = fixture["capacity"]
    if local != {"free_bytes": cap["local_free_bytes"],
                 "reserve_bytes": cap["local_reserve_bytes"],
                 "transfer_budget_bytes": cap["transfer_budget_bytes"]}:
        raise inventory.Stop("chain_local_capacity_mismatch")
    kind = target["kind"]
    ceiling = "exact_quota_free_bytes" if kind == "onedrive" else "allocation_ceiling_bytes"
    # Both are invented capacity envelopes; Azure ceiling is NOT measured free space.
    if (target[ceiling] != cap["cloud_free_bytes"]
            or target["cloud_reserve_bytes"] != cap["cloud_reserve_bytes"]):
        raise inventory.Stop("chain_cloud_capacity_mismatch")
    pin = checked["synthetic_manifest_sha256"]
    retained = _digest({"version": "fixture-retained-archive-v1",
                        "generation": fixture["generation"],
                        "selection_sha256": selected_pin,
                        "archive_manifest_sha256": pin,
                        "archive_binding_sha256": checked["synthetic_binding_sha256"],
                        "route_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
                        "local": local, "target": target,
                        "route_envelope": routed["synthetic_envelope"]})
    return retained, pin, kind


def retain_synthetic(transcript, selected_pin, fixture, copies, plan, manifest, local, target):
    """Issue a synthetic digest-only retained receipt, not a storage operation."""
    try:
        retained, _, _ = _retained(transcript, selected_pin, fixture, copies,
                                   plan, manifest, local, target)
        return _report("synthetic_archive_retained", retained)
    except inventory.Stop as exc:
        return _report(exc.args[0])


def recover_synthetic(retained_pin, transcript, selected_pin, fixture, copies,
                      plan, manifest, local, target, recovery):
    """Replay the retained fixture before recovery; no input is mutated."""
    try:
        archive._digest(retained_pin)
        retained, pin, kind = _retained(transcript, selected_pin, fixture, copies,
                                        plan, manifest, local, target)
        if retained != retained_pin:
            raise inventory.Stop("chain_retained_receipt_mismatch")
        if not archive._exact_dict(recovery, RECOVERY_KEYS):
            raise inventory.Stop("chain_recovery_shape")
        result = restore.rehearse_restore(
            fixture, pin, recovery["generation"], recovery["archive_before"],
            recovery["archive_after"], recovery["working_before"], recovery["working_after"],
            recovery["observations"], recovery["capacity"],
            inventories_complete=recovery["inventories_complete"])
        if result["reason"] != "synthetic_restore_verified":
            raise inventory.Stop(result["reason"])
        summary = result["synthetic_restore_receipt"]
        chain = _digest({"version": "fixture-archive-chain-v1", "retained_sha256": retained,
                         "restore_sha256": summary["receipt_sha256"], "target_kind": kind})
        return _report("synthetic_archive_chain_verified", retained, {
            "receipt_sha256": chain, "target_kind": kind,
            "files": summary["files"], "read_bytes": summary["read_bytes"],
            "additional_local_bytes": summary["additional_local_bytes"]})
    except inventory.Stop as exc:
        return _report(exc.args[0])
