"""Pure, synthetic-testable planning and reconciliation for PM-033 partitions.

This module performs no network, filesystem, staging, archive, or publication I/O.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable


PARTITION_VERSION = "completed-harvest-national-partition-v1"
DEFAULT_MAX_PARTITION_SIZE = 10_000
DEFAULT_BATCH_SIZE = 100


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")


def _sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _validated_ids(values: Iterable[int], label: str) -> list[int]:
    result = list(values)
    if not result:
        raise ValueError(f"{label} must not be empty")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in result):
        raise ValueError(f"{label} must contain integers only")
    if any(value < 0 for value in result):
        raise ValueError(f"{label} must contain non-negative ObjectIDs")
    if len(set(result)) != len(result):
        raise ValueError(f"{label} contains duplicate ObjectIDs")
    return sorted(result)


def build_partition_plan(
    object_ids: Iterable[int],
    *,
    source_layer: str,
    oid_field: str,
    max_partition_size: int = DEFAULT_MAX_PARTITION_SIZE,
    batch_size: int = DEFAULT_BATCH_SIZE,
    partition_version: str = PARTITION_VERSION,
) -> dict[str, Any]:
    """Build a deterministic plan; IDs are sorted and split into bounded slices."""
    ids = _validated_ids(object_ids, "object_ids")
    if not source_layer.strip() or not oid_field.strip():
        raise ValueError("source_layer and oid_field are required")
    if not partition_version.strip():
        raise ValueError("partition_version is required")
    if not 1 <= max_partition_size <= 10_000:
        raise ValueError("max_partition_size must be between 1 and 10000")
    if not 1 <= batch_size <= 100:
        raise ValueError("batch_size must be between 1 and 100")

    inventory_hash = _sha256(ids)
    partitions = []
    for offset in range(0, len(ids), max_partition_size):
        ordinal = len(partitions) + 1
        members = ids[offset:offset + max_partition_size]
        member_hash = _sha256(members)
        partition_id = f"part-{ordinal:04d}-{member_hash[:12]}"
        partitions.append({
            "partition_id": partition_id,
            "ordinal": ordinal,
            "start_index": offset,
            "end_index_exclusive": offset + len(members),
            "first_object_id": members[0],
            "last_object_id": members[-1],
            "expected_count": len(members),
            "object_ids_sha256": member_hash,
            "expected_batch_count": (len(members) + batch_size - 1) // batch_size,
        })

    components = {
        "source_layer": source_layer,
        "oid_field": oid_field,
        "inventory_count": len(ids),
        "inventory_sha256": inventory_hash,
        "max_partition_size": max_partition_size,
        "batch_size": batch_size,
        "partition_version": partition_version,
        "partition_count": len(partitions),
    }
    return {
        "schema_version": 1,
        "plan_fingerprint_sha256": _sha256(components),
        "components": components,
        "partitions": partitions,
    }


def reconcile_partition_ids(
    expected_ids: Iterable[int], returned_ids: Iterable[int],
) -> dict[str, Any]:
    """Return exact set reconciliation; duplicates and any mismatch fail."""
    expected = _validated_ids(expected_ids, "expected_ids")
    returned = list(returned_ids)
    if any(isinstance(value, bool) or not isinstance(value, int) for value in returned):
        raise ValueError("returned_ids must contain integers only")
    if any(value < 0 for value in returned):
        raise ValueError("returned_ids must contain non-negative ObjectIDs")

    seen = set()
    duplicates = []
    for value in returned:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)
    expected_set = set(expected)
    returned_set = set(returned)
    missing = sorted(expected_set - returned_set)
    unexpected = sorted(returned_set - expected_set)
    complete = not duplicates and not missing and not unexpected and len(returned) == len(expected)
    return {
        "status": "complete" if complete else "inconsistent",
        "complete": complete,
        "expected_count": len(expected),
        "returned_count": len(returned),
        "unique_returned_count": len(returned_set),
        "missing_ids": missing,
        "unexpected_ids": unexpected,
        "duplicate_ids": sorted(duplicates),
        "returned_ids_sha256": _sha256(sorted(returned_set)) if returned else None,
    }


def reconcile_run(
    plan: dict[str, Any],
    completed_partitions: dict[str, Iterable[int]],
    inventory_after: Iterable[int],
) -> dict[str, Any]:
    """Validate all partitions and the final inventory; never signals publication."""
    planned = plan.get("partitions")
    components = plan.get("components")
    if not isinstance(planned, list) or not isinstance(components, dict):
        raise ValueError("invalid partition plan")
    known_ids = set()
    partition_results = []
    unknown_partitions = sorted(set(completed_partitions) - {
        row["partition_id"] for row in planned
    })
    for row in planned:
        partition_id = row["partition_id"]
        start = row["start_index"]
        end = row["end_index_exclusive"]
        # The exact expected members are supplied by the caller through the
        # partition ID list only at planning time; derive them from the plan's
        # contiguous ID slices via the explicit membership map below.
        expected = row.get("object_ids")
        if expected is None:
            raise ValueError(
                "partition plan lacks object_ids; use reconcile_run_with_inventory"
            )
        result = reconcile_partition_ids(expected, completed_partitions.get(partition_id, []))
        partition_results.append({"partition_id": partition_id, **result})
        known_ids.update(expected)

    after = _validated_ids(inventory_after, "inventory_after")
    after_hash = _sha256(after)
    before_hash = components.get("inventory_sha256")
    inventory_stable = after_hash == before_hash and len(after) == components.get("inventory_count")
    all_complete = len(partition_results) == len(planned) and all(
        row["complete"] for row in partition_results
    )
    union_complete = known_ids == set(after)
    complete = all_complete and inventory_stable and union_complete and not unknown_partitions
    return {
        "status": "complete" if complete else "partial" if not all_complete else "inconsistent",
        "reconciliation_complete": complete,
        "all_partitions_complete": all_complete,
        "inventory_stable": inventory_stable,
        "partition_union_matches_inventory": union_complete,
        "unknown_partition_ids": unknown_partitions,
        "partition_results": partition_results,
        "inventory_after_count": len(after),
        "inventory_after_sha256": after_hash,
        "publication_performed": False,
        "latest_pointer_changed": False,
    }


def reconcile_run_with_inventory(
    plan: dict[str, Any],
    inventory_before: Iterable[int],
    completed_partitions: dict[str, Iterable[int]],
    inventory_after: Iterable[int],
) -> dict[str, Any]:
    """Reconcile against explicit inventory membership, including partition slices."""
    before = _validated_ids(inventory_before, "inventory_before")
    components = plan.get("components", {})
    if _sha256(before) != components.get("inventory_sha256"):
        raise ValueError("inventory_before does not match plan fingerprint")
    enriched = dict(plan)
    enriched["partitions"] = []
    for row in plan["partitions"]:
        members = before[row["start_index"]:row["end_index_exclusive"]]
        if _sha256(members) != row["object_ids_sha256"] or len(members) != row["expected_count"]:
            raise ValueError("partition membership does not match plan")
        enriched["partitions"].append({**row, "object_ids": members})
    return reconcile_run(enriched, completed_partitions, inventory_after)
