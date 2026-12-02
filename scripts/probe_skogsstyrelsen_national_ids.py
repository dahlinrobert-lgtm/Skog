#!/usr/bin/env python3
"""Read-only ObjectID census for Skogsstyrelsen harvest and Samråd layers.

This probe stores only aggregate diagnostics (count, min/max and SHA-256),
never feature payloads or source data. It does not create snapshots or events.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

LAYERS = {
    "completed_harvest": "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaUtfordavverkning/MapServer/1/query",
    "samrad_points": "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSamrad/MapServer/0/query",
    "samrad_lines": "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSamrad/MapServer/1/query",
    "samrad_areas": "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSamrad/MapServer/2/query",
}
HEADERS = {"User-Agent": "Skog-PM033-ReadOnly-ID-Probe/1.0"}
TIMEOUT = 90


def normalize_ids(values: Any) -> list[int]:
    if not isinstance(values, list):
        raise RuntimeError("ArcGIS response did not contain an objectIds array")
    normalized: list[int] = []
    for value in values:
        if isinstance(value, bool):
            raise RuntimeError("Boolean value found in objectIds")
        try:
            number = int(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise RuntimeError(f"Invalid ObjectID value: {value!r}") from exc
        if str(number) != str(value):
            raise RuntimeError(f"Non-canonical ObjectID value: {value!r}")
        normalized.append(number)
    return normalized


def summarize_ids(values: Any) -> dict[str, Any]:
    ids = normalize_ids(values)
    unique = sorted(set(ids))
    canonical = json.dumps(unique, separators=(",", ":")).encode("utf-8")
    return {
        "status": "complete" if len(ids) == len(unique) else "failed",
        "count": len(ids),
        "unique_count": len(unique),
        "duplicate_count": len(ids) - len(unique),
        "min_object_id": unique[0] if unique else None,
        "max_object_id": unique[-1] if unique else None,
        "sorted_ids_sha256": hashlib.sha256(canonical).hexdigest(),
    }


def fetch_layer(session: Any, name: str, url: str) -> dict[str, Any]:
    response = session.get(
        url,
        params={
            "where": "1=1",
            "returnIdsOnly": "true",
            "returnGeometry": "false",
            "f": "json",
        },
        timeout=TIMEOUT,
        headers=HEADERS,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError(f"{name}: response was not a JSON object")
    if payload.get("error"):
        raise RuntimeError(f"{name}: ArcGIS error: {payload['error']}")
    if payload.get("exceededTransferLimit"):
        raise RuntimeError(f"{name}: returnIdsOnly reported exceededTransferLimit")
    summary = summarize_ids(payload.get("objectIds"))
    if summary["status"] != "complete":
        raise RuntimeError(f"{name}: duplicate ObjectIDs in source inventory")
    return {"layer": name, "endpoint": url, **summary}


def run_probe(session: Any = None) -> dict[str, Any]:
    client = session or requests.Session()
    results: dict[str, Any] = {}
    failures: dict[str, str] = {}
    for name, url in LAYERS.items():
        try:
            results[name] = fetch_layer(client, name, url)
        except Exception as exc:
            failures[name] = str(exc)
    return {
        "schema_version": 1,
        "probe": "skogsstyrelsen_national_objectid_inventory",
        "read_only": True,
        "captured_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "complete" if not failures and len(results) == len(LAYERS) else "partial",
        "layers": results,
        "failures": failures,
        "notes": [
            "An ObjectID census is not a feature download and does not prove geometry retrieval completeness.",
            "No snapshots, manifests, history events, customer data or alerts are written.",
            "A missing layer result is unknown/failed, never an empty inventory."
        ],
    }


def main() -> int:
    result = run_probe()
    output = Path(os.environ.get("SKOG_ID_PROBE_OUTPUT", "skogsstyrelsen-national-id-probe.json"))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "captured_at": result["captured_at"],
        "layers": {
            name: {key: item[key] for key in ("status", "count", "unique_count", "duplicate_count", "sorted_ids_sha256")}
            for name, item in result["layers"].items()
        },
        "failures": result["failures"],
        "output": str(output),
    }, ensure_ascii=False))
    return 0 if result["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
