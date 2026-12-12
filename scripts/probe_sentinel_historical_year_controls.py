#!/usr/bin/env python3
"""Metadata-only historical-year STAC diagnostic; not forest-change detection.

The historical date comes from completed-harvest retrospective sample 6, not
the five planned-harvest notifications. All queries are collection-wide (no
geometry), bounded, and report only sanitized response fingerprints.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from scripts.probe_cdse_stac_search import API_BASE
from scripts.probe_sentinel_item_search_retries import build_target_queries
from scripts.probe_sentinel_geographic_size_series import (
    _lookup_known_item, _probe, _time_interval,
)
from scripts.probe_sentinel_temporal_positive_control import (
    _index_reference, _query, _validate_historical,
    CONTROL_WINDOW_2024, REFERENCE_LIMIT,
)
from scripts.probe_sentinel_transport_contract import (
    COLLECTION, _PacedSession, _catalogue_preflight,
)

SEARCH_BUDGET = 13


def historical_year(interval: str) -> int:
    try:
        start, end = interval.split("/")
        a = datetime.fromisoformat(start.replace("Z", "+00:00"))
        b = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid bounded ISO datetimes") from exc
    if a.tzinfo is None or b.tzinfo is None or not a < b:
        raise ValueError("UTC bounded interval required")
    if a.utcoffset() != timedelta(0) or b.utcoffset() != timedelta(0):
        raise ValueError("UTC timestamps required")
    if a.year < 2015 or b.year > datetime.now(timezone.utc).year:
        raise ValueError("historical window outside catalogue observation period")
    # Approximate event anchor; keep only the year in the persisted report.
    return (a + (b - a) / 2).year


def year_window(year: int) -> str:
    if year < 2015 or year > datetime.now(timezone.utc).year:
        raise ValueError("control year outside supported range")
    return f"{year:04d}-01-01T00:00:00Z/{year:04d}-12-31T23:59:59Z"


def safety(attempted=0):
    return {
        "metadata_only": True, "item_search_requests_attempted": attempted,
        "item_search_requests_max": SEARCH_BUDGET,
        "asset_requests": 0, "raster_downloads": 0, "quicklook_requests": 0,
        "pagination_requests": 0, "redirects_followed": 0,
        "request_bodies_persisted": False, "response_bodies_persisted": False,
        "event_geometries_persisted": False, "event_ids_persisted": False,
        "item_ids_persisted": False, "asset_links_persisted": False,
        "archive_modified": False, "azure_writes": 0, "customer_publication": False,
    }


def run_historical_year_controls(source, scene_index_path: Path, session=None, *,
                                 api_base=API_BASE, pace=True):
    interval = _validate_historical(source)
    year = historical_year(interval)
    if year < 2016 or year >= datetime.now(timezone.utc).year:
        raise ValueError("pre_sentinel2_year_or_missing_adjacent_year_controls")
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
            "historical_anchor_year": year, "reference_lookup": lookup,
            "comparison": [], "safety": safety(1),
        }

    cases = (
        ("historical_original_window", interval, 1),
        ("previous_calendar_year", year_window(year - 1), 1),
        ("anchor_calendar_year", year_window(year), 1),
        ("following_calendar_year", year_window(year + 1), 1),
        ("june_2024_control", CONTROL_WINDOW_2024, 1),
        ("known_acquisition_positive", _time_interval(known["acquired_at"]), REFERENCE_LIMIT),
    )
    rows = []
    for label, window, limit in cases:
        query = _query(window, limit)
        check = label == "known_acquisition_positive"
        row = {
            "variant": label,
            "get": _probe(
                client, "GET", endpoints["GET"], query, label,
                expected_item_id=item_id if check else None,
                expected_item_geometry=known["geometry"] if check else None,
                expected_item_datetime=known["acquired_at"] if check else None,
            ),
            "post": _probe(
                client, "POST", endpoints["POST"], query, label,
                expected_item_id=item_id if check else None,
                expected_item_geometry=known["geometry"] if check else None,
                expected_item_datetime=known["acquired_at"] if check else None,
            ),
        }
        rows.append(row)
    positive = rows[-1]
    matches = all(
        positive[m].get("positive_control_status") == "matched"
        for m in ("get", "post")
    )
    return {
        "schema_version": 1, "status": "complete",
        "sample_semantics": "completed_harvest_reference_not_planned_notification",
        "historical_anchor_year": year,
        "temporal_positive_control_status": "matched" if matches else "inconclusive_or_failed",
        "catalogue": catalogue, "reference_lookup": lookup,
        "comparison": rows,
        "interpretation": "all attempts recorded; empty responses never establish absent scenes or no forest change",
        "safety": safety(SEARCH_BUDGET),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--scene-index", type=Path, default=Path("data/scene_index.json"))
    parser.add_argument("--sample-index", type=int, default=9)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        source = build_target_queries(args.data_dir, (args.sample_index,))[0]
        report = run_historical_year_controls(source, args.scene_index)
        code = 0 if report["status"] == "complete" else 2
    except Exception as exc:
        report = {
            "schema_version": 1, "status": "failed_closed",
            "error_type": type(exc).__name__, "comparison": [], "safety": safety(None),
        }
        code = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "error_type": report.get("error_type"), "safety": report["safety"]}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
