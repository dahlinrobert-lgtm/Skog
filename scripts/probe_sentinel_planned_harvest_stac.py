#!/usr/bin/env python3
"""Read-only, metadata-only Copernicus STAC probe for planned harvest events.

The input events must come from the verified national harvest archive helper.
This pilot uses Inkomdatum + 42 days only as a provisional earliest-start anchor;
it is never represented as a planned or actual felling date. No STAC assets are
requested and no raster data is downloaded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from time import sleep
from typing import Any
from urllib.parse import urljoin, urlsplit

import requests
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union

from scripts.prepare_national_harvest_event_pilot import prepare_events

STAC_SEARCH = "https://stac.dataspace.copernicus.eu/v1/search"
COLLECTIONS = ("sentinel-1-grd", "sentinel-2-l2a")
TIMEOUT = (15, 60)
MAX_HTTP_RETRIES = 3  # retries after the initial request; four attempts total
MAX_RETRY_DELAY_SECONDS = 120
RETRYABLE_HTTP_STATUSES = {429, 500, 502, 503, 504}
MAX_PAGES_PER_QUERY = 10
PAGE_SIZE = 100
SAMPLE_COUNTS = {"2580": 3, "2582": 2}
USER_AGENT = "Skog-Sentinel-Planned-Harvest-Metadata-Pilot/1.0"
TO_AREA = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True).transform


class ProbeHttpError(RuntimeError):
    """Sanitized HTTP failure context; never retains request URLs or response bodies."""

    def __init__(self, *, collection: str, page: int, method: str, status_code: int | None):
        super().__init__("STAC catalogue request returned an HTTP error")
        self.collection = collection
        self.page = page
        self.method = method
        self.status_code = status_code
        self.error_type = "HTTPError"
        self.phase = "stac_search"
        self.event_index: int | None = None

    def diagnostic(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "error_type": self.error_type,
            "collection": self.collection,
            "page": self.page,
            "method": self.method,
            "http_status": self.status_code,
            "event_index": self.event_index,
        }


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_incoming_date(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        if isinstance(value, (int, float)):
            # Skogsstyrelsen ArcGIS date fields are epoch milliseconds.
            return datetime.fromtimestamp(float(value) / 1000, tz=timezone.utc)
        raw = str(value).strip()
        if raw.isdigit():
            return datetime.fromtimestamp(int(raw) / 1000, tz=timezone.utc)
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return None


def municipality_code(feature: dict[str, Any]) -> str:
    value = (feature.get("properties") or {}).get("Kommunnr")
    if value in (None, ""):
        return ""
    try:
        return str(int(value)).zfill(4)
    except (TypeError, ValueError):
        return str(value).strip().zfill(4)


def select_representative_events(features: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select a deterministic, area-stratified 3+2 sample from 2580 and 2582."""
    grouped: dict[str, list[tuple[float, dict[str, Any]]]] = {code: [] for code in SAMPLE_COUNTS}
    for feature in features:
        code = municipality_code(feature)
        if code not in grouped:
            continue
        geometry_json = feature.get("geometry")
        if not isinstance(geometry_json, dict):
            continue
        geometry = shape(geometry_json)
        if geometry.is_empty or geometry.geom_type not in {"Polygon", "MultiPolygon"} or not geometry.is_valid:
            continue
        area = float(transform(TO_AREA, geometry).area)
        if area <= 0:
            continue
        grouped[code].append((area, feature))

    selected: list[dict[str, Any]] = []
    for code, count in SAMPLE_COUNTS.items():
        candidates = sorted(grouped[code], key=lambda pair: (pair[0], str(pair[1].get("id") or "")))
        if len(candidates) < count:
            raise RuntimeError(f"insufficient valid polygon events for municipality {code}")
        # Quantile positions span small, middle and large polygons without randomness.
        if count == 2:
            fractions = (0.25, 0.75)
        else:
            fractions = (0.10, 0.50, 0.90)
        used: set[int] = set()
        for fraction in fractions:
            index = round(fraction * (len(candidates) - 1))
            while index in used and index + 1 < len(candidates):
                index += 1
            used.add(index)
            area, feature = candidates[index]
            props = feature.get("properties") or {}
            incoming = parse_incoming_date(props.get("Inkomdatum"))
            selected.append({
                "event_id": str(feature.get("id") or props.get("OBJECTID") or ""),
                "municipality": code,
                "incoming_date": incoming.isoformat().replace("+00:00", "Z") if incoming else None,
                "time_anchor_kind": "provisional_incoming_plus_42_days" if incoming else "unavailable",
                "provisional_anchor": (
                    (incoming + timedelta(days=42)).date().isoformat() if incoming else None
                ),
                "geometry": feature["geometry"],
                "geometry_sha256": canonical_sha256(feature["geometry"]),
                "area_m2": area,
            })
    if len(selected) != sum(SAMPLE_COUNTS.values()) or any(not item["event_id"] for item in selected):
        raise RuntimeError("representative sample failed identity or count validation")
    return selected


def stac_query_body(collection: str, geometry: dict[str, Any], anchor: date) -> dict[str, Any]:
    start = datetime.combine(anchor - timedelta(days=14), time.min, tzinfo=timezone.utc)
    end = datetime.combine(anchor + timedelta(days=43), time.min, tzinfo=timezone.utc)
    return {
        "collections": [collection],
        "datetime": (
            f"{start.isoformat().replace('+00:00', 'Z')}/"
            f"{end.isoformat().replace('+00:00', 'Z')}"
        ),
        "intersects": geometry,
        "limit": PAGE_SIZE,
        # Explicitly omit assets: this workflow inventories metadata only.
        "fields": {"exclude": ["assets", "links"]},
    }


def spatial_coverage_metrics(
    event_geometry_json: dict[str, Any], item_geometry_json: Any
) -> dict[str, Any]:
    """Measure item-footprint coverage of the event polygon in equal-area metres.

    Raw item geometry is deliberately not retained. Invalid or missing geometry
    is reported as unavailable; no geometry repair or implicit full coverage.
    """
    unavailable = {
        "spatial_coverage_status": "unavailable",
        "spatial_coverage_reason": None,
        "event_polygon_area_m2": None,
        "intersection_area_m2": None,
        "event_polygon_coverage_percent": None,
    }
    try:
        event_geometry = shape(event_geometry_json)
    except Exception:
        return {**unavailable, "spatial_coverage_reason": "invalid_event_geometry"}
    if (
        event_geometry.is_empty
        or event_geometry.geom_type not in {"Polygon", "MultiPolygon"}
        or not event_geometry.is_valid
    ):
        return {**unavailable, "spatial_coverage_reason": "invalid_event_geometry"}

    event_area = float(transform(TO_AREA, event_geometry).area)
    if event_area <= 0:
        return {**unavailable, "spatial_coverage_reason": "non_positive_event_area"}

    if not isinstance(item_geometry_json, dict):
        return {**unavailable, "spatial_coverage_reason": "missing_item_geometry"}
    try:
        item_geometry = shape(item_geometry_json)
    except Exception:
        return {**unavailable, "spatial_coverage_reason": "invalid_item_geometry"}
    if (
        item_geometry.is_empty
        or item_geometry.geom_type not in {"Polygon", "MultiPolygon"}
        or not item_geometry.is_valid
    ):
        return {**unavailable, "spatial_coverage_reason": "invalid_item_geometry"}

    try:
        projected_item = transform(TO_AREA, item_geometry)
        projected_event = transform(TO_AREA, event_geometry)
        intersection_area = float(projected_event.intersection(projected_item).area)
    except Exception:
        return {**unavailable, "spatial_coverage_reason": "intersection_failed"}

    if intersection_area < 0:
        return {**unavailable, "spatial_coverage_reason": "invalid_intersection_area"}
    coverage_percent = (intersection_area / event_area) * 100.0
    return {
        "spatial_coverage_status": "measured",
        "spatial_coverage_reason": None,
        "event_polygon_area_m2": round(event_area, 3),
        "intersection_area_m2": round(intersection_area, 3),
        "event_polygon_coverage_percent": round(coverage_percent, 4),
    }


def _acquisition_group_fields(item: dict[str, Any], collection: str) -> tuple[tuple[str, ...], dict[str, Any]]:
    """Build a conservative pass key; never combine scenes when orbit identity is unknown."""
    props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    acquired = props.get("datetime") or props.get("start_datetime")
    acquired_date = None
    if isinstance(acquired, str) and acquired:
        try:
            acquired_date = datetime.fromisoformat(acquired.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            acquired_date = None
    platform = str(props.get("platform") or "unknown")
    if collection == "sentinel-1-grd":
        orbit_state = props.get("sat:orbit_state")
        relative_orbit = props.get("sat:relative_orbit")
        instrument_mode = props.get("sar:instrument_mode")
        polarizations = props.get("sar:polarizations")
        # A same-day match is not enough: require orbit identity before unioning S1 scenes.
        if acquired_date and orbit_state and relative_orbit is not None:
            key = (
                collection, acquired_date, platform, str(orbit_state),
                str(relative_orbit), str(instrument_mode or ""),
                json.dumps(polarizations, sort_keys=True),
            )
        else:
            key = (collection, str(item.get("id") or "unknown-item"))
        metadata = {
            "orbit_direction": orbit_state,
            "relative_orbit": relative_orbit,
            "instrument_mode": instrument_mode,
            "polarizations": polarizations,
        }
    else:
        # Sentinel-2 tiles from the same platform/acquisition share the exact sensing timestamp.
        acquired_at = str(acquired or "")
        if acquired_at and platform != "unknown":
            key = (collection, acquired_at, platform)
        else:
            key = (collection, str(item.get("id") or "unknown-item"))
        metadata = {}
    return key, {
        "acquisition_date": acquired_date,
        "acquired_at": acquired,
        "platform": platform,
        **metadata,
    }


def summarize_acquisition_group_coverage(
    items: list[dict[str, Any]], collection: str, event_geometry_json: dict[str, Any]
) -> list[dict[str, Any]]:
    """Union footprints from one acquisition/pass while retaining no raw geometry."""
    groups: dict[tuple[str, ...], dict[str, Any]] = {}
    for item in items:
        key, metadata = _acquisition_group_fields(item, collection)
        group = groups.setdefault(key, {"metadata": metadata, "item_count": 0, "geometries": [], "invalid_count": 0})
        group["item_count"] += 1
        geometry_json = item.get("geometry")
        try:
            geometry = shape(geometry_json) if isinstance(geometry_json, dict) else None
            if (
                geometry is None or geometry.is_empty
                or geometry.geom_type not in {"Polygon", "MultiPolygon"}
                or not geometry.is_valid
            ):
                group["invalid_count"] += 1
            else:
                group["geometries"].append(transform(TO_AREA, geometry))
        except Exception:
            group["invalid_count"] += 1

    try:
        event_geometry = shape(event_geometry_json)
        if (
            event_geometry.is_empty or event_geometry.geom_type not in {"Polygon", "MultiPolygon"}
            or not event_geometry.is_valid
        ):
            raise ValueError("invalid event geometry")
        projected_event = transform(TO_AREA, event_geometry)
        event_area = float(projected_event.area)
        if event_area <= 0:
            raise ValueError("non-positive event area")
    except Exception:
        projected_event = None
        event_area = 0.0

    summaries = []
    for key, group in groups.items():
        valid_geometries = group["geometries"]
        unavailable = group["invalid_count"] > 0 or not valid_geometries or projected_event is None
        intersection_area = None
        coverage_percent = None
        status = "unavailable"
        if not unavailable:
            try:
                footprint_union = unary_union(valid_geometries)
                intersection_area = float(projected_event.intersection(footprint_union).area)
                coverage_percent = min(100.0, max(0.0, intersection_area / event_area * 100.0))
                status = "measured"
            except Exception:
                unavailable = True
        metadata = group["metadata"]
        summaries.append({
            **metadata,
            "group_id": canonical_sha256(list(key)),
            "item_count": group["item_count"],
            "invalid_item_count": group["invalid_count"],
            "union_coverage_status": status,
            "union_intersection_area_m2": round(intersection_area, 3) if intersection_area is not None else None,
            "union_event_polygon_coverage_percent": round(coverage_percent, 4) if coverage_percent is not None else None,
        })
    return sorted(summaries, key=lambda group: (
        str(group.get("acquisition_date") or ""),
        str(group.get("acquired_at") or ""),
        str(group.get("group_id") or ""),
    ))


def compact_item(
    item: dict[str, Any], collection: str, event_geometry: dict[str, Any]
) -> dict[str, Any]:
    props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    item_geometry = item.get("geometry")
    return {
        "item_id": item.get("id"),
        "collection": item.get("collection") or collection,
        "acquired_at": props.get("datetime") or props.get("start_datetime"),
        "published_at": props.get("created") or props.get("published"),
        "platform": props.get("platform"),
        "cloud_cover_percent": props.get("eo:cloud_cover"),
        "grid_code": props.get("grid:code"),
        "mgrs_tile": props.get("s2:mgrs_tile"),
        "processing_level": props.get("processing:level"),
        "processing_version": props.get("processing:version"),
        "orbit_direction": props.get("sat:orbit_state"),
        "relative_orbit": props.get("sat:relative_orbit"),
        "instrument_mode": props.get("sar:instrument_mode"),
        "polarizations": props.get("sar:polarizations"),
        "bbox": item.get("bbox"),
        "geometry_sha256": canonical_sha256(item_geometry) if isinstance(item_geometry, dict) else None,
        **spatial_coverage_metrics(event_geometry, item_geometry),
    }



def retry_delay_seconds(response: requests.Response, retry_index: int) -> float:
    """Return a bounded delay, honoring Retry-After before using jittered backoff."""
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            delay = max(0.0, float(retry_after.strip()))
            return min(delay, MAX_RETRY_DELAY_SECONDS)
        except (TypeError, ValueError):
            try:
                retry_at = parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                delay = max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
                return min(delay, MAX_RETRY_DELAY_SECONDS)
            except (TypeError, ValueError, OverflowError):
                pass
    base = 2 ** retry_index
    return min(base + random.uniform(0.0, 1.0), MAX_RETRY_DELAY_SECONDS)


def request_with_retry(
    session: requests.Session,
    method: str,
    url: str,
    *,
    json_body: dict[str, Any] | None,
) -> requests.Response:
    """Retry only explicitly transient HTTP statuses; never retry permanent 4xx."""
    for attempt in range(MAX_HTTP_RETRIES + 1):
        response = session.request(
            method,
            url,
            json=json_body,
            timeout=TIMEOUT,
            allow_redirects=False,
        )
        try:
            response.raise_for_status()
            return response
        except requests.HTTPError:
            status_code = getattr(response, "status_code", None)
            if status_code not in RETRYABLE_HTTP_STATUSES or attempt >= MAX_HTTP_RETRIES:
                raise
            sleep(retry_delay_seconds(response, attempt))
    raise RuntimeError("unreachable retry state")


def search_collection(
    session: requests.Session, collection: str, geometry: dict[str, Any], anchor: date
) -> dict[str, Any]:
    body = stac_query_body(collection, geometry, anchor)
    url = STAC_SEARCH
    method = "POST"
    next_body: dict[str, Any] | None = body
    seen: set[str] = set()
    items: dict[str, dict[str, Any]] = {}
    raw_items: dict[str, dict[str, Any]] = {}
    pages = 0

    while url:
        if pages >= MAX_PAGES_PER_QUERY:
            raise RuntimeError("STAC pagination cap reached; refusing partial inventory")
        try:
            response = request_with_retry(
                session,
                method,
                url,
                json_body=next_body if method == "POST" else None,
            )
            if response.is_redirect:
                raise RuntimeError("STAC redirect rejected")
        except requests.HTTPError as exc:
            failed_response = exc.response
            status_code = getattr(failed_response, "status_code", None)
            raise ProbeHttpError(
                collection=collection,
                page=pages + 1,
                method=method,
                status_code=status_code,
            ) from None
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("features"), list):
            raise RuntimeError("STAC response has invalid FeatureCollection structure")
        pages += 1
        for item in payload["features"]:
            if not isinstance(item, dict) or not item.get("id"):
                raise RuntimeError("STAC response contains item without stable ID")
            compact = compact_item(item, collection, geometry)
            items[str(compact["item_id"])] = compact
            raw_items[str(compact["item_id"])] = item
        next_link = next((link for link in payload.get("links", []) if link.get("rel") == "next"), None)
        if not next_link:
            break
        href = str(next_link.get("href") or "").strip()
        if not href:
            raise RuntimeError("STAC next link has no href")
        next_url = urljoin(response.url, href)
        parsed_next = urlsplit(next_url)
        if parsed_next.scheme != "https" or parsed_next.hostname != "stac.dataspace.copernicus.eu":
            raise RuntimeError("STAC next link points outside the approved catalogue host")
        if next_url in seen:
            raise RuntimeError("STAC pagination loop detected")
        seen.add(next_url)
        method = str(next_link.get("method") or "GET").upper()
        if method not in {"GET", "POST"}:
            raise RuntimeError("unsupported STAC pagination method")
        url = next_url
        candidate_body = next_link.get("body")
        next_body = candidate_body if method == "POST" and isinstance(candidate_body, dict) else body

    ordered = sorted(items.values(), key=lambda item: (str(item.get("acquired_at") or ""), item["item_id"]))
    acquisition_groups = summarize_acquisition_group_coverage(
        list(raw_items.values()), collection, geometry
    )
    return {
        "status": "complete",
        "collection": collection,
        "pages": pages,
        "item_count": len(ordered),
        "items": ordered,
        "acquisition_group_count": len(acquisition_groups),
        "acquisition_groups": acquisition_groups,
    }


def run_probe(data_dir: Path, session: requests.Session | None = None) -> dict[str, Any]:
    prepared = prepare_events(data_dir)
    events = select_representative_events(prepared["geojson"]["features"])
    client = session or requests.Session()
    client.headers.update({"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json"})
    results = []
    for event_index, event in enumerate(events, start=1):
        if not event["provisional_anchor"]:
            results.append({
                **{key: value for key, value in event.items() if key != "geometry"},
                "status": "insufficient_time_anchor",
                "sentinel": {},
            })
            continue
        anchor = date.fromisoformat(event["provisional_anchor"])
        collections = {}
        for collection in COLLECTIONS:
            try:
                collections[collection] = search_collection(
                    client, collection, event["geometry"], anchor
                )
            except ProbeHttpError as exc:
                exc.event_index = event_index
                raise
        results.append({
            **{key: value for key, value in event.items() if key != "geometry"},
            "status": "metadata_inventory_complete",
            "search_window": {
                "start": (anchor - timedelta(days=14)).isoformat(),
                "end": (anchor + timedelta(days=42)).isoformat(),
                "time_anchor_kind": event["time_anchor_kind"],
            },
            "sentinel": collections,
        })
    return {
        "schema_version": 1,
        "status": "complete",
        "source_id": "skogsstyrelsen.harvest_notifications",
        "source_snapshot_id": prepared["source_snapshot_id"],
        "source_captured_at_utc": prepared["source_captured_at_utc"],
        "source_state_sha256": prepared["source_state_sha256"],
        "sample_method": "deterministic_area_quantiles_by_municipality",
        "sample_counts": SAMPLE_COUNTS,
        "event_count": len(results),
        "events": results,
        "stac_endpoint": STAC_SEARCH,
        "collections": list(COLLECTIONS),
        "metadata_only": True,
        "asset_requests": 0,
        "raster_downloads": 0,
        "archive_modified": False,
        "azure_writes": 0,
        "customer_publication": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/national"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_probe(args.data_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({
            "status": report["status"],
            "event_count": report["event_count"],
            "sample_counts": report["sample_counts"],
            "metadata_only": report["metadata_only"],
            "asset_requests": report["asset_requests"],
            "raster_downloads": report["raster_downloads"],
            "archive_modified": report["archive_modified"],
            "azure_writes": report["azure_writes"],
            "customer_publication": report["customer_publication"],
            "output": str(args.output),
        }, ensure_ascii=False))
        return 0
    except ProbeHttpError as exc:
        print(json.dumps({
            "status": "failed_closed",
            **exc.diagnostic(),
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False))
        return 2
    except Exception as exc:
        print(json.dumps({
            "status": "failed_closed",
            "phase": "probe",
            "error_type": type(exc).__name__,
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
