"""Pure synthetic sample archive manifest and capacity contract.

No paths, files, cloud API, credentials, hydrating, extraction or data transfer.
Capacity and copy observations are fabricated inputs, never live evidence.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"archive_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import datetime as dt
import hashlib
import json
import re
from . import sentinel_reference_laser_ftps_inventory_contract as inventory

MAX_FILES = 32
MAX_PRIOR = 256
MAX_CAPACITY = 1 << 50
MAX_COPY_FIXTURE_BYTES = 65536
GENERATION = re.compile(r"fixture-[a-z0-9][a-z0-9-]{0,47}", re.ASCII)
DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", re.ASCII)
CAPACITY_KEYS = {"local_free_bytes", "cloud_free_bytes", "local_reserve_bytes",
                 "cloud_reserve_bytes", "transfer_budget_bytes"}
ENTRY_KEYS = {"name", "declared_bytes", "sha256", "retrieved_utc",
              "remote_modified_utc", "scan_date", "scan_date_source"}
COPY_KEYS = {"name", "staged", "archive", "working", "archive_local_available",
             "working_local_available", "sync_complete"}


def _stop(reason):
    raise inventory.Stop(reason)


def _report(reason, plan=None, manifest_digest=None):
    return {**inventory._report(reason), "synthetic_only": True,
            "synthetic_capacity_plan": plan, "synthetic_manifest_sha256": manifest_digest,
            "actual_capacity_verified": False, "actual_copy_verified": False,
            "actual_archive_verified": False, "hydration_authorized": False,
            "overwrite_authorized": False, "extraction_authorized": False}


def _exact_dict(value, keys):
    return type(value) is dict and value.keys() == keys


def _integer(value, low, high, reason):
    if type(value) is not int or not low <= value <= high:
        _stop(reason)
    return value


def _generation(value):
    if type(value) is not str or GENERATION.fullmatch(value) is None:
        _stop("generation_invalid")
    return value


def _utc(value):
    if type(value) is not str or TIME.fullmatch(value) is None:
        _stop("timestamp_invalid")
    try:
        # Distinct retrieval / remote modification observations, not scan dates.
        dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        _stop("timestamp_invalid")


def _digest(value):
    if type(value) is not str or DIGEST.fullmatch(value) is None:
        _stop("digest_invalid")
    return value


def _plan(fixture):
    if not _exact_dict(fixture, {"scope", "generation", "entries", "prior",
                                 "capacity", "synthetic_only", "prior_complete"}):
        _stop("manifest_shape")
    if fixture["synthetic_only"] is not True or fixture["scope"] != "fixture-small-sample" or type(fixture["scope"]) is not str:
        _stop("sample_scope")
    if fixture["prior_complete"] is not True:
        _stop("prior_incomplete")
    generation = _generation(fixture["generation"])
    entries, prior = fixture["entries"], fixture["prior"]
    if type(entries) is not list or not 1 <= len(entries) <= MAX_FILES:
        _stop("sample_file_budget")
    if type(prior) is not list or len(prior) > MAX_PRIOR:
        _stop("prior_budget")
    seen_prior = set()
    for row in prior:
        if not _exact_dict(row, {"generation", "name"}):
            _stop("prior_shape")
        key = (_generation(row["generation"]), inventory._safe_name(row["name"]))
        if key in seen_prior:
            _stop("prior_duplicate")
        seen_prior.add(key)
        # Entire generation is create-only, even for a different file.
        if key[0] == generation:
            _stop("existing_generation")
    seen = set()
    total = 0
    for row in entries:
        if not _exact_dict(row, ENTRY_KEYS):
            _stop("entry_shape")
        name = inventory._safe_name(row["name"])
        if name in seen:
            _stop("duplicate_name")
        seen.add(name)
        total += _integer(row["declared_bytes"], 1, inventory.MAX_FILE_BYTES,
                          "declared_size")
        if total > inventory.MAX_TOTAL_BYTES:
            _stop("declared_total_budget")
        _digest(row["sha256"])
        _utc(row["retrieved_utc"])
        if row["remote_modified_utc"] is not None:
            _utc(row["remote_modified_utc"])
        # Unknown acquisition date is preserved; no modification-date fallback.
        if row["scan_date"] is not None or row["scan_date_source"] != "unverified" or type(row["scan_date_source"]) is not str:
            _stop("scan_date_unverified")
    cap = fixture["capacity"]
    if not _exact_dict(cap, CAPACITY_KEYS):
        _stop("capacity_shape")
    values = {k: _integer(v, 0, MAX_CAPACITY, "capacity_value") for k,v in cap.items()}
    if total > values["transfer_budget_bytes"]:
        _stop("transfer_budget")
    # Conservative coexistence of staging, locally pinned sync copy and
    # separate verified working copy; no dedup or extraction savings assumed.
    local_need, cloud_need = 3 * total, total
    if local_need + values["local_reserve_bytes"] > values["local_free_bytes"]:
        _stop("local_capacity")
    if cloud_need + values["cloud_reserve_bytes"] > values["cloud_free_bytes"]:
        _stop("cloud_capacity")
    return {"sample_files": len(entries), "declared_transfer_bytes": total,
            "local_original_copy_bytes": local_need, "cloud_original_bytes": cloud_need,
            "local_reserve_bytes": values["local_reserve_bytes"],
            "cloud_reserve_bytes": values["cloud_reserve_bytes"]}


def plan_synthetic(fixture):
    try:
        return _report("synthetic_capacity_plan_complete", _plan(fixture))
    except inventory.Stop as exc:
        return _report(exc.args[0])


def verify_synthetic_copies(fixture, observations):
    """Match three artificial byte copies; never access a path or cloud state."""
    try:
        plan = _plan(fixture)
        if plan["local_original_copy_bytes"] > MAX_COPY_FIXTURE_BYTES:
            _stop("copy_fixture_byte_budget")
        if type(observations) is not list or len(observations) != len(fixture["entries"]):
            _stop("copy_observation_shape")
        entries = {row["name"]: row for row in fixture["entries"]}
        seen = set()
        for row in observations:
            if not _exact_dict(row, COPY_KEYS):
                _stop("copy_observation_shape")
            name = row["name"]
            if type(name) is not str or name not in entries or name in seen:
                _stop("copy_identity")
            seen.add(name)
            if row["archive_local_available"] is not True or row["working_local_available"] is not True:
                _stop("copy_not_local")
            if row["sync_complete"] is not True:
                _stop("sync_unverified")
            entry = entries[name]
            for field in ("staged", "archive", "working"):
                raw = row[field]
                if type(raw) is not bytes or len(raw) != entry["declared_bytes"]:
                    _stop("copy_size_mismatch")
                if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                    _stop("copy_digest_mismatch")
        # Canonical digest binds synthetic generation, scope and exact rows;
        # capacity/observations are not an original content identity.
        manifest = {"scope": fixture["scope"], "generation": fixture["generation"],
                    "entries": sorted(fixture["entries"], key=lambda r: r["name"]),
                    "synthetic_only": True}
        raw = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        return _report("synthetic_manifest_verified", plan, hashlib.sha256(raw).hexdigest())
    except inventory.Stop as exc:
        return _report(exc.args[0])
