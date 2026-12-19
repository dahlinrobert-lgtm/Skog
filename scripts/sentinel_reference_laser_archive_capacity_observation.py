"""Pure fabricated local/cloud capacity observations for a private archive.

No OS, path, filesystem, OneDrive API, credentials, actual clock or network
adapter. Only the existing synthetic one-volume/three-copy plan is supported.
Receipts are fixture consistency checks, not authorization or reserved space.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"capacity_observation_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import datetime as dt
import hashlib
import json
import re
from . import sentinel_reference_laser_private_archive_contract as archive
from . import sentinel_reference_laser_ftps_inventory_contract as inventory

MAX_AGE_SECONDS = 300
MAX_PAIR_SKEW_SECONDS = 30
VOLUME = re.compile(r"fixture-volume-[a-z0-9][a-z0-9-]{0,31}", re.ASCII)
ACCOUNT = re.compile(r"fixture-account-[a-z0-9][a-z0-9-]{0,31}", re.ASCII)
EVIDENCE_KEYS = {"synthetic_only", "generation", "evaluation_utc", "targets", "pairs"}
TARGET_KEYS = {"staging_volume", "archive_volume", "working_volume", "cloud_account"}
LOCAL_KEYS = {"volume", "observed_utc", "fixed_local", "complete", "total_bytes",
              "free_bytes", "caller_available_bytes"}
CLOUD_KEYS = {"account", "observed_utc", "complete", "quota_state",
              "total_bytes", "used_bytes", "remaining_bytes"}


def _stop(reason):
    raise inventory.Stop(reason)


def _shape(value, keys, reason):
    if not archive._exact_dict(value, keys):
        _stop(reason)


def _id(value, pattern, reason):
    if type(value) is not str or pattern.fullmatch(value) is None:
        _stop(reason)
    return value


def _time(value):
    archive._utc(value)
    return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def _bytes(value):
    return archive._integer(value, 0, archive.MAX_CAPACITY, "observation_bytes")


def _report(reason, plan=None, ceiling=None, receipt=None):
    return {**archive._report(reason, plan),
            "synthetic_transfer_ceiling_bytes": ceiling,
            "synthetic_capacity_observation_sha256": receipt,
            "actual_local_capacity_verified": False,
            "actual_cloud_quota_verified": False,
            "actual_capacity_reserved": False,
            "actual_target_identity_verified": False,
            "actual_clock_verified": False,
            "receipt_is_authorization": False}


def _observations(evidence, generation):
    _shape(evidence, EVIDENCE_KEYS, "observation_shape")
    if evidence["synthetic_only"] is not True:
        _stop("observation_not_synthetic")
    if archive._generation(evidence["generation"]) != generation:
        _stop("observation_generation")
    now = _time(evidence["evaluation_utc"])
    targets = evidence["targets"]
    _shape(targets, TARGET_KEYS, "target_shape")
    volumes = [_id(targets[key], VOLUME, "volume_identity")
               for key in ("staging_volume", "archive_volume", "working_volume")]
    if len(set(volumes)) != 1:
        _stop("single_volume_required")
    account = _id(targets["cloud_account"], ACCOUNT, "account_identity")
    pairs = evidence["pairs"]
    if type(pairs) is not list or len(pairs) != 2:
        _stop("observation_pair_count")

    local_min = cloud_min = archive.MAX_CAPACITY
    previous_end = None
    local_total = cloud_total = None
    for pair in pairs:
        _shape(pair, {"local", "cloud"}, "observation_pair_shape")
        local, cloud = pair["local"], pair["cloud"]
        _shape(local, LOCAL_KEYS, "local_observation_shape")
        _shape(cloud, CLOUD_KEYS, "cloud_observation_shape")
        if _id(local["volume"], VOLUME, "volume_identity") != volumes[0]:
            _stop("volume_identity")
        if _id(cloud["account"], ACCOUNT, "account_identity") != account:
            _stop("account_identity")
        if local["fixed_local"] is not True or local["complete"] is not True:
            _stop("local_observation_incomplete")
        if cloud["complete"] is not True:
            _stop("cloud_observation_incomplete")
        if type(cloud["quota_state"]) is not str or cloud["quota_state"] != "normal":
            _stop("cloud_quota_state")
        times = [_time(local["observed_utc"]), _time(cloud["observed_utc"])]
        for stamp in times:
            if not 0 <= (now - stamp).total_seconds() <= MAX_AGE_SECONDS:
                _stop("observation_age")
        if (max(times) - min(times)).total_seconds() > MAX_PAIR_SKEW_SECONDS:
            _stop("observation_skew")
        if previous_end is not None and min(times) <= previous_end:
            _stop("observation_order")
        previous_end = max(times)

        lt, lf, la = (_bytes(local[key]) for key in
                      ("total_bytes", "free_bytes", "caller_available_bytes"))
        ct, cu, cr = (_bytes(cloud[key]) for key in
                      ("total_bytes", "used_bytes", "remaining_bytes"))
        if not 0 <= la <= lf <= lt or lt == 0:
            _stop("local_capacity_inconsistent")
        if ct == 0 or cu > ct or cr > ct - cu:
            _stop("cloud_capacity_inconsistent")
        if local_total is not None and (lt != local_total or ct != cloud_total):
            _stop("capacity_total_changed")
        local_total, cloud_total = lt, ct
        local_min = min(local_min, la)
        cloud_min = min(cloud_min, cr)
    return local_min, cloud_min


def verify_synthetic_capacity(fixture, evidence):
    """Check exact plan inputs against the minima of two fabricated pairs."""
    try:
        # Validate existing manifest and policy first; never override its limits.
        plan = archive._plan(fixture)
        local, cloud = _observations(evidence, fixture["generation"])
        cap = fixture["capacity"]
        if cap["local_free_bytes"] != local or cap["cloud_free_bytes"] != cloud:
            _stop("capacity_observation_mismatch")
        ceiling = min((local - cap["local_reserve_bytes"]) // 3,
                      cloud - cap["cloud_reserve_bytes"],
                      cap["transfer_budget_bytes"], inventory.MAX_TOTAL_BYTES)
        if ceiling < plan["declared_transfer_bytes"]:
            _stop("capacity_ceiling")
        # Digest of complete validated bounded inputs, not an actual observation
        # certificate. The observation order is intentionally meaningful.
        canonical = {"version": "fixture-capacity-observation-v1",
                     "fixture": fixture, "evidence": evidence}
        raw = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        receipt = hashlib.sha256(raw.encode("ascii")).hexdigest()
        return _report("synthetic_capacity_observation_complete", plan, ceiling, receipt)
    except inventory.Stop as exc:
        return _report(exc.args[0])
