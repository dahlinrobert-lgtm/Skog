#!/usr/bin/env python3
"""Bounded read-only staging benchmark for completed-harvest features.

Source features are written only to a caller-supplied temporary staging directory.
The report contains counts, byte metrics and hashes, never feature payloads.
Nothing is published to the production archive or latest pointer.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

# Support both invocation modes:
# - python scripts/benchmark_completed_harvest_staging.py (scripts/ on sys.path)
# - import scripts.benchmark_completed_harvest_staging from tests (repo root on sys.path)
try:
    from .probe_skogsstyrelsen_completed_batches import (
        LAYER, QUERY_URL, USER_AGENT, canonical_bytes,
        read_inventory, request_json, sha256_json, validate_feature,
    )
except ImportError:
    from probe_skogsstyrelsen_completed_batches import (
        LAYER, QUERY_URL, USER_AGENT, canonical_bytes, deterministic_sample,
        read_inventory, request_json, sha256_json, validate_feature,
    )

MAX_SAMPLE_SIZE = 10000
MAX_BATCH_SIZE = 100
PARTITION_VERSION = "completed-harvest-staging-v1"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(json.dumps(
        value, ensure_ascii=False, sort_keys=True, indent=2,
    ).encode("utf-8") + b"\n")
    temporary.replace(path)


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"Invalid JSON object in {path.name}")
    return value


def build_fingerprint(
    ids: list[int], oid_field: str, sample_size: int, batch_size: int,
) -> dict[str, Any]:
    inventory_hash = sha256_json(ids)
    # This benchmark has its own 10k ceiling. Do not call the shared batch-probe
    # sampler, whose intentionally smaller diagnostic ceiling remains 1k.
    ordered_ids = sorted(ids)
    if sample_size < 1 or sample_size > len(ordered_ids):
        raise ValueError("sample_size must be between 1 and the inventory size")
    if sample_size == len(ordered_ids):
        selected = ordered_ids
    elif sample_size == 1:
        selected = [ordered_ids[len(ordered_ids) // 2]]
    else:
        last = len(ordered_ids) - 1
        selected = [
            ordered_ids[(index * last) // (sample_size - 1)]
            for index in range(sample_size)
        ]
    components = {
        "source_layer": LAYER,
        "query_endpoint": QUERY_URL,
        "object_id_field": oid_field,
        "inventory_sha256": inventory_hash,
        "sample_ids_sha256": sha256_json(selected),
        "sample_size": len(selected),
        "batch_size": batch_size,
        "out_fields": "*",
        "return_geometry": True,
        "output_spatial_reference": 3006,
        "partition_version": PARTITION_VERSION,
    }
    return {
        "sha256": sha256_json(components),
        "components": components,
        "selected_ids": selected,
    }


def _read_staged_batch(path: Path, expected_ids: list[int], oid_field: str) -> dict[str, Any]:
    try:
        compressed = path.read_bytes()
        raw = gzip.decompress(compressed)
    except (OSError, EOFError) as exc:
        raise RuntimeError(f"Cannot read staged batch {path.name}: {exc}") from exc
    rows = []
    returned = []
    attribute_bytes = 0
    geometry_bytes = 0
    for line in raw.splitlines():
        if not line:
            continue
        feature = json.loads(line)
        oid, _ = validate_feature(feature, oid_field)
        attrs = feature.get("attributes") or {}
        geometry = feature.get("geometry")
        returned.append(oid)
        rows.append(feature)
        attribute_bytes += len(canonical_bytes(attrs))
        geometry_bytes += len(canonical_bytes(geometry))
    if returned != expected_ids:
        raise RuntimeError(f"Staged batch {path.name} has an ID mismatch")
    return {
        "feature_count": len(rows),
        "compressed_bytes": len(compressed),
        "uncompressed_bytes": len(raw),
        "compressed_sha256": sha256_bytes(compressed),
        "payload_sha256": sha256_bytes(raw),
        "attribute_bytes": attribute_bytes,
        "geometry_bytes": geometry_bytes,
        "ids_sha256": sha256_json(returned),
    }


def stage_one_batch(
    session: Any, requested_ids: list[int], oid_field: str, batch_path: Path,
    delay: float,
) -> dict[str, Any]:
    payload = request_json(session, {
        "objectIds": ",".join(str(value) for value in requested_ids),
        "outFields": "*", "returnGeometry": "true",
        "returnZ": "false", "returnM": "false",
        "outSR": "3006", "f": "json",
    }, post=True)
    if payload.get("exceededTransferLimit") is True:
        raise RuntimeError("Staging batch exceeded the ArcGIS transfer limit")
    features = payload.get("features")
    if not isinstance(features, list):
        raise RuntimeError("Staging batch returned no feature array")
    by_id: dict[int, dict[str, Any]] = {}
    for feature in features:
        oid, _ = validate_feature(feature, oid_field)
        if oid in by_id:
            raise RuntimeError(f"Duplicate ObjectID {oid} in staging batch")
        by_id[oid] = feature
    if set(by_id) != set(requested_ids) or len(features) != len(requested_ids):
        missing = sorted(set(requested_ids) - set(by_id))
        unexpected = sorted(set(by_id) - set(requested_ids))
        raise RuntimeError(f"Staging batch ID mismatch: missing={missing[:10]}, unexpected={unexpected[:10]}")
    raw = b"".join(canonical_bytes(by_id[oid]) + b"\n" for oid in requested_ids)
    compressed = gzip.compress(raw, mtime=0)
    batch_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = batch_path.with_suffix(batch_path.suffix + ".tmp")
    temporary.write_bytes(compressed)
    temporary.replace(batch_path)
    return _read_staged_batch(batch_path, requested_ids, oid_field)


def run_benchmark(
    staging_root: str | Path, run_id: str, sample_size: int = 1000,
    batch_size: int = 100, delay: float = 0.1, session: Any = None,
    sleep=None,
) -> dict[str, Any]:
    import time

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", run_id):
        raise ValueError("run_id must contain only letters, numbers, dot, underscore or hyphen")
    if not 1 <= sample_size <= MAX_SAMPLE_SIZE:
        raise ValueError(f"sample_size must be between 1 and {MAX_SAMPLE_SIZE}")
    if not 1 <= batch_size <= MAX_BATCH_SIZE:
        raise ValueError(f"batch_size must be between 1 and {MAX_BATCH_SIZE}")
    if not 0 <= delay <= 10:
        raise ValueError("delay must be between 0 and 10 seconds")
    pause = sleep or time.sleep
    own_session = session is None
    client = session or requests.Session()
    if hasattr(client, "headers"):
        client.headers.update({"User-Agent": USER_AGENT})
    repository_root = Path(__file__).resolve().parents[1]
    staging_root_path = Path(staging_root).resolve()
    if staging_root_path == repository_root or repository_root in staging_root_path.parents:
        raise ValueError("staging_root must be outside the repository to prevent accidental source-data commits")
    run_dir = staging_root_path / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = run_dir / "checkpoint.json"
    try:
        metadata = request_json(client, {
            "where": "1=0", "returnIdsOnly": "true",
            "returnGeometry": "false", "f": "json",
        })
        oid_field = metadata.get("objectIdField") or metadata.get("objectIdFieldName")
        if not isinstance(oid_field, str) or not oid_field:
            raise RuntimeError("Layer query metadata has no ObjectID field")
        ids_before = read_inventory(client)
        fingerprint = build_fingerprint(ids_before, oid_field, sample_size, batch_size)
        selected = fingerprint.pop("selected_ids")
        if checkpoint_path.exists():
            checkpoint = read_json(checkpoint_path)
            if checkpoint.get("fingerprint_sha256") != fingerprint["sha256"]:
                raise RuntimeError("Checkpoint fingerprint mismatch; refusing unsafe resume")
            if checkpoint.get("run_id") != run_id:
                raise RuntimeError("Checkpoint run_id mismatch")
        else:
            checkpoint = {
                "schema_version": 1,
                "run_id": run_id,
                "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "fingerprint_sha256": fingerprint["sha256"],
                "fingerprint_components": fingerprint["components"],
                "sample_count": len(selected),
                "batch_size": batch_size,
                "completed_batches": {},
                "status": "staging",
            }
            atomic_json(checkpoint_path, checkpoint)

        reports = []
        batch_count = (len(selected) + batch_size - 1) // batch_size
        for index, offset in enumerate(range(0, len(selected), batch_size), start=1):
            requested = selected[offset:offset + batch_size]
            key = str(index)
            filename = f"batch-{index:05d}.jsonl.gz"
            batch_path = run_dir / filename
            recorded = checkpoint["completed_batches"].get(key)
            if recorded:
                actual = _read_staged_batch(batch_path, requested, oid_field)
                if actual["compressed_sha256"] != recorded.get("compressed_sha256"):
                    raise RuntimeError(f"Staged batch checksum mismatch: {filename}")
                metrics = actual
            else:
                if batch_path.exists():
                    raise RuntimeError(f"Untracked staging file exists: {filename}")
                metrics = stage_one_batch(client, requested, oid_field, batch_path, delay)
                checkpoint["completed_batches"][key] = {
                    "filename": filename,
                    **metrics,
                }
                atomic_json(checkpoint_path, checkpoint)
                if delay:
                    pause(delay)
            reports.append({
                "batch_number": index,
                "requested_count": len(requested),
                "status": "complete",
                **metrics,
            })

        ids_after = read_inventory(client)
        stable = ids_before == ids_after
        complete_batches = len(checkpoint["completed_batches"]) == batch_count
        status = "complete" if stable and complete_batches else "inconsistent"
        checkpoint["status"] = "staged_complete" if status == "complete" else "inconsistent"
        checkpoint["inventory_after_sha256"] = sha256_json(ids_after)
        atomic_json(checkpoint_path, checkpoint)
        totals = {
            field: sum(row[field] for row in reports)
            for field in ("compressed_bytes", "uncompressed_bytes", "attribute_bytes", "geometry_bytes", "feature_count")
        }
        report = {
            "schema_version": 1,
            "benchmark": "skogsstyrelsen_completed_harvest_temporary_staging",
            "mode": "read_only_bounded_staging",
            "status": status,
            "run_id": run_id,
            "checked_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source_layer": LAYER,
            "staging_retention": "temporary_only; feature payloads are not uploaded as workflow artifacts",
            "sample": {
                "strategy": "evenly_spaced_sorted_objectids_including_endpoints",
                "requested_count": sample_size,
                "actual_count": len(selected),
                "batch_size": batch_size,
                "batch_count": batch_count,
            },
            "inventory": {
                "count_before": len(ids_before),
                "count_after": len(ids_after),
                "sha256_before": sha256_json(ids_before),
                "sha256_after": sha256_json(ids_after),
                "stable": stable,
            },
            "fingerprint_sha256": fingerprint["sha256"],
            "totals": totals,
            "compression_ratio": round(totals["compressed_bytes"] / totals["uncompressed_bytes"], 6) if totals["uncompressed_bytes"] else None,
            "batches": reports,
            "interpretation": [
                "The staged sample is bounded and does not represent a complete national feature archive.",
                "Feature payloads remain in the temporary staging directory and are not uploaded.",
                "No production snapshot, manifest, latest pointer, history, customer data or alerts are written.",
                "A complete benchmark status certifies only this sample and its stable before/after inventory.",
            ],
        }
        return report
    finally:
        if own_session and hasattr(client, "close"):
            client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging-root", required=True, help="Temporary directory outside the repository")
    parser.add_argument("--run-id", required=True, help="Stable ID; reuse it only to resume the same run")
    parser.add_argument("--sample-size", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--delay", type=float, default=0.1)
    parser.add_argument("--report", default="completed-harvest-staging-benchmark.json")
    args = parser.parse_args()
    report = run_benchmark(
        args.staging_root, args.run_id, args.sample_size,
        args.batch_size, args.delay,
    )
    Path(args.report).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
