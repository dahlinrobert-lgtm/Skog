#!/usr/bin/env python3
"""Read-only bounded batch diagnostic for Skogsstyrelsen completed-harvest polygons.

The probe inventories ObjectIDs, selects a deterministic bounded sample, retrieves
features twice through POST objectIds batches, and verifies exact reconciliation.
It never writes source features, snapshots, manifests, history, or customer alerts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any

import requests

LAYER = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
    "Geodataportal/GeodataportalVisaUtfordavverkning/MapServer/1"
)
QUERY_URL = LAYER + "/query"
TIMEOUT = (20, 120)
USER_AGENT = "Skog-PM033-Completed-Harvest-Batch-Probe/1.0"
MAX_SAMPLE_SIZE = 1000
MAX_BATCH_SIZE = 100


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def request_json(
    session: Any, params: dict[str, Any], *, post: bool = False,
    retries: int = 3, sleep=time.sleep,
) -> dict[str, Any]:
    last_error = None
    for attempt in range(retries):
        try:
            if post:
                response = session.post(QUERY_URL, data=params, timeout=TIMEOUT)
            else:
                response = session.get(QUERY_URL, params=params, timeout=TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise RuntimeError("ArcGIS returned a non-object JSON response")
            if payload.get("error"):
                raise RuntimeError("ArcGIS error: " + json.dumps(payload["error"], ensure_ascii=False))
            return payload
        except Exception as exc:
            last_error = exc
            if attempt + 1 < retries:
                sleep(min(2 ** attempt, 8))
    raise RuntimeError(f"ArcGIS request failed after {retries} attempts: {last_error}") from last_error


def read_inventory(session: Any) -> list[int]:
    payload = request_json(session, {
        "where": "1=1", "returnIdsOnly": "true",
        "returnGeometry": "false", "f": "json",
    })
    raw = payload.get("objectIds")
    if not isinstance(raw, list) or not raw:
        raise RuntimeError("ArcGIS did not return a non-empty ObjectID inventory")
    ids = []
    for value in raw:
        if isinstance(value, bool):
            raise RuntimeError("Boolean ObjectID in inventory")
        try:
            oid = int(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise RuntimeError(f"Invalid ObjectID in inventory: {value!r}") from exc
        if str(oid) != str(value):
            raise RuntimeError(f"Non-canonical ObjectID in inventory: {value!r}")
        ids.append(oid)
    if len(ids) != len(set(ids)):
        raise RuntimeError("Duplicate ObjectIDs in source inventory")
    return sorted(ids)


def deterministic_sample(ids: list[int], sample_size: int) -> list[int]:
    if not ids:
        raise RuntimeError("Cannot sample an empty ObjectID inventory")
    if not 1 <= sample_size <= MAX_SAMPLE_SIZE:
        raise ValueError(f"sample_size must be between 1 and {MAX_SAMPLE_SIZE}")
    if sample_size >= len(ids):
        return list(ids)
    if sample_size == 1:
        return [ids[len(ids) // 2]]
    positions = [round(i * (len(ids) - 1) / (sample_size - 1)) for i in range(sample_size)]
    selected = [ids[position] for position in positions]
    if len(selected) != len(set(selected)):
        raise RuntimeError("Deterministic sample contains duplicate IDs")
    return selected


def validate_feature(feature: Any, oid_field: str) -> tuple[int, str]:
    if not isinstance(feature, dict):
        raise RuntimeError("Malformed feature object")
    attrs = feature.get("attributes")
    if not isinstance(attrs, dict):
        raise RuntimeError("Feature has no attributes object")
    raw_oid = attrs.get(oid_field)
    if raw_oid is None:
        raise RuntimeError(f"Feature is missing ObjectID field {oid_field}")
    try:
        oid = int(raw_oid)
    except (TypeError, ValueError, OverflowError) as exc:
        raise RuntimeError(f"Feature has invalid ObjectID: {raw_oid!r}") from exc
    geometry = feature.get("geometry")
    if not isinstance(geometry, dict):
        raise RuntimeError(f"Feature {oid} has no geometry object")
    rings = geometry.get("rings")
    if not isinstance(rings, list) or not rings:
        raise RuntimeError(f"Feature {oid} has no polygon rings")
    if not any(isinstance(ring, list) and len(ring) >= 4 for ring in rings):
        raise RuntimeError(f"Feature {oid} has no usable polygon ring")
    digest = sha256_json({"attributes": attrs, "geometry": geometry})
    return oid, digest


def fetch_sample(
    session: Any, ids: list[int], oid_field: str, batch_size: int,
    delay: float = 0, sleep=time.sleep,
) -> dict[str, Any]:
    if not 1 <= batch_size <= MAX_BATCH_SIZE:
        raise ValueError(f"batch_size must be between 1 and {MAX_BATCH_SIZE}")
    feature_hashes: dict[int, str] = {}
    batch_reports = []
    for offset in range(0, len(ids), batch_size):
        requested = ids[offset:offset + batch_size]
        payload = request_json(session, {
            "objectIds": ",".join(str(value) for value in requested),
            "outFields": "*", "returnGeometry": "true",
            "returnZ": "false", "returnM": "false",
            "outSR": "3006", "f": "json",
        }, post=True)
        if payload.get("exceededTransferLimit") is True:
            raise RuntimeError(f"Batch {offset // batch_size + 1} exceeded transfer limit")
        features = payload.get("features")
        if not isinstance(features, list):
            raise RuntimeError(f"Batch {offset // batch_size + 1} returned no feature array")
        returned = []
        for feature in features:
            oid, digest = validate_feature(feature, oid_field)
            returned.append(oid)
            if oid in feature_hashes:
                raise RuntimeError(f"Duplicate returned ObjectID {oid}")
            feature_hashes[oid] = digest
        if len(returned) != len(set(returned)):
            raise RuntimeError("Duplicate ObjectID within batch")
        missing = sorted(set(requested) - set(returned))
        unexpected = sorted(set(returned) - set(requested))
        if missing or unexpected or len(returned) != len(requested):
            raise RuntimeError(
                f"Batch {offset // batch_size + 1} ID mismatch: "
                f"missing={missing[:10]}, unexpected={unexpected[:10]}, "
                f"requested={len(requested)}, returned={len(returned)}"
            )
        batch_reports.append({
            "batch_number": len(batch_reports) + 1,
            "requested_count": len(requested),
            "returned_count": len(returned),
            "requested_ids_sha256": sha256_json(sorted(requested)),
            "returned_ids_sha256": sha256_json(sorted(returned)),
            "status": "complete",
        })
        if delay:
            sleep(delay)
    if set(feature_hashes) != set(ids):
        raise RuntimeError("Final sample reconciliation failed")
    ordered_hashes = {str(oid): feature_hashes[oid] for oid in sorted(feature_hashes)}
    return {
        "batch_count": len(batch_reports),
        "feature_count": len(feature_hashes),
        "feature_payload_sha256": sha256_json(ordered_hashes),
        "batches": batch_reports,
    }


def run_probe(
    sample_size: int = 100, batch_size: int = 25, delay: float = 0.1,
    session: Any = None, sleep=time.sleep,
) -> dict[str, Any]:
    if not 1 <= sample_size <= MAX_SAMPLE_SIZE:
        raise ValueError(f"sample_size must be between 1 and {MAX_SAMPLE_SIZE}")
    if not 1 <= batch_size <= MAX_BATCH_SIZE:
        raise ValueError(f"batch_size must be between 1 and {MAX_BATCH_SIZE}")
    if not 0 <= delay <= 10:
        raise ValueError("delay must be between 0 and 10 seconds")
    own_session = session is None
    client = session or requests.Session()
    if hasattr(client, "headers"):
        client.headers.update({"User-Agent": USER_AGENT})
    try:
        # The completed-harvest service has previously returned HTTP 400 for
        # the layer-root ?f=pjson metadata request. Query metadata through the
        # established /query endpoint instead; request only one lightweight
        # record and keep all feature processing read-only.
        metadata = request_json(client, {
            "where": "1=0", "returnIdsOnly": "true",
            "returnGeometry": "false", "f": "json",
        }, post=False)
        oid_field = metadata.get("objectIdField") or metadata.get("objectIdFieldName")
        if not isinstance(oid_field, str) or not oid_field:
            raise RuntimeError("Layer metadata has no objectIdField")
        if metadata.get("geometryType") != "esriGeometryPolygon":
            raise RuntimeError(f"Unexpected geometry type: {metadata.get('geometryType')!r}")
        # Some ArcGIS query responses omit layer fields/type metadata.
        # Validate the OID name against the inventory and actual feature data;
        # geometry type is still enforced per returned feature below.
        ids_before = read_inventory(client)
        selected = deterministic_sample(ids_before, sample_size)
        first = fetch_sample(client, selected, oid_field, batch_size, delay, sleep)
        second = fetch_sample(client, selected, oid_field, batch_size, delay, sleep)
        ids_after = read_inventory(client)
        checks = {
            "inventory_stable": ids_before == ids_after,
            "sample_is_unique": len(selected) == len(set(selected)),
            "first_pass_complete": first["feature_count"] == len(selected),
            "second_pass_complete": second["feature_count"] == len(selected),
            "two_feature_passes_identical": (
                first["feature_payload_sha256"] == second["feature_payload_sha256"]
            ),
        }
        return {
            "schema_version": 1,
            "probe": "skogsstyrelsen_completed_harvest_bounded_batch",
            "mode": "read_only_diagnostic",
            "status": "complete" if all(checks.values()) else "inconsistent",
            "checked_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source": QUERY_URL,
            "layer_metadata": {
                "name": metadata.get("name"),
                "object_id_field": oid_field,
                "geometry_type": metadata.get("geometryType", "validated_per_feature"),
                "max_record_count": metadata.get("maxRecordCount"),
                "current_version": metadata.get("currentVersion"),
                "spatial_reference": 3006,
            },
            "inventory": {
                "count_before": len(ids_before),
                "count_after": len(ids_after),
                "ids_sha256_before": sha256_json(ids_before),
                "ids_sha256_after": sha256_json(ids_after),
            },
            "sample": {
                "strategy": "evenly_spaced_sorted_objectids_including_endpoints",
                "requested_size": sample_size,
                "actual_size": len(selected),
                "batch_size": batch_size,
                "first_pass": first,
                "second_pass": second,
            },
            "checks": checks,
            "interpretation": [
                "A complete result validates only the bounded sample, not a national feature download.",
                "Any request, schema, geometry, transfer-limit or reconciliation failure aborts the probe.",
                "No source features, snapshots, manifests, history, customer data or alerts are written.",
            ],
        }
    finally:
        if own_session and hasattr(client, "close"):
            client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-size", type=int, default=100)
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--delay", type=float, default=0.1)
    args = parser.parse_args()
    report = run_probe(args.sample_size, args.batch_size, args.delay)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
