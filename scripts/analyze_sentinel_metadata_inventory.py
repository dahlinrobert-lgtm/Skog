#!/usr/bin/env python3
"""Analyze an existing Sentinel metadata-only pilot report without network access.

The analyzer validates report completeness and summarizes acquisition cadence and
scene-level Sentinel-2 cloud metadata. It never requests STAC, assets or rasters.
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import date, datetime
from pathlib import Path
from typing import Any

EXPECTED_COLLECTIONS = ("sentinel-1-grd", "sentinel-2-l2a")
SAFETY_EXPECTATIONS = {
    "metadata_only": True,
    "asset_requests": 0,
    "raster_downloads": 0,
    "archive_modified": False,
    "azure_writes": 0,
    "customer_publication": False,
}


def _parse_acquisition_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        return datetime.fromisoformat(normalized).date()
    except ValueError:
        return None


def _summarize_collection(collection: str, payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("status") != "complete":
        raise ValueError(f"{collection} inventory is not complete")
    items = payload.get("items")
    if not isinstance(items, list) or payload.get("item_count") != len(items):
        raise ValueError(f"{collection} item_count does not match item list")
    ids = [item.get("item_id") for item in items if isinstance(item, dict)]
    if len(ids) != len(items) or any(not item_id for item_id in ids):
        raise ValueError(f"{collection} contains an item without a stable ID")
    if len(ids) != len(set(ids)):
        raise ValueError(f"{collection} contains duplicate item IDs")

    acquisition_dates = []
    missing_acquisition_dates = 0
    for item in items:
        acquired = _parse_acquisition_date(item.get("acquired_at"))
        if acquired is None:
            missing_acquisition_dates += 1
        else:
            acquisition_dates.append(acquired)

    unique_dates = sorted(set(acquisition_dates))
    gaps = [
        (unique_dates[index] - unique_dates[index - 1]).days
        for index in range(1, len(unique_dates))
    ]
    summary: dict[str, Any] = {
        "status": "complete",
        "pages": payload.get("pages"),
        "item_count": len(items),
        "items_with_acquisition_date": len(acquisition_dates),
        "items_missing_acquisition_date": missing_acquisition_dates,
        "unique_acquisition_dates": len(unique_dates),
        "first_acquisition_date": unique_dates[0].isoformat() if unique_dates else None,
        "last_acquisition_date": unique_dates[-1].isoformat() if unique_dates else None,
        "median_gap_between_unique_dates_days": statistics.median(gaps) if gaps else None,
        "max_gap_between_unique_dates_days": max(gaps) if gaps else None,
        "platform_counts": {},
    }
    platform_counts: dict[str, int] = {}
    for item in items:
        platform = item.get("platform") or "unknown"
        platform_counts[str(platform)] = platform_counts.get(str(platform), 0) + 1
    summary["platform_counts"] = dict(sorted(platform_counts.items()))

    acquisition_groups = payload.get("acquisition_groups")
    if acquisition_groups is not None:
        if (
            not isinstance(acquisition_groups, list)
            or payload.get("acquisition_group_count") != len(acquisition_groups)
            or any(not isinstance(group, dict) for group in acquisition_groups)
        ):
            raise ValueError(f"{collection} acquisition group count or structure is invalid")
        measured_groups = [
            group.get("union_event_polygon_coverage_percent")
            for group in acquisition_groups
            if group.get("union_coverage_status") == "measured"
            and isinstance(group.get("union_event_polygon_coverage_percent"), (int, float))
            and 0 <= group.get("union_event_polygon_coverage_percent") <= 100
        ]
        summary["acquisition_group_coverage"] = {
            "group_count": len(acquisition_groups),
            "measured_count": len(measured_groups),
            "unavailable_count": sum(
                group.get("union_coverage_status") == "unavailable"
                for group in acquisition_groups
            ),
            "median_union_event_polygon_coverage_percent": (
                round(statistics.median(measured_groups), 4) if measured_groups else None
            ),
            "interpretation": "union_of_item_footprints_within_one_acquisition_or_orbit_group",
        }

    measured_coverage = [
        item.get("event_polygon_coverage_percent")
        for item in items
        if item.get("spatial_coverage_status") == "measured"
        and isinstance(item.get("event_polygon_coverage_percent"), (int, float))
        and item.get("event_polygon_coverage_percent") >= 0
    ]
    coverage_status_present = [
        item for item in items if "spatial_coverage_status" in item
    ]
    summary["spatial_coverage"] = {
        "measured_count": len(measured_coverage),
        "unavailable_count": sum(
            item.get("spatial_coverage_status") == "unavailable"
            for item in coverage_status_present
        ),
        "not_reported_count": len(items) - len(coverage_status_present),
        "median_event_polygon_coverage_percent": (
            round(statistics.median(measured_coverage), 4) if measured_coverage else None
        ),
        "interpretation": "item_footprint_intersection_over_event_polygon_area",
    }

    if collection == "sentinel-2-l2a":
        cloud_values = [
            item.get("cloud_cover_percent")
            for item in items
            if isinstance(item.get("cloud_cover_percent"), (int, float))
            and 0 <= item["cloud_cover_percent"] <= 100
        ]
        summary["scene_cloud_cover"] = {
            "metadata_count": len(cloud_values),
            "missing_or_invalid_count": len(items) - len(cloud_values),
            "median_percent": statistics.median(cloud_values) if cloud_values else None,
            "count_at_or_below_20_percent": sum(value <= 20 for value in cloud_values),
            "count_at_or_below_40_percent": sum(value <= 40 for value in cloud_values),
            "count_at_or_below_60_percent": sum(value <= 60 for value in cloud_values),
            "interpretation": "scene_level_only_not_aoi_cloud_assessment",
        }
    return summary


def analyze_report(report: dict[str, Any]) -> dict[str, Any]:
    if report.get("status") != "complete":
        raise ValueError("source report is not complete")
    if report.get("metadata_only") is not True:
        raise ValueError("source report is not explicitly metadata-only")
    for key, expected in SAFETY_EXPECTATIONS.items():
        if report.get(key) != expected:
            raise ValueError(f"source report safety counter {key} does not match expectation")
    if tuple(report.get("collections") or ()) != EXPECTED_COLLECTIONS:
        raise ValueError("source report collection set is not the expected Sentinel-1/2 pair")

    events = report.get("events")
    if not isinstance(events, list) or report.get("event_count") != len(events):
        raise ValueError("source report event_count does not match event list")

    analyzed_events = []
    for event in events:
        if event.get("status") != "metadata_inventory_complete":
            raise ValueError(f"event {event.get('event_id')} is not fully inventoried")
        sentinel = event.get("sentinel")
        if not isinstance(sentinel, dict) or set(sentinel) != set(EXPECTED_COLLECTIONS):
            raise ValueError(f"event {event.get('event_id')} does not contain both collections")
        if not event.get("provisional_anchor") or not event.get("search_window"):
            raise ValueError(f"event {event.get('event_id')} has no provisional time window")
        analyzed_events.append({
            "event_id": str(event["event_id"]),
            "municipality": str(event["municipality"]),
            "area_hectares": round(float(event["area_m2"]) / 10000, 4),
            "incoming_date": event.get("incoming_date"),
            "provisional_anchor": event.get("provisional_anchor"),
            "search_window": event["search_window"],
            "collections": {
                collection: _summarize_collection(collection, sentinel[collection])
                for collection in EXPECTED_COLLECTIONS
            },
            "spatial_coverage_assessment": (
                "measured_from_item_footprints"
                if any(
                    item.get("spatial_coverage_status") == "measured"
                    for collection_payload in sentinel.values()
                    for item in collection_payload.get("items", [])
                )
                else "not_assessed_source_report_has_no_coverage_metrics"
            ),
        })

    return {
        "analysis_schema_version": 1,
        "analysis_status": "complete",
        "analysis_mode": "offline_report_only",
        "source_snapshot_id": report.get("source_snapshot_id"),
        "source_state_sha256": report.get("source_state_sha256"),
        "source_report_event_count": len(events),
        "events": analyzed_events,
        "safety": {
            key: report.get(key) for key in SAFETY_EXPECTATIONS
        },
        "interpretation_limits": [
            "Sentinel-2 eo:cloud_cover is scene-level metadata, not cloud cover over the event polygon.",
            "The source report retains an item-geometry hash and bbox, not the item geometry; exact polygon-footprint overlap cannot be calculated from this report.",
            "The time window is anchored to incoming_date plus 42 days and is provisional, not a verified felling date.",
            "Metadata inventory does not establish pixel-level forest change or actual harvesting.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Existing STAC metadata report JSON")
    parser.add_argument("--output", type=Path, required=True, help="Analysis JSON output path")
    args = parser.parse_args()
    report = json.loads(args.input.read_text(encoding="utf-8"))
    analysis = analyze_report(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(analysis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "analysis_status": analysis["analysis_status"],
        "event_count": analysis["source_report_event_count"],
        "analysis_mode": analysis["analysis_mode"],
        "asset_requests": analysis["safety"]["asset_requests"],
        "raster_downloads": analysis["safety"]["raster_downloads"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
