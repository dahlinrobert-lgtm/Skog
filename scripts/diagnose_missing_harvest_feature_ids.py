#!/usr/bin/env python3
"""Read-only diagnostics for OBJECTIDs missing from a nationwide harvest scan.

Checks failed IDs individually through objectIds (GeoJSON and ArcGIS JSON, GET
and POST), checks the whole failed-ID set through an OBJECTID IN query without
geometry, and tests automatically selected neighbouring source IDs as controls.
No archive, snapshot, manifest, customer data, or alert is written.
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
USER_AGENT = "Skogskoll-PM023-Missing-ID-Diagnostics/1.1"


def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def request_params(
    session: requests.Session,
    params: dict[str, str],
    method: str,
) -> tuple[dict[str, Any], int]:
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


def request_json(
    session: requests.Session,
    object_id: int,
    response_format: str,
    method: str,
) -> tuple[dict[str, Any], int]:
    return request_params(
        session,
        {
            "objectIds": str(object_id),
            "outFields": "*",
            "returnGeometry": "true",
            "returnTrueCurves": "false",
            "outSR": "4326",
            "f": response_format,
        },
        method,
    )


def response_summary(payload: dict[str, Any], requested_id: int | None) -> dict[str, Any]:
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
        "matching_id_count": returned_ids.count(str(requested_id)) if requested_id is not None else None,
        "returned_ids": returned_ids[:25],
        "exceeded_transfer_limit": payload.get("exceededTransferLimit", False),
        "error": None,
    }


def read_inventory(session: requests.Session) -> tuple[list[int], str]:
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
    return ids, canonical_hash(ids)


def select_neighbour_controls(inventory_ids: list[int], failed_ids: list[int]) -> list[int]:
    """Select nearest present source IDs immediately outside each failed-ID cluster."""
    available = set(inventory_ids)
    failed = sorted(set(failed_ids))
    clusters: list[list[int]] = []
    for oid in failed:
        if not clusters or oid - clusters[-1][-1] > 100:
            clusters.append([oid])
        else:
            clusters[-1].append(oid)
    controls: set[int] = set()
    for cluster in clusters:
        lower = [oid for oid in inventory_ids if oid < cluster[0]]
        upper = [oid for oid in inventory_ids if oid > cluster[-1]]
        if lower:
            controls.add(lower[-1])
        if upper:
            controls.add(upper[0])
    return sorted(controls - set(failed) & available)


def run(ids: list[int], neighbours: list[int]) -> dict[str, Any]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    try:
        inventory_before, hash_before = read_inventory(session)
        inventory_set = set(inventory_before)
        auto_neighbours = select_neighbour_controls(inventory_before, ids)
        controls = sorted((set(neighbours) | set(auto_neighbours)) - set(ids))
        checked = sorted(set(ids) | set(controls))
        observations: list[dict[str, Any]] = []

        for oid in checked:
            requested = oid in ids
            for fmt in ("geojson", "json"):
                for method in ("POST", "GET"):
                    try:
                        payload, status_code = request_json(session, oid, fmt, method)
                        observations.append({
                            "object_id": oid,
                            "requested_failure_id": requested,
                            "probe": "objectIds_with_geometry",
                            "format": fmt,
                            "method": method,
                            "http_status": status_code,
                            **response_summary(payload, oid),
                        })
                    except Exception as exc:
                        observations.append({
                            "object_id": oid,
                            "requested_failure_id": requested,
                            "probe": "objectIds_with_geometry",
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

        where_results: list[dict[str, Any]] = []
        if ids:
            where_clause = "OBJECTID IN (" + ",".join(str(oid) for oid in sorted(set(ids))) + ")"
            for method in ("POST", "GET"):
                try:
                    payload, status_code = request_params(
                        session,
                        {
                            "where": where_clause,
                            "outFields": "OBJECTID",
                            "returnGeometry": "false",
                            "f": "json",
                        },
                        method,
                    )
                    summary = response_summary(payload, None)
                    returned = {
                        int(value) for value in summary["returned_ids"]
                        if value not in ("<malformed>", "<missing>") and str(value).isdigit()
                    }
                    where_results.append({
                        "probe": "where_objectid_in_without_geometry",
                        "method": method,
                        "http_status": status_code,
                        **summary,
                        "matched_failed_ids": len(returned & set(ids)),
                        "missing_failed_ids": sorted(set(ids) - returned),
                    })
                except Exception as exc:
                    where_results.append({
                        "probe": "where_objectid_in_without_geometry",
                        "method": method,
                        "http_status": None,
                        "error": f"{type(exc).__name__}: {exc}",
                    })

        inventory_after, hash_after = read_inventory(session)
        stable = (len(inventory_before), hash_before) == (len(inventory_after), hash_after)
        return {
            "schema_version": 2,
            "status": "complete" if stable else "source_inventory_changed",
            "mode": "read_only_missing_feature_id_diagnostics",
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "layer_url": LAYER,
            "source_inventory": {
                "id_count_before": len(inventory_before),
                "id_sha256_before": hash_before,
                "id_count_after": len(inventory_after),
                "id_sha256_after": hash_after,
                "stable": stable,
                "failed_ids_present_in_inventory": len(set(ids) & inventory_set),
                "failed_ids_absent_from_inventory": sorted(set(ids) - inventory_set),
                "automatic_neighbour_controls": auto_neighbours,
            },
            "method": (
                "individual objectIds with geometry in GET/POST and GeoJSON/JSON; "
                "batch where OBJECTID IN without geometry in GET/POST; "
                "nearest existing source IDs outside each failed-ID cluster as controls"
            ),
            "failure_id_count": len(set(ids)),
            "neighbour_control_count": len(controls),
            "request_count": len(observations) + len(where_results),
            "observations": observations,
            "where_query_observations": where_results,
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
        help="Optional extra control IDs (comma-separated); nearest valid controls are selected automatically",
    )
    args = parser.parse_args()
    report = run(args.ids, args.neighbours)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] != "complete":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
