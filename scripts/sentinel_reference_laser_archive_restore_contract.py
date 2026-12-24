"""Pure synthetic full-generation archive recovery/readback contract.

No files, storage client, paths, data transfer, credentials or writes. A
caller-provided pinned manifest digest and invented before/after observations
only establish fixture consistency, not authenticity or actual custody.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_archive_restore_contract"}')
    raise SystemExit(2)

import hashlib
import json

from . import sentinel_reference_laser_private_archive_contract as archive
from . import sentinel_reference_laser_ftps_inventory_contract as inventory

ROW_KEYS = {"generation", "name", "declared_bytes", "sha256"}
OBS_KEYS = {"name", "archive", "recovered", "read_attempts", "create_attempts",
            "readback_attempts", "create_only_observed"}
CAPACITY_KEYS = {"local_free_bytes", "local_reserve_bytes", "read_budget_bytes"}
MAX_ROWS = archive.MAX_PRIOR + archive.MAX_FILES


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def _manifest_pin(fixture):
    archive._plan(fixture)
    return _digest({"scope": fixture["scope"], "generation": fixture["generation"],
                    "entries": sorted(fixture["entries"], key=lambda r: r["name"]),
                    "synthetic_only": True})


def _rows(rows):
    if type(rows) is not list or len(rows) > MAX_ROWS:
        archive._stop("restore_inventory_budget")
    result = {}
    folded = set()
    for row in rows:
        if not archive._exact_dict(row, ROW_KEYS):
            archive._stop("restore_inventory_shape")
        generation = archive._generation(row["generation"])
        canonical_name = inventory._safe_name(row["name"])
        key = (generation, row["name"])
        if (generation, canonical_name) in folded:
            archive._stop("restore_inventory_duplicate")
        folded.add((generation, canonical_name))
        result[key] = (archive._integer(row["declared_bytes"], 1,
                                       inventory.MAX_FILE_BYTES, "restore_inventory_size"),
                       archive._digest(row["sha256"]))
    return result


def _canonical(rows):
    return [{"generation": key[0], "name": key[1],
             "declared_bytes": value[0], "sha256": value[1]}
            for key, value in sorted(rows.items())]


def _report(reason, receipt=None):
    return {**archive._report(reason),
            "decision": "HOLD", "synthetic_restore_verified": receipt is not None,
            "synthetic_restore_receipt": receipt,
            "actual_readback_verified": False, "actual_recovery_verified": False,
            "actual_prior_generation_preserved": False,
            "actual_storage_write_authorized": False,
            "actual_restore_authorized": False, "actual_delete_authorized": False,
            "owner_approval_consumed": False, "network_requests": 0}


def rehearse_restore(fixture, pinned_manifest_sha256, recovery_generation,
                     archive_before, archive_after, working_before, working_after,
                     observations, capacity, *, inventories_complete):
    """Compare a full selected source generation against independent observations.

    Archive snapshots must be identical and include all prior names. Working
    snapshot may add exactly one new generation. Verify archive and recovered
    byte observations against the original pinned manifest, not against each
    other alone. Prior unrelated entries' metadata continuity is NOT their
    physical byte verification. No mutable input is modified or returned.
    """
    try:
        if inventories_complete is not True:
            archive._stop("restore_inventory_incomplete")
        archive._digest(pinned_manifest_sha256)
        if _manifest_pin(fixture) != pinned_manifest_sha256:
            archive._stop("restore_manifest_pin_mismatch")
        source = fixture["generation"]
        destination = archive._generation(recovery_generation)
        if source == destination:
            archive._stop("restore_generation_collision")
        archived, after = _rows(archive_before), _rows(archive_after)
        working, restored = _rows(working_before), _rows(working_after)
        if archived != after:
            archive._stop("restore_archive_changed")
        if any(key[0] == destination for key in (*archived, *working)):
            archive._stop("restore_generation_collision")
        entries = {row["name"]: (row["declared_bytes"], row["sha256"])
                   for row in fixture["entries"]}
        expected = {(source, name): value for name, value in entries.items()}
        if {key: value for key, value in archived.items() if key[0] == source} != expected:
            archive._stop("restore_source_inventory_mismatch")
        if any((row["generation"], row["name"]) not in archived for row in fixture["prior"]):
            archive._stop("restore_prior_generation_missing")
        new_rows = {(destination, name): value for name, value in entries.items()}
        if restored != {**working, **new_rows}:
            archive._stop("restore_working_inventory_mismatch")
        total = sum(v[0] for v in entries.values())
        if 2 * total > archive.MAX_COPY_FIXTURE_BYTES:
            archive._stop("restore_fixture_byte_budget")
        if not archive._exact_dict(capacity, CAPACITY_KEYS):
            archive._stop("restore_capacity_shape")
        cap = {key: archive._integer(value, 0, archive.MAX_CAPACITY, "restore_capacity_value")
               for key, value in capacity.items()}
        if total > cap["read_budget_bytes"]:
            archive._stop("restore_read_budget")
        # Existing archive and working copies are untouched; independently
        # reserve coexistence for one new staging and one recovery copy.
        if 2 * total + cap["local_reserve_bytes"] > cap["local_free_bytes"]:
            archive._stop("restore_local_capacity")
        if type(observations) is not list or len(observations) != len(entries):
            archive._stop("restore_observation_shape")
        seen = set()
        for row in observations:
            if not archive._exact_dict(row, OBS_KEYS):
                archive._stop("restore_observation_shape")
            name = row["name"]
            if type(name) is not str or name not in entries or name in seen:
                archive._stop("restore_observation_identity")
            seen.add(name)
            if row["create_only_observed"] is not True:
                archive._stop("restore_create_only_unverified")
            for key in ("read_attempts", "create_attempts", "readback_attempts"):
                archive._integer(row[key], 1, 1, "restore_attempt_count")
            length, sha = entries[name]
            for key in ("archive", "recovered"):
                raw = row[key]
                if type(raw) is not bytes or len(raw) != length:
                    archive._stop("restore_size_mismatch")
                if hashlib.sha256(raw).hexdigest() != sha:
                    archive._stop("restore_digest_mismatch")
        summary = {"version": "fixture-restore-v1",
                   "manifest_sha256": pinned_manifest_sha256,
                   "source_generation": source, "recovery_generation": destination,
                   "archive_inventory_sha256": _digest(_canonical(archived)),
                   "working_before_sha256": _digest(_canonical(working)),
                   "working_after_sha256": _digest(_canonical(restored)),
                   "files": len(entries), "read_bytes": total,
                   "additional_local_bytes": 2 * total,
                   "local_reserve_bytes": cap["local_reserve_bytes"]}
        return _report("synthetic_restore_verified",
                       {"files": len(entries), "read_bytes": total,
                        "additional_local_bytes": 2 * total,
                        "archive_snapshot_unchanged": True, "receipt_sha256": _digest(summary)})
    except inventory.Stop as exc:
        return _report(exc.args[0])
