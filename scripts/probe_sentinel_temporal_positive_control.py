#!/usr/bin/env python3
"""Read-only bounded CDSE STAC temporal search controls, no satellite assets.

Historical sample 6 comes from the existing verified completed-harvest archive;
it is NOT a planned notification. No search result is classified as absence
of imagery, no change, or evidence of harvest.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import requests

from scripts.probe_cdse_stac_search import API_BASE
from scripts.probe_sentinel_item_search_retries import build_target_queries
from scripts.probe_sentinel_geographic_size_series import (
    _lookup_known_item, _probe, _time_interval,
)
from scripts.probe_sentinel_transport_contract import (
    COLLECTION, _PacedSession, _catalogue_preflight,
)

SEARCH_LIMIT = 7
REFERENCE_LIMIT = 50
CONTROL_WINDOW_2024 = "2024-06-01T00:00:00Z/2024-06-30T23:59:59Z"


def _safety(attempted=0):
    return {
        "metadata_only": True, "item_search_requests_attempted": attempted,
        "item_search_requests_max": SEARCH_LIMIT,
        "asset_requests": 0, "raster_downloads": 0, "quicklook_requests": 0,
        "pagination_requests": 0, "redirects_followed": 0,
        "request_bodies_persisted": False, "response_bodies_persisted": False,
        "event_geometries_persisted": False, "event_ids_persisted": False,
        "item_ids_persisted": False, "asset_links_persisted": False,
        "archive_modified": False, "azure_writes": 0, "customer_publication": False,
    }


def _index_reference(path: Path):
    index = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(index, dict):
        raise ValueError("scene index must be an object")
    item_id = next((
        key for key, meta in index.items()
        if isinstance(key, str) and key
        and isinstance(meta, dict) and meta.get("collection") == COLLECTION
        and isinstance(meta.get("acquired_at"), str)
    ), None)
    if not item_id:
        raise ValueError("no known Sentinel-2 L2A reference in scene index")
    return item_id


def _validate_historical(source):
    if not isinstance(source, dict) or source.get("collections") != [COLLECTION]:
        raise ValueError("Sentinel-2 L2A source required")
    interval = source.get("datetime")
    if not isinstance(interval, str) or interval.count("/") != 1:
        raise ValueError("bounded historical interval required")
    if "intersects" not in source or any(key in source for key in ("ids", "bbox", "filter")):
        raise ValueError("historical polygon source is required")
    return interval


def _query(interval, limit):
    return {"collections": [COLLECTION], "datetime": interval, "limit": limit,
            "fields": {"exclude": ["assets", "links"]}}


def run_temporal_control(source, scene_index_path: Path, session=None, *,
                         api_base=API_BASE, pace=True):
    historical = _validate_historical(source)
    item_id = _index_reference(scene_index_path)
    client = session or requests.Session()
    if pace:
        client = _PacedSession(client)
    catalogue = _catalogue_preflight(client, api_base.rstrip("/"))
    links = catalogue.pop("_search_links")
    catalogue.pop("_landing", None)
    catalogue.pop("_landing_url", None)
    endpoints = {
        method: next((row["_url"] for row in links if row["method"] == method), None)
        for method in ("GET", "POST")
    }
    if not all(endpoints.values()):
        raise RuntimeError("GET and POST advertised STAC Search methods are required")

    lookup, known = _lookup_known_item(client, endpoints["GET"], item_id)
    if known is None:
        return {
            "schema_version": 1, "status": "positive_reference_unavailable",
            "sample_semantics": "completed_harvest_reference_not_planned_notification",
            "catalogue": catalogue, "reference_lookup": lookup, "comparison": [],
            "safety": _safety(1),
        }

    # Same collection, identical fields and no geographic filters for all three
    # windows. Known-item ID is used only to validate the positive control in
    # memory; it is deliberately not included in the geographic-free search.
    cases = (
        ("historical_sample_window", _query(historical, 1)),
        ("june_2024_control_window", _query(CONTROL_WINDOW_2024, 1)),
        ("known_scene_acquisition_window", _query(
            _time_interval(known["acquired_at"]), REFERENCE_LIMIT)),
    )
    rows = []
    for label, query in cases:
        probes = []
        for method in ("GET", "POST"):
            check = label == "known_scene_acquisition_window"
            probes.append(_probe(
                client, method, endpoints[method], query, label,
                expected_item_id=item_id if check else None,
                expected_item_geometry=known["geometry"] if check else None,
                expected_item_datetime=known["acquired_at"] if check else None,
            ))
        rows.append({"variant": label, "get": probes[0], "post": probes[1]})

    statuses = [
        row[method].get("positive_control_status") for row in rows
        if row["variant"] == "known_scene_acquisition_window"
        for method in ("get", "post")
    ]
    reference_status = (
        "matched" if statuses == ["matched", "matched"]
        else "inconclusive_or_failed"
    )
    return {
        "schema_version": 1, "status": "complete",
        "sample_semantics": "completed_harvest_reference_not_planned_notification",
        "catalogue": catalogue,
        "reference_lookup": lookup,
        "temporal_positive_control_status": reference_status,
        "comparison": rows,
        "interpretation": "complete means seven attempts recorded; zero features is not no imagery or no change",
        "safety": _safety(SEARCH_LIMIT),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--scene-index", type=Path, default=Path("data/scene_index.json"))
    parser.add_argument("--sample-index", type=int, default=6)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        queries = build_target_queries(args.data_dir, (args.sample_index,))
        report = run_temporal_control(queries[0], args.scene_index)
        code = 0 if report["status"] == "complete" else 2
    except Exception as exc:
        report = {
            "schema_version": 1, "status": "failed_closed",
            "error_type": type(exc).__name__, "comparison": [],
            "safety": _safety(),
        }
        code = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "safety": report["safety"]}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
