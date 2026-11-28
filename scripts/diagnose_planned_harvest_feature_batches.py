#!/usr/bin/env python3
"""Read-only diagnostic for deterministic ArcGIS feature retrieval in OBJECTID batches.

This exercises the same objectIds-based retrieval strategy as scripts/monitor_national.py.
It does not use offset pagination, write source data, create snapshots, or publish alerts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from typing import Any

import requests

LAYER = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
    "Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0"
)
TIMEOUT = (20, 120)
USER_AGENT = "Skogskoll-PM023-Feature-Batch-Diagnostics/1.0"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def request_json(session: requests.Session, params: dict[str, Any], *, post: bool = False) -> dict[str, Any]:
    response = session.post(LAYER + "/query", data=params, timeout=TIMEOUT) if post else session.get(LAYER + "/query", params=params, timeout=TIMEOUT)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError("ArcGIS returned a non-object JSON response")
    if payload.get("error"):
        raise RuntimeError("ArcGIS error: " + json.dumps(payload["error"], ensure_ascii=False))
    return payload


def read_count(session: requests.Session) -> int:
    payload = request_json(session, {"where": "1=1", "returnCountOnly": "true", "f": "json"})
    count = payload.get("count")
    if not isinstance(count, int) or count < 0:
        raise RuntimeError("ArcGIS did not return a valid national count")
    return count


def read_ids(session: requests.Session) -> list[int]:
    payload = request_json(session, {"where": "1=1", "returnIdsOnly": "true", "returnGeometry": "false", "f": "json"})
    raw = payload.get("objectIds")
    if not isinstance(raw, list) or not raw:
        raise RuntimeError("ArcGIS did not return a non-empty objectIds array")
    try:
        ids = [int(value) for value in raw]
    except (TypeError, ValueError) as exc:
        raise RuntimeError("ArcGIS returned a non-integer OBJECTID") from exc
    if len(ids) != len(set(ids)):
        raise RuntimeError("ArcGIS returned duplicate OBJECTIDs")
    return sorted(ids)


def deterministic_sample(ids: list[int], sample_size: int) -> list[int]:
    if sample_size > 1000:
        raise ValueError("sample_size must not exceed 1000")
    if not ids:
        raise RuntimeError("Cannot sample an empty ID inventory")
    if sample_size < 2:
        raise ValueError("sample_size must be at least 2")
    if sample_size >= len(ids):
        return list(ids)
    # Evenly spaced positions include both ends and cover the complete ID range.
    positions = [round(i * (len(ids) - 1) / (sample_size - 1)) for i in range(sample_size)]
    selected = [ids[position] for position in positions]
    if len(selected) != len(set(selected)):
        raise RuntimeError("Deterministic sample unexpectedly contains duplicate IDs")
    return selected


def fetch_sample(session: requests.Session, ids: list[int], batch_size: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if batch_size > 250:
        raise ValueError("batch_size must not exceed 250")
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    features_by_id: dict[int, dict[str, Any]] = {}
    batch_count = math.ceil(len(ids) / batch_size)
    for offset in range(0, len(ids), batch_size):
        batch = ids[offset:offset + batch_size]
        payload = request_json(session, {
            "objectIds": ",".join(str(value) for value in batch),
            "outFields": "*",
            "returnGeometry": "true",
            "returnTrueCurves": "false",
            "outSR": "4326",
            "f": "geojson",
        }, post=True)
        features = payload.get("features")
        if not isinstance(features, list):
            raise RuntimeError(f"Batch {offset // batch_size + 1} returned no feature array")
        if payload.get("exceededTransferLimit") is True:
            raise RuntimeError(f"Batch {offset // batch_size + 1} exceeded the transfer limit")
        batch_ids: list[int] = []
        for feature in features:
            if not isinstance(feature, dict):
                raise RuntimeError("ArcGIS returned a malformed feature")
            properties = feature.get("properties") or {}
            raw_id = feature.get("id", properties.get("OBJECTID"))
            if raw_id is None:
                raise RuntimeError("Feature has no OBJECTID")
            try:
                oid = int(raw_id)
            except (TypeError, ValueError) as exc:
                raise RuntimeError("Feature contains a non-integer OBJECTID") from exc
            batch_ids.append(oid)
            if oid in features_by_id:
                raise RuntimeError(f"Duplicate OBJECTID {oid} across feature batches")
            features_by_id[oid] = feature
        if len(batch_ids) != len(set(batch_ids)):
            raise RuntimeError("Duplicate OBJECTID within a feature batch")
        if set(batch_ids) != set(batch):
            missing = sorted(set(batch) - set(batch_ids))
            unexpected = sorted(set(batch_ids) - set(batch))
            raise RuntimeError(f"Batch ID mismatch: missing={missing[:10]}, unexpected={unexpected[:10]}")
    ordered = [features_by_id[oid] for oid in sorted(features_by_id)]
    if [int(item.get("id", (item.get("properties") or {}).get("OBJECTID"))) for item in ordered] != sorted(ids):
        raise RuntimeError("Returned feature sequence does not reconcile with requested IDs")
    return ordered, {"batch_count": batch_count, "feature_count": len(ordered), "unique_id_count": len(features_by_id)}


def run_diagnostic(sample_size: int = 400, batch_size: int = 100, session: requests.Session | None = None) -> dict[str, Any]:
    if sample_size < 2 or sample_size > 1000:
        raise ValueError("sample_size must be between 2 and 1000")
    if batch_size < 1 or batch_size > 250:
        raise ValueError("batch_size must be between 1 and 250")
    own_session = session is None
    session = session or requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    try:
        metadata_response = session.get(LAYER, params={"f": "pjson"}, timeout=TIMEOUT)
        metadata_response.raise_for_status()
        metadata = metadata_response.json()
        if metadata.get("error"):
            raise RuntimeError("ArcGIS metadata error: " + json.dumps(metadata["error"], ensure_ascii=False))

        count_before = read_count(session)
        ids_before = read_ids(session)
        if count_before != len(ids_before):
            raise RuntimeError(f"Initial count/ID mismatch: count={count_before}, IDs={len(ids_before)}")
        sample_ids = deterministic_sample(ids_before, sample_size)

        first, first_diag = fetch_sample(session, sample_ids, batch_size)
        second, second_diag = fetch_sample(session, sample_ids, batch_size)
        first_hash = sha256_json(first)
        second_hash = sha256_json(second)
        ids_after = read_ids(session)
        count_after = read_count(session)

        checks = {
            "count_matches_id_inventory_before": count_before == len(ids_before),
            "count_matches_id_inventory_after": count_after == len(ids_after),
            "full_id_inventory_stable": ids_before == ids_after,
            "sample_ids_unique": len(sample_ids) == len(set(sample_ids)),
            "first_pass_complete": first_diag["feature_count"] == len(sample_ids),
            "second_pass_complete": second_diag["feature_count"] == len(sample_ids),
            "two_feature_passes_identical": first_hash == second_hash,
        }
        status = "complete" if all(checks.values()) else "inconsistent"
        return {
            "schema_version": 1,
            "status": status,
            "mode": "read_only_deterministic_objectids_feature_batch_diagnostic",
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "layer_url": LAYER,
            "metadata": {
                "currentVersion": metadata.get("currentVersion"),
                "objectIdField": metadata.get("objectIdField"),
                "maxRecordCount": metadata.get("maxRecordCount"),
                "supportsPagination": (metadata.get("advancedQueryCapabilities") or {}).get("supportsPagination"),
                "supportsOrderBy": (metadata.get("advancedQueryCapabilities") or {}).get("supportsOrderBy"),
            },
            "method": {
                "retrieval": "returnIdsOnly inventory followed by POST objectIds feature batches",
                "offset_pagination_used": False,
                "sample_strategy": "evenly spaced sorted OBJECTIDs, including first and last",
                "sample_size_requested": sample_size,
                "sample_size_actual": len(sample_ids),
                "batch_size": batch_size,
                "first_pass": first_diag,
                "second_pass": second_diag,
                "first_pass_sha256": first_hash,
                "second_pass_sha256": second_hash,
            },
            "source_consistency": {
                "count_before": count_before,
                "id_count_before": len(ids_before),
                "count_after": count_after,
                "id_count_after": len(ids_after),
                "id_inventory_sha256_before": sha256_json(ids_before),
                "id_inventory_sha256_after": sha256_json(ids_after),
            },
            "checks": checks,
            "interpretation": [
                "This validates a bounded sample using the same objectIds batch strategy as the national collector.",
                "This does not exercise ArcGIS resultOffset/resultRecordCount offset pagination.",
                "A successful sample is not a new complete national snapshot and does not authorize customer alerts or display.",
                "No source data, snapshots, archive manifests, customer records, or alerts are written.",
            ],
        }
    finally:
        if own_session:
            session.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-size", type=int, default=400)
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    report = run_diagnostic(args.sample_size, args.batch_size)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] != "complete":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
