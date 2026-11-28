#!/usr/bin/env python3
"""Read-only diagnostics for OBJECTIDs that failed in a nationwide harvest scan.

The tool rechecks explicitly supplied IDs using GeoJSON and ArcGIS JSON, in both
GET and POST form, and compares small neighbour controls. It never writes
snapshots, manifests, archive files, customer data, or alerts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from typing import Any

import requests

LAYER = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
    "Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0"
)
QUERY_URL = LAYER + "/query"
TIMEOUT = (20, 120)
USER_AGENT = "Skogskoll-PM023-Missing-ID-Diagnostics/1.0"


def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def request_json(
    session: requests.Session,
    object_id: int,
    response_format: str,
    method: str,
) -> tuple[dict[str, Any], int]:
    params = {
        "objectIds": str(object_id),
        "outFields": "*",
        "returnGeometry": "true",
        "returnTrueCurves": "false",
        "outSR": "4326",
        "f": response_format,
    }
    if method == "POST":
        response = session.post(QUERY_URL, data=params, timeout=TIMEOUT)
    elif method == "GET":
        response = session.get(QUERY_URL, params=params, timeout=TIMEOUT)
    else:
        raise ValueError(f"Unsupported method: {method}")
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError("ArcGIS returned a non-object JSON response")
    if payload.get("error"):
        raise RuntimeError("ArcGIS error: " + json.dumps(payload["error"], ensure_ascii=False))
    return payload, response.status_code


def response_summary(payload: dict[str, Any], requested_id: int) -> dict[str, Any]:
    features = payload.get("features")
    if not isinstance(features, list):
        return {
            "feature_list_present": False,
            "returned_count": None,
            "matching_id_count": 0,
            "returned_ids": [],
            "exceeded_transfer_limit": payload.get("exceededTransferLimit"),
            "error": "missing_or_invalid_feature_list",
        }
    returned_ids: list[str] = []
    for feature in features:
        if not isinstance(feature, dict):
            returned_ids.append("<malformed>")
            continue
        properties = feature.get("properties") or feature.get("attributes") or {}
        value = feature.get("id")
        if value in (None, ""):
            value = properties.get("OBJECTID")
        returned_ids.append(str(value) if value not in (None, "") else "<missing>")
    return {
        "feature_list_present": True,
        "returned_count": len(features),
        "matching_id_count": returned_ids.count(str(requested_id)),
        "returned_ids": returned_ids[:10],
        "exceeded_transfer_limit": payload.get("exceededTransferLimit", False),
        "error": None,
    }


def read_inventory(session: requests.Session) -> tuple[int | None, str | None]:
    response = session.get(
        QUERY_URL,
        params={"where": "1=1", "returnIdsOnly": "true", "returnGeometry": "false", "f": "json"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or data.get("error"):
        raise RuntimeError("Unable to read ArcGIS ID inventory")
    values = data.get("objectIds")
    if not isinstance(values, list):
        raise RuntimeError("ArcGIS returned no objectIds list")
    ids = sorted(int(value) for value in values)
    if len(ids) != len(set(ids)):
        raise RuntimeError("ArcGIS returned duplicate IDs")
    return len(ids), canonical_hash(ids)


def run(ids: list[int], neighbours: list[int]) -> dict[str, Any]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    try:
        before = read_inventory(session)
        checked = sorted(set(ids) | set(neighbours))
        observations: list[dict[str, Any]] = []
        for oid in checked:
            requested = oid in ids
            for fmt in ("geojson", "json"):
                for method in ("POST", "GET"):
                    try:
                        payload, status_code = request_json(session, oid, fmt, method)
                        summary = response_summary(payload, oid)
                        observations.append({
                            "object_id": oid,
                            "requested_failure_id": requested,
                            "format": fmt,
                            "method": method,
                            "http_status": status_code,
                            **summary,
                        })
                    except Exception as exc:
                        observations.append({
                            "object_id": oid,
                            "requested_failure_id": requested,
                            "format": fmt,
                            "method": method,
                            "http_status": None,
                            "feature_list_present": False,
                            "returned_count": None,
                            "matching_id_count": 0,
                            "returned_ids": [],
                            "exceeded_transfer_limit": None,
                            "error": f"{type(exc).__name__}: {exc}",
                        })
        after = read_inventory(session)
        return {
            "schema_version": 1,
            "status": "complete" if before == after else "source_inventory_changed",
            "mode": "read_only_missing_feature_id_diagnostics",
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "layer_url": LAYER,
            "source_inventory": {
                "id_count_before": before[0],
                "id_sha256_before": before[1],
                "id_count_after": after[0],
                "id_sha256_after": after[1],
                "stable": before == after,
            },
            "method": "single OBJECTID request using GET and POST, GeoJSON and ArcGIS JSON",
            "failure_id_count": len(ids),
            "neighbour_control_count": len(neighbours),
            "request_count": len(observations),
            "observations": observations,
            "safety": {
                "source_reads_only": True,
                "snapshots_written": False,
                "manifest_written": False,
                "archive_changed": False,
                "customer_data_written": False,
                "alerts_published": False,
            },
        }
    finally:
        session.close()


def parse_ids(value: str) -> list[int]:
    try:
        result = sorted({int(item.strip()) for item in value.split(",") if item.strip()})
    except ValueError as exc:
        raise argparse.ArgumentTypeError("IDs must be comma-separated integers") from exc
    if not result:
        raise argparse.ArgumentTypeError("At least one ID is required")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", required=True, type=parse_ids, help="Comma-separated IDs reported missing")
    parser.add_argument(
        "--neighbours",
        type=parse_ids,
        default=[],
        help="Optional nearby control IDs (comma-separated)",
    )
    args = parser.parse_args()
    report = run(args.ids, args.neighbours)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] != "complete":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
