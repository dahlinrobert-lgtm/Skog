"""Pure synthetic routing envelope for a future private raster archive.

Not a storage client, price quote, quota verifier, listing or transfer gate.
No account, path, endpoint, credential, filesystem, network or payment API.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_archive_target_contract"}')
    raise SystemExit(2)

import hashlib
import json
from types import MappingProxyType

def _fixture_manifest(sizes):
    return json.dumps({"scope": "fixture-small-sample", "generation": "fixture-private-generation",
                       "declared_sizes": sizes}, sort_keys=True, separators=(",", ":")).encode("ascii")


MANIFEST = _fixture_manifest([9, 11])
MANIFEST_SHA256 = hashlib.sha256(MANIFEST).hexdigest()
MAX_FILES = 32
MAX_FILE_BYTES = 1 << 40
MAX_TOTAL_BYTES = 1 << 44
MAX_CAPACITY_BYTES = 1 << 50
# Microsoft documents a 250 GB per-file ceiling; use decimal units as a
# conservative design ceiling, not a measured quota or successful upload.
ONEDRIVE_FILE_CEILING = 250_000_000_000
MAX_COST_MINOR = 10_000_000

PLAN = MappingProxyType({
    "synthetic_only": True, "scope": "fixture-small-sample",
    "generation": "fixture-private-generation",
    "manifest_sha256": MANIFEST_SHA256,
    "target_selected_explicitly": True, "fallback": False,
    "stage_outside_sync": True, "create_only": True,
    "independent_readback_required": True, "separate_working_copy": True,
    "preserve_prior_generations": True,
})
TARGETS = MappingProxyType({
    "onedrive": "fixture-private-onedrive",
    "azure_blob": "fixture-separate-private-blob-container",
    "local_only": "fixture-local-hold",
})


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()))


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _report(reason, profile=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_envelope": profile,
            "actual_target_capacity_verified": False, "actual_quota_verified": False,
            "actual_cost_verified": False, "actual_permissions_verified": False,
            "actual_archive_verified": False, "provider_access_authorized": False,
            "cloud_write_authorized": False, "download_authorized": False,
            "upload_authorized": False, "overwrite_authorized": False,
            "hydration_authorized": False}


def rehearse_target(plan, manifest, file_sizes, local, target):
    """Treat both cloud routes as separate explicit intents, never auto-fallback.

    Fixture Azure bytes are an approved *hypothetical allocation ceiling*, not
    the service's free capacity; price estimates likewise are fictional.
    Preserve the existing conservative 3x local coexistence budget for all
    routes pending separate review of an alternative workflow.
    """
    if type(file_sizes) is not list or not 1 <= len(file_sizes) <= MAX_FILES or any(
            not _integer(v, 1, MAX_FILE_BYTES) for v in file_sizes):
        return _report("fixture_file_sizes_rejected")
    expected = _fixture_manifest(file_sizes)
    if type(manifest) is not bytes or manifest != expected or not _exact(
            plan, {**PLAN, "manifest_sha256": hashlib.sha256(expected).hexdigest()}):
        return _report("fixture_manifest_or_plan_rejected")
    total = sum(file_sizes)
    if total > MAX_TOTAL_BYTES or type(local) is not dict or set(local) != {
            "free_bytes", "reserve_bytes", "transfer_budget_bytes"}:
        return _report("fixture_local_shape_rejected")
    if (not _integer(local["free_bytes"], 1, MAX_CAPACITY_BYTES)
            or not _integer(local["reserve_bytes"], 1, MAX_CAPACITY_BYTES)
            or not _integer(local["transfer_budget_bytes"], 1, MAX_CAPACITY_BYTES)):
        return _report("fixture_local_values_rejected")
    if total > local["transfer_budget_bytes"] or 3 * total + local["reserve_bytes"] > local["free_bytes"]:
        return _report("fixture_local_capacity_rejected")
    if type(target) is not dict or type(target.get("kind")) is not str or target["kind"] not in TARGETS:
        return _report("fixture_target_rejected")
    kind = target["kind"]
    common = {"kind": kind, "fixture_target": TARGETS[kind], "private": True,
              "separate_scope": True, "synthetic_only": True}
    if kind == "local_only":
        if not _exact(target, common):
            return _report("fixture_target_rejected")
        return _report("synthetic_local_hold_envelope", {
            "target_kind": kind, "sample_files": len(file_sizes), "source_bytes": total,
            "local_copy_bytes": 3 * total, "cloud_bytes": 0})
    if kind == "onedrive":
        extra = {"exact_quota_free_bytes", "cloud_reserve_bytes"}
    else:
        extra = {"allocation_ceiling_bytes", "cloud_reserve_bytes",
                 "estimated_all_in_minor", "spend_ceiling_minor", "currency",
                 "cost_scope_complete"}
    if set(target) != set(common) | extra or not _exact(
            {key: target[key] for key in common}, common):
        return _report("fixture_target_rejected")
    cap_key = "exact_quota_free_bytes" if kind == "onedrive" else "allocation_ceiling_bytes"
    if (not _integer(target[cap_key], 1, MAX_CAPACITY_BYTES)
            or not _integer(target["cloud_reserve_bytes"], 1, MAX_CAPACITY_BYTES)
            or total + target["cloud_reserve_bytes"] > target[cap_key]):
        return _report("fixture_cloud_capacity_rejected")
    if kind == "onedrive" and max(file_sizes) > ONEDRIVE_FILE_CEILING:
        return _report("fixture_onedrive_file_ceiling")
    if kind == "azure_blob" and (
            type(target["currency"]) is not str or target["currency"] != "SEK"
            or target["cost_scope_complete"] is not True
            or not _integer(target["estimated_all_in_minor"], 1, MAX_COST_MINOR)
            or not _integer(target["spend_ceiling_minor"], 1, MAX_COST_MINOR)
            or target["estimated_all_in_minor"] > target["spend_ceiling_minor"]):
        return _report("fixture_azure_cost_rejected")
    return _report("synthetic_private_archive_envelope", {
        "target_kind": kind, "sample_files": len(file_sizes), "source_bytes": total,
        "local_copy_bytes": 3 * total, "cloud_bytes": total})
