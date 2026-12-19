"""Offline screening of a bounded owner-reported root capacity receipt.

No file, network, clock, account or OS access. Receipt shape validation is not
independent evidence of execution, target identity, current free bytes or quota.
Coarse historical local screening is deliberately separate from exact manifest
capacity planning and may never authorize an actual sample.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"capacity_receipt_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

from . import sentinel_reference_laser_archive_capacity_owner_candidate as owner
from . import sentinel_reference_laser_archive_capacity_readonly_rehearsal as quota


def _report(reason, floor=None, ceiling=None, screen=None, cloud_floor=None):
    return {"status":"blocked","reason":reason,
            "owner_reported_root_floor_gib":floor,
            "hypothetical_local_original_ceiling_gib":ceiling,
            "hypothetical_local_screen_passed":screen,
            "owner_reported_cloud_floor_gib":cloud_floor,
            "independent_host_execution_verified":False,
            "actual_current_capacity_verified":False,
            "actual_target_volume_verified":False,
            "actual_cloud_quota_verified":False,
            "capacity_plan_authorized":False,"download_authorized":False,
            "storage_write_authorized":False,"retry_authorized":False,
            "network_requests":0,"source_files_opened":0}


def classify_root_receipt(receipt, exit_code):
    """Recognize the exact positive receipt only; all other reports remain held."""
    if type(exit_code) is not int or exit_code != 2:
        return _report("unexpected_exit_code")
    if type(receipt) is not dict:
        return _report("receipt_shape")
    floor=receipt.get("available_floor_gib")
    if not owner._floor_ok(floor):
        return _report("positive_root_receipt_required")
    if not owner._exact(receipt,owner._report("root_capacity_observed",True,1,floor)):
        return _report("receipt_mismatch")
    return _report("owner_reported_root_capacity_consistent",floor=floor)


def screen_hypothetical_local(receipt, exit_code, reserve_gib, original_gib):
    """Apply three-copy envelope to the historical lower bound; no live plan."""
    checked=classify_root_receipt(receipt,exit_code)
    if checked["reason"]!="owner_reported_root_capacity_consistent":
        return checked
    if not all(type(v) is int and 1 <= v <= owner.MAX_GIB for v in (reserve_gib,original_gib)):
        return _report("hypothetical_budget_invalid")
    floor=checked["owner_reported_root_floor_gib"]
    ceiling=max(0,(floor-reserve_gib)//3)
    return _report("hypothetical_local_screen_complete",floor=floor,
                   ceiling=ceiling,screen=original_gib<=ceiling)


CLOUD_KEYS={"private_account_selected","display_kind","quota_state",
            "total_bytes","used_bytes","remaining_bytes"}


def classify_manual_quota_report(report):
    """Accept only exact-byte owner transcriptions, not rounded dashboard units."""
    if type(report) is not dict or set(report)!=CLOUD_KEYS:
        return _report("quota_report_shape")
    # Reuse the pure display validator strictly as a shape/arithmetic check.
    # This never represents the supplied values as an independent observation.
    checked=quota.rehearse_manual_quota_display({**report,"synthetic_only":True})
    if checked["reason"]!="synthetic_manual_quota_display_complete":
        return _report(checked["reason"])
    return _report("owner_reported_quota_display_consistent",
                   cloud_floor=checked["synthetic_cloud_remaining_floor_gib"])
