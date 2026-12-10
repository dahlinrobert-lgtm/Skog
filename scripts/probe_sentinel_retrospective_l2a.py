#!/usr/bin/env python3
"""Metadata-only retrospective Sentinel-2 L2A inventory for completed harvest polygons.

This is deliberately separate from the planned-harvest Sentinel pilot. It reads
the verified completed-harvest snapshot chain, selects a deterministic sample,
and queries STAC item metadata/footprints only. It never follows asset links.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import statistics
from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from time import sleep
from typing import Any
from urllib.parse import urljoin, urlsplit

import requests
from pyproj import Transformer
from shapely import transform as shapely_transform
from shapely.geometry import shape
from shapely.ops import unary_union

from scripts.build_sentinel_reference_cohort import build_report
from scripts.completed_snapshot_store import read_latest_completed_archive

STAC_API_BASE = os.environ.get("COPERNICUS_STAC_API_BASE_URL", "https://stac.opensearch.dataspace.copernicus.eu/v1").rstrip("/")
STAC_SEARCH = f"{STAC_API_BASE}/search"
COLLECTION = "sentinel-2-l2a"
APPROVED_STAC_HOSTS = {"stac.opensearch.dataspace.copernicus.eu", "stac.dataspace.copernicus.eu"}
TIMEOUT = (15, 60)
MAX_HTTP_RETRIES = 3
MAX_RETRY_DELAY_SECONDS = 60
RETRYABLE_HTTP_STATUSES = {429, 500, 502, 503, 504}
MAX_PAGES_PER_QUERY = 10
PAGE_SIZE = 100
SAMPLE_TIME_STRATA = 4
SAMPLE_AREA_STRATA = 3
DAYS_BEFORE = 90
DAYS_AFTER = 90
USER_AGENT = "Skog-Sentinel-Retrospective-L2A-Metadata-Pilot/1.0"
TO_AREA = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True).transform


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _feature_id(feature: dict[str, Any]) -> str:
    props = feature.get("properties") or {}
    value = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
    return str(value) if value not in (None, "") else ""


def _safe_float(value: Any) -> float | None:
    try:
        number = float(value)
        return number if number == number and abs(number) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _reported_date(value: Any) -> date:
    parsed = date.fromisoformat(str(value))
    return parsed


def select_representative_sample(candidate_records: list[dict[str, Any]], sample_size: int = 12) -> list[dict[str, Any]]:
    """Select 3 area quantiles inside each of 4 chronological strata, deterministically."""
    if sample_size != SAMPLE_TIME_STRATA * SAMPLE_AREA_STRATA:
        raise ValueError("pilot sample size is fixed at 12 (4 time strata x 3 area strata)")
    eligible = []
    for row in candidate_records:
        area = _safe_float(row.get("area_ha"))
        if row.get("reported_date_local") and area is not None and area > 0:
            eligible.append({**row, "_area_sort": area, "_date_sort": _reported_date(row["reported_date_local"])})
    if len(eligible) < sample_size:
        raise RuntimeError("fewer than 12 dated polygon records with positive reported area")

    chronological = sorted(eligible, key=lambda row: (row["_date_sort"], str(row["source_record_id"])))
    selected: list[dict[str, Any]] = []
    for time_stratum in range(SAMPLE_TIME_STRATA):
        start = time_stratum * len(chronological) // SAMPLE_TIME_STRATA
        end = (time_stratum + 1) * len(chronological) // SAMPLE_TIME_STRATA
        time_group = chronological[start:end]
        by_area = sorted(time_group, key=lambda row: (row["_area_sort"], str(row["source_record_id"])))
        for fraction in (0.10, 0.50, 0.90):
            index = round(fraction * (len(by_area) - 1))
            selected.append(by_area[index])
    ids = [str(row["source_record_id"]) for row in selected]
    if len(ids) != sample_size or len(set(ids)) != sample_size:
        raise RuntimeError("deterministic retrospective sample is not unique")
    return [{key: value for key, value in row.items() if not key.startswith("_")} for row in selected]


def _event_date_window(anchor: date) -> tuple[str, str]:
    start = datetime.combine(anchor - timedelta(days=DAYS_BEFORE), time.min, tzinfo=timezone.utc)
    end = datetime.combine(anchor + timedelta(days=DAYS_AFTER), time.max, tzinfo=timezone.utc)
    return (
        start.isoformat(timespec="seconds").replace("+00:00", "Z"),
        end.isoformat(timespec="seconds").replace("+00:00", "Z"),
    )


def stac_query_body(geometry: dict[str, Any], anchor: date) -> dict[str, Any]:
    start, end = _event_date_window(anchor)
    return {
        "collections": [COLLECTION],
        "datetime": f"{start}/{end}",
        "intersects": geometry,
        "limit": PAGE_SIZE,
        "fields": {"exclude": ["assets", "links"]},
    }


def _retry_delay(response: requests.Response, retry_index: int) -> float:
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            return min(max(0.0, float(retry_after.strip())), MAX_RETRY_DELAY_SECONDS)
        except (TypeError, ValueError):
            try:
                retry_at = parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                return min(max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds()), MAX_RETRY_DELAY_SECONDS)
            except (TypeError, ValueError, OverflowError):
                pass
    return min((2 ** retry_index) + random.uniform(0.0, 1.0), MAX_RETRY_DELAY_SECONDS)


def _request(session: requests.Session, method: str, url: str, body: dict[str, Any] | None) -> requests.Response:
    headers = {
        "Accept": "application/geo+json, application/json",
        "User-Agent": USER_AGENT,
    }
    if method.upper() == "POST":
        headers["Content-Type"] = "application/json"
    for attempt in range(MAX_HTTP_RETRIES + 1):
        response = session.request(
            method, url, json=body, headers=headers, timeout=TIMEOUT, allow_redirects=False
        )
        if response.is_redirect:
            raise RuntimeError("STAC redirect rejected")
        try:
            response.raise_for_status()
            return response
        except requests.HTTPError:
            if response.status_code not in RETRYABLE_HTTP_STATUSES or attempt >= MAX_HTTP_RETRIES:
                raise
            sleep(_retry_delay(response, attempt))
    raise RuntimeError("unreachable retry state")


def _decode_json_response(response: requests.Response, context: str) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        response_content = getattr(response, "content", b"")
        if isinstance(response_content, str):
            response_content = response_content.encode("utf-8", errors="replace")
        if not isinstance(response_content, bytes):
            response_content = b""
        content_type = str(response.headers.get("Content-Type", "unknown"))[:120]
        body_digest = hashlib.sha256(response_content).hexdigest()
        raise RuntimeError(f"{context} JSON decode failed (HTTP {response.status_code}, content_type={content_type}, response_bytes={len(response_content)}, body_sha256={body_digest})") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"{context} returned a non-object JSON document")
    return payload

def _request_json(
    session: requests.Session,
    method: str,
    url: str,
    body: dict[str, Any] | None,
    context: str,
    initial_response: requests.Response | None = None,
) -> dict[str, Any]:
    """Request and decode STAC JSON, retrying transient HTTP-200 non-JSON responses."""
    response = initial_response
    for attempt in range(MAX_HTTP_RETRIES + 1):
        if response is None:
            response = _request(session, method, url, body)
        try:
            return _decode_json_response(response, context)
        except RuntimeError as exc:
            if "JSON decode failed (" not in str(exc) or attempt >= MAX_HTTP_RETRIES:
                raise
            sleep(_retry_delay(response, attempt))
            response = None
    raise RuntimeError("unreachable JSON retry state")


def catalogue_preflight(session: requests.Session) -> dict[str, Any]:
    """Read only the STAC landing page and target Collection before Item Search."""
    parsed = urlsplit(STAC_API_BASE)
    if parsed.scheme != "https" or parsed.hostname not in APPROVED_STAC_HOSTS or parsed.path not in {"", "/v1"}:
        raise RuntimeError("STAC API base URL is outside the approved Copernicus endpoints")
    landing = _request(session, "GET", f"{STAC_API_BASE}/", None)
    landing_json = _decode_json_response(landing, "STAC landing page")
    if not isinstance(landing_json.get("stac_version"), str) or not isinstance(landing_json.get("links"), list):
        raise RuntimeError("STAC landing page has invalid Catalog structure")
    collection = _request(session, "GET", f"{STAC_API_BASE}/collections/{COLLECTION}", None)
    collection_json = _decode_json_response(collection, "STAC collection metadata")
    if collection_json.get("id") != COLLECTION:
        raise RuntimeError("STAC collection metadata ID does not match the requested collection")
    return {"api_base": STAC_API_BASE, "catalogue_id": landing_json.get("id"), "stac_version": landing_json.get("stac_version"), "collection_id": collection_json.get("id"), "status": "ok"}


def _coverage(event_geometry_json: dict[str, Any], item_geometry_json: Any) -> dict[str, Any]:
    unavailable = {
        "status": "unavailable", "event_polygon_coverage_percent": None,
        "intersection_area_m2": None, "geometry_sha256": None,
    }
    try:
        event_geometry = shape(event_geometry_json)
        item_geometry = shape(item_geometry_json) if isinstance(item_geometry_json, dict) else None
        if (
            item_geometry is None or event_geometry.is_empty or item_geometry.is_empty
            or event_geometry.geom_type not in {"Polygon", "MultiPolygon"}
            or item_geometry.geom_type not in {"Polygon", "MultiPolygon"}
            or not event_geometry.is_valid or not item_geometry.is_valid
        ):
            return unavailable
        projected_event = shapely_transform(event_geometry, TO_AREA, interleaved=False)
        projected_item = shapely_transform(item_geometry, TO_AREA, interleaved=False)
        event_area = float(projected_event.area)
        if event_area <= 0:
            return unavailable
        intersection_area = float(projected_event.intersection(projected_item).area)
        return {
            "status": "measured",
            "event_polygon_coverage_percent": round(intersection_area / event_area * 100.0, 4),
            "intersection_area_m2": round(intersection_area, 3),
            "geometry_sha256": canonical_sha256(item_geometry_json),
        }
    except Exception:
        return unavailable


def _compact_item(item: dict[str, Any], event_geometry: dict[str, Any]) -> dict[str, Any]:
    props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    return {
        "item_id": item.get("id"),
        "acquired_at": props.get("datetime") or props.get("start_datetime"),
        "platform": props.get("platform"),
        "cloud_cover_scene_percent": _safe_float(props.get("eo:cloud_cover")),
        "mgrs_tile": props.get("s2:mgrs_tile"),
        "grid_code": props.get("grid:code"),
        "processing_level": props.get("processing:level"),
        "processing_version": props.get("processing:version"),
        "product_type": props.get("s2:product_type"),
        "datatake_id": props.get("s2:datatake_id"),
        **_coverage(event_geometry, item.get("geometry")),
    }


def _acquisition_groups(raw_items: list[dict[str, Any]], event_geometry: dict[str, Any]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for item in raw_items:
        props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
        acquired = props.get("datetime") or props.get("start_datetime")
        platform = str(props.get("platform") or "unknown")
        if not isinstance(acquired, str) or not acquired:
            key = (str(item.get("id") or "unknown-item"), platform)
        else:
            key = (acquired, platform)
        groups.setdefault(key, []).append(item)

    output = []
    event_shape = shape(event_geometry)
    projected_event = shapely_transform(event_shape, TO_AREA, interleaved=False)
    event_area = float(projected_event.area)
    for (acquired, platform), items in sorted(groups.items()):
        valid = []
        invalid = 0
        for item in items:
            try:
                geometry = shape(item.get("geometry")) if isinstance(item.get("geometry"), dict) else None
                if (
                    geometry is None or geometry.is_empty
                    or geometry.geom_type not in {"Polygon", "MultiPolygon"}
                    or not geometry.is_valid
                ):
                    invalid += 1
                else:
                    valid.append(shapely_transform(geometry, TO_AREA, interleaved=False))
            except Exception:
                invalid += 1
        status = "unavailable"
        coverage_percent = None
        intersection_area = None
        if valid and invalid == 0 and event_area > 0:
            try:
                intersection_area = float(projected_event.intersection(unary_union(valid)).area)
                coverage_percent = min(100.0, max(0.0, intersection_area / event_area * 100.0))
                status = "measured"
            except Exception:
                pass
        output.append({
            "acquired_at": acquired if len(acquired) >= 10 and acquired[4:5] == "-" else None,
            "acquisition_date": acquired[:10] if len(acquired) >= 10 and acquired[4:5] == "-" else None,
            "platform": platform,
            "item_count": len(items),
            "invalid_item_geometry_count": invalid,
            "union_coverage_status": status,
            "union_event_polygon_coverage_percent": round(coverage_percent, 4) if coverage_percent is not None else None,
            "union_intersection_area_m2": round(intersection_area, 3) if intersection_area is not None else None,
        })
    return output


def search_event(session: requests.Session, geometry: dict[str, Any], anchor: date) -> dict[str, Any]:
    body = stac_query_body(geometry, anchor)
    url = STAC_SEARCH
    method = "POST"
    next_body: dict[str, Any] | None = body
    seen: set[str] = set()
    raw_items: dict[str, dict[str, Any]] = {}
    pages = 0

    while url:
        if pages >= MAX_PAGES_PER_QUERY:
            raise RuntimeError("STAC pagination cap reached; inventory completeness is unknown")
        response = _request(session, method, url, next_body if method == "POST" else None)
        try:
            payload = _decode_json_response(response, f"STAC Item Search page {pages + 1}")
        except RuntimeError as exc:
            if "JSON decode failed (" not in str(exc):
                raise
            payload = _request_json(
                session,
                method,
                url,
                next_body if method == "POST" else None,
                f"STAC Item Search page {pages + 1}",
                initial_response=response,
            )
        if not isinstance(payload.get("features"), list):
            raise RuntimeError("STAC response has invalid FeatureCollection structure")
        pages += 1
        for item in payload["features"]:
            if not isinstance(item, dict) or not item.get("id"):
                raise RuntimeError("STAC response contains item without stable ID")
            raw_items[str(item["id"])] = item
        next_link = next((link for link in payload.get("links", []) if link.get("rel") == "next"), None)
        if not next_link:
            break
        href = str(next_link.get("href") or "").strip()
        if not href:
            raise RuntimeError("STAC next link has no href")
        next_url = urljoin(response.url, href)
        parsed = urlsplit(next_url)
        if parsed.scheme != "https" or parsed.hostname not in APPROVED_STAC_HOSTS:
            raise RuntimeError("STAC pagination link outside approved catalogue host")
        if next_url in seen:
            raise RuntimeError("STAC pagination loop detected")
        seen.add(next_url)
        method = str(next_link.get("method") or "GET").upper()
        if method not in {"GET", "POST"}:
            raise RuntimeError("unsupported STAC pagination method")
        url = next_url
        candidate_body = next_link.get("body")
        next_body = candidate_body if method == "POST" and isinstance(candidate_body, dict) else body

    ordered_raw = sorted(raw_items.values(), key=lambda item: (
        str((item.get("properties") or {}).get("datetime") or ""),
        str(item.get("id")),
    ))
    compact_items = [_compact_item(item, geometry) for item in ordered_raw]
    acquired_dates = sorted({
        str(row["acquired_at"])[:10]
        for row in compact_items
        if isinstance(row.get("acquired_at"), str) and len(str(row["acquired_at"])) >= 10
    })
    parsed_dates = [date.fromisoformat(value) for value in acquired_dates]
    gaps = [(right - left).days for left, right in zip(parsed_dates, parsed_dates[1:])]
    cloud = [row["cloud_cover_scene_percent"] for row in compact_items if row["cloud_cover_scene_percent"] is not None]
    coverage_values = [
        row["event_polygon_coverage_percent"] for row in compact_items
        if row["status"] == "measured" and row["event_polygon_coverage_percent"] is not None
    ]
    groups = _acquisition_groups(ordered_raw, geometry)
    group_coverages = [
        row["union_event_polygon_coverage_percent"] for row in groups
        if row["union_coverage_status"] == "measured"
        and row["union_event_polygon_coverage_percent"] is not None
    ]
    return {
        "status": "complete" if compact_items else "no_items",
        "collection": COLLECTION,
        "pages": pages,
        "item_count": len(compact_items),
        "unique_acquisition_date_count": len(acquired_dates),
        "first_acquisition_date": acquired_dates[0] if acquired_dates else None,
        "last_acquisition_date": acquired_dates[-1] if acquired_dates else None,
        "acquisition_dates_before_reported_date": sum(value < anchor.isoformat() for value in acquired_dates),
        "acquisition_dates_on_reported_date": sum(value == anchor.isoformat() for value in acquired_dates),
        "acquisition_dates_after_reported_date": sum(value > anchor.isoformat() for value in acquired_dates),
        "median_gap_days_between_unique_dates": statistics.median(gaps) if gaps else None,
        "max_gap_days_between_unique_dates": max(gaps) if gaps else None,
        "scene_cloud_cover": {
            "item_count_with_numeric_value": len(cloud),
            "median_percent": round(statistics.median(cloud), 2) if cloud else None,
            "items_at_or_below_20_percent": sum(value <= 20 for value in cloud),
            "items_at_or_below_40_percent": sum(value <= 40 for value in cloud),
            "items_at_or_below_60_percent": sum(value <= 60 for value in cloud),
            "interpretation": "scene-level metadata, not cloud cover measured over the event polygon",
        },
        "item_footprint_coverage": {
            "measured_item_count": len(coverage_values),
            "unavailable_item_count": len(compact_items) - len(coverage_values),
            "median_event_polygon_coverage_percent": round(statistics.median(coverage_values), 4) if coverage_values else None,
        },
        "acquisition_groups": groups,
        "acquisition_group_count": len(groups),
        "measured_acquisition_group_count": sum(row["union_coverage_status"] == "measured" for row in groups),
        "median_group_union_coverage_percent": round(statistics.median(group_coverages), 4) if group_coverages else None,
        "items": compact_items,
    }


def build_pilot_report(data_dir: Path, session: requests.Session | None = None) -> dict[str, Any]:
    client = session or requests.Session()
    client.headers.update({"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json"})
    stac_preflight = catalogue_preflight(client)
    latest_path = data_dir / "completed_latest.json"
    snapshots_dir = data_dir / "snapshots"
    compact_latest = json.loads(latest_path.read_text(encoding="utf-8"))
    latest_archive = read_latest_completed_archive(snapshots_dir)
    if latest_archive is None:
        raise RuntimeError("no complete reconstructable completed-harvest archive")
    archive_name, archive_collection = latest_archive
    archive_path = snapshots_dir / archive_name
    archive_digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    base_report = build_report(
        compact_latest, archive_name, archive_collection, archive_sha256=archive_digest
    )
    if base_report["status"] != "candidate_inventory_complete":
        raise RuntimeError("completed-harvest candidate inventory is incomplete")
    features_by_id = {_feature_id(feature): feature for feature in archive_collection.get("features", [])}
    sample = select_representative_sample(base_report["candidate_records"])
    events = []
    failed_events = 0
    for sample_index, record in enumerate(sample, start=1):
        source_id = str(record["source_record_id"])
        feature = features_by_id.get(source_id)
        if not isinstance(feature, dict) or not isinstance(feature.get("geometry"), dict):
            raise RuntimeError("selected record has no matching source polygon")
        anchor = _reported_date(record["reported_date_local"])
        start, end = _event_date_window(anchor)
        try:
            inventory = search_event(client, feature["geometry"], anchor)
        except Exception as exc:
            failed_events += 1
            failure = {
                "status": "query_failed",
                "collection": COLLECTION,
                "pages": 0,
                "item_count": None,
                "error_type": type(exc).__name__,
                "error_message": str(exc)[:600],
            }
            if isinstance(exc, RuntimeError) and "JSON decode failed (" in str(exc):
                failure["response_diagnostics"] = str(exc)[:600]
            inventory = failure
        events.append({
            "sample_index": sample_index,
            "event_key": canonical_sha256([source_id, record["geometry_sha256"]]),
            "reported_date_local": record["reported_date_local"],
            "reported_date_utc": record["reported_date_utc"],
            "reported_date_is_exact_change_onset": False,
            "area_ha": _safe_float(record.get("area_ha")),
            "reference_tier": record.get("reference_tier"),
            "method_regime": record.get("method_regime"),
            "geometry_sha256": record["geometry_sha256"],
            "search_window_utc": {"start": start, "end": end},
            "inventory": inventory,
        })
    report_status = "complete" if failed_events == 0 else "partial"
    return {
        "schema_version": 1,
        "status": report_status,
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source": {
            "kind": "completed_harvest_snapshot",
            "archive_name": archive_name,
            "archive_sha256": base_report["source"]["reconstructed_archive_sha256"],
            "checked_at": base_report["source"]["checked_at"],
            "query_scope_sha256": base_report["source"]["query_scope_sha256"],
            "population_count": base_report["summary"]["records_with_reported_date_and_valid_polygon"],
            "population_valid_polygon_count": base_report["summary"]["valid_polygon_count"],
        },
        "sample": {
            "method": "four chronological strata; within each, small/medium/large reported-area quantiles",
            "time_strata": SAMPLE_TIME_STRATA,
            "area_strata_per_time_stratum": SAMPLE_AREA_STRATA,
            "sample_count": len(events),
            "reported_date_min": min(row["reported_date_local"] for row in events),
            "reported_date_max": max(row["reported_date_local"] for row in events),
            "reference_tier_counts": {
                tier: sum(row["reference_tier"] == tier for row in events)
                for tier in sorted({str(row["reference_tier"]) for row in events})
            },
        },
        "stac": {
            "endpoint": STAC_SEARCH,
            "catalogue_preflight": stac_preflight,
            "collection": COLLECTION,
            "metadata_only": True,
            "assets_excluded_from_response": True,
            "links_excluded_from_item_fields": True,
        },
        "events": events,
        "interpretation": {
            "reported_date_is_exact_change_onset": False,
            "scene_cloud_cover_is_polygon_cloud_cover": False,
            "footprint_intersection_proves_pixel_usability": False,
            "skogs_styrelsen_completed_harvest_is_independent_ground_truth": False,
            "this_sample_estimates_national_observation_availability": False,
        },
        "safety": {
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "quicklook_requests": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
            "raw_event_ids_in_report": False,
            "raw_event_geometries_in_report": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = build_pilot_report(args.data_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({
            "status": report["status"],
            "population_count": report["source"]["population_count"],
            "sample_count": report["sample"]["sample_count"],
            "collection": COLLECTION,
            **report["safety"],
            "output": str(args.output),
        }, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "error_message": str(exc)[:600],
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "quicklook_requests": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
