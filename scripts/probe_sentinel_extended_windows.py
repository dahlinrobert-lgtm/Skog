#!/usr/bin/env python3
"""Manually gated, read-only STAC geographic inventory of a frozen five-event cohort.

Only Sentinel-2 L2A metadata are queried. Fail closed on partial pagination,
incomplete source provenance, missing positive controls, or GET/POST mismatch.
The persisted report never contains raw event/item IDs, geometries, URLs or assets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from shapely.geometry import shape
from shapely.validation import explain_validity

from scripts.analyze_sentinel_metadata_inventory import analyze_report
from scripts.analyze_sentinel_pair_screen import SOURCE_SHA
from scripts.probe_cdse_stac_search import API_BASE
from scripts.probe_sentinel_transport_contract import _PacedSession, _catalogue_preflight
from scripts.prepare_national_harvest_event_pilot import prepare_events
from scripts.probe_sentinel_planned_harvest_stac import (
    USER_AGENT, canonical_sha256, compact_item,
    request_with_retry, select_representative_events,
)
from scripts.sentinel_window_plan import plan_windows

COLLECTION = "sentinel-2-l2a"
STAC_SEARCH = API_BASE.rstrip("/") + "/search"
SEGMENT_DAYS = 30
MAX_PAGES = 10
MAX_REQUESTS = 200
MAX_ITEMS_PER_EVENT = 15000
MAX_GET_URL_BYTES = 7500
EXPECTED_SNAPSHOT = "20261202T180727Z"
GRID = re.compile(r"MGRS-[0-9]{2}[A-Z]{3}")

# Fixed diagnostic labels: original exception messages and sensitive inputs never leave the runner.
DIAGNOSTIC_PHASES = frozenset({
    "frozen_report", "checked_cohort", "catalogue_preflight",
    "catalogue_contract", "window_plan", "positive_parity",
    "segment_inventory", "inventory_completeness", "screen_windows",
    "create_only_output",
})


class PilotFailure(RuntimeError):
    """Preserve the original exception class, but never its unsafe message."""

    def __init__(self, phase: str, cause: Exception, polygon: int | None = None):
        if phase not in DIAGNOSTIC_PHASES:
            raise ValueError("unapproved diagnostic phase")
        super().__init__("geographic metadata pilot failed closed")
        self.phase = phase
        self.error_type = type(cause).__name__
        self.polygon = polygon if type(polygon) is int and 1 <= polygon <= 5 else None
        self.reason = cause.reason if phase == "positive_parity" and isinstance(cause, PositiveControlFailure) else None
        self.footprint_class = (cause.footprint_class if phase == "positive_parity"
                                and isinstance(cause, PositiveControlFailure)
                                and cause.footprint_class in FOOTPRINT_CLASSES else None)


def guarded(phase: str, callback, *, polygon: int | None = None):
    """Attach sanitized phase context without exposing source exceptions."""
    try:
        return callback()
    except Exception as exc:
        raise PilotFailure(phase, exc, polygon) from None



def frozen_report(path: Path) -> dict:
    matches = []
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if member.filename.endswith(".json") and member.file_size <= 10_000_000:
                raw = archive.read(member)
                if hashlib.sha256(raw).hexdigest() == SOURCE_SHA:
                    matches.append(json.loads(raw))
    if len(matches) != 1:
        raise ValueError("frozen source digest not uniquely matched")
    report = matches[0]
    analyze_report(report)
    if report.get("source_snapshot_id") != EXPECTED_SNAPSHOT or len(report["events"]) != 5:
        raise ValueError("unexpected frozen cohort")
    return report


def checked_cohort(data_dir: Path, frozen: dict) -> list[dict]:
    prepared = prepare_events(data_dir)
    if (prepared.get("source_snapshot_id") != frozen["source_snapshot_id"]
            or prepared.get("source_state_sha256") != frozen["source_state_sha256"]):
        raise ValueError("archive head differs from frozen snapshot")
    current = select_representative_events(prepared["geojson"]["features"])
    for selected, original in zip(current, frozen["events"], strict=True):
        for key in ("event_id", "geometry_sha256", "provisional_anchor", "municipality", "incoming_date"):
            if selected.get(key) != original.get(key):
                raise ValueError("frozen event identity or geometry differs")
        if not original["sentinel"][COLLECTION]["items"]:
            raise ValueError("frozen positive control unavailable")
    return current


def segments(start: date, end: date) -> list[tuple[date, date]]:
    if end < start:
        raise ValueError("invalid segment interval")
    result = []
    current = start
    while current <= end:
        last = min(current + timedelta(days=SEGMENT_DAYS - 1), end)
        result.append((current, last))
        current = last + timedelta(days=1)
    if len(result) > 25:
        raise ValueError("segment budget exceeded")
    return result


def query(geometry: dict, first: date, last: date) -> dict:
    if last < first:
        raise ValueError("invalid query window")
    return {
        "collections": [COLLECTION],
        "datetime": f"{first.isoformat()}T00:00:00Z/{last.isoformat()}T23:59:59.999999Z",
        "intersects": geometry,
        "limit": 100,
        "fields": {"exclude": ["assets", "links"]},
    }


def _get_url(body: dict) -> str:
    params = {
        "collections": COLLECTION, "datetime": body["datetime"],
        "intersects": json.dumps(body["intersects"], separators=(",", ":"), sort_keys=True),
        "limit": str(body["limit"]), "fields": "-assets,-links",
    }
    url = requests.Request("GET", STAC_SEARCH, params=params).prepare().url
    if not url or len(url.encode("utf-8")) > MAX_GET_URL_BYTES:
        raise ValueError("GET geometry too large for bounded positive control")
    return url


def _check_url(url: str) -> None:
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.hostname != "stac.opensearch.dataspace.copernicus.eu"
            or parts.username or parts.password or parts.port is not None
            or parts.path != "/v1/search"):
        raise ValueError("STAC pagination URL outside approved search endpoint")


def fetch_page(session: requests.Session, method: str, url: str, body: dict | None,
               budget: dict) -> dict:
    _check_url(url)
    if method not in ("GET", "POST"):
        raise ValueError("unsupported STAC method")
    if budget["count"] >= MAX_REQUESTS:
        raise ValueError("global STAC request budget exceeded")
    budget["count"] += 1
    response = request_with_retry(session, method, url,
                                  json_body=body if method == "POST" else None)
    if response.is_redirect:
        raise ValueError("STAC redirect rejected")
    payload = response.json()
    if (not isinstance(payload, dict) or payload.get("type") != "FeatureCollection"
            or not isinstance(payload.get("features"), list)
            or not isinstance(payload.get("links"), list)):
        raise ValueError("invalid STAC FeatureCollection")
    for item in payload["features"]:
        if (not isinstance(item, dict) or not isinstance(item.get("id"), str)
                or not item["id"] or item.get("collection") != COLLECTION):
            raise ValueError("invalid STAC item identity or collection")
    return payload


def next_request(payload: dict, response_url: str, body: dict) -> tuple[str, str, dict | None] | None:
    links = [row for row in payload["links"]
             if isinstance(row, dict) and row.get("rel") == "next"]
    if len(links) > 1:
        raise ValueError("ambiguous STAC pagination")
    if not links:
        return None
    href = links[0].get("href")
    if not isinstance(href, str) or not href:
        raise ValueError("invalid STAC next link")
    url = urljoin(response_url, href)
    _check_url(url)
    method = str(links[0].get("method") or "GET").upper()
    if method not in ("GET", "POST"):
        raise ValueError("unsupported next method")
    next_body = links[0].get("body") if method == "POST" else None
    if method == "POST" and not isinstance(next_body, dict):
        # A POST next-link without a body must not silently repeat page one.
        raise ValueError("missing POST next-page body")
    return method, url, next_body


def fetch_segment(session: requests.Session, geometry: dict, first: date, last: date,
                  budget: dict) -> tuple[dict[str, dict], int]:
    body = query(geometry, first, last)
    method, url, page_body = "POST", STAC_SEARCH, body
    seen = set()
    scenes: dict[str, dict] = {}
    pages = 0
    while True:
        if pages >= MAX_PAGES:
            raise ValueError("pagination cap reached; inventory incomplete")
        fingerprint = (method, url, canonical_sha256(page_body))
        if fingerprint in seen:
            raise ValueError("pagination cycle")
        seen.add(fingerprint)
        payload = fetch_page(session, method, url, page_body, budget)
        pages += 1
        for item in payload["features"]:
            acquired = utc_datetime(item)
            if not first <= acquired.date() <= last:
                raise ValueError("STAC item outside segment")
            compact = compact_item(item, COLLECTION, geometry)
            identifier = item["id"]
            if identifier in scenes and scenes[identifier] != compact:
                raise ValueError("conflicting duplicate STAC item")
            scenes[identifier] = compact
        continuation = next_request(payload, url, body)
        if continuation is None:
            return scenes, pages
        method, url, page_body = continuation


def utc_datetime(item: dict) -> datetime:
    props = item.get("properties")
    raw = props.get("datetime") or props.get("start_datetime") if isinstance(props, dict) else None
    if not isinstance(raw, str):
        raise ValueError("missing acquisition timestamp")
    parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("naive acquisition timestamp")
    return parsed.astimezone(timezone.utc)


# Explicit reviewed failure reasons: no dynamic messages or raw source values.
POSITIVE_CONTROL_REASONS = frozenset({
    "no_frozen_scene", "invalid_frozen_timestamp", "get_query_length",
    "stac_response", "pagination_invalid", "first_page_truncated",
    "empty_post", "empty_get", "get_post_mismatch", "known_scene_absent",
    "missing_frozen_geometry_digest", "known_scene_timestamp_mismatch",
    "known_scene_geometry_missing", "known_scene_footprint_mismatch",
})


# Coarse, allowlisted classifications only: no numerical shape metrics or coordinate output.
FOOTPRINT_CLASSES = frozenset({
    "geometry_semantically_equal", "geometry_different_extent",
    "geometry_different_shape", "geometry_invalid_or_unreadable",
    "frozen_geometry_unavailable",
})


def footprint_discrepancy_class(current: dict, frozen_geometry: dict | None) -> str:
    """Classify in memory only. Never loosen the frozen JSON-digest invariant."""
    if not isinstance(frozen_geometry, dict):
        return "frozen_geometry_unavailable"
    try:
        current_shape = shape(current)
        old_shape = shape(frozen_geometry)
        if (current_shape.is_empty or old_shape.is_empty
                or not current_shape.is_valid or not old_shape.is_valid
                or current_shape.geom_type not in {"Polygon", "MultiPolygon"}
                or old_shape.geom_type not in {"Polygon", "MultiPolygon"}):
            return "geometry_invalid_or_unreadable"
        if current_shape.equals(old_shape):
            return "geometry_semantically_equal"
        if current_shape.bounds != old_shape.bounds:
            return "geometry_different_extent"
        return "geometry_different_shape"
    except Exception:
        return "geometry_invalid_or_unreadable"


def frozen_footprint_geometry(original_event: dict, known: dict) -> dict | None:
    """Only original frozen reports with retained footprint geometry can be compared."""
    # The historic report stores a SHA256 for the scene footprint, not its raw
    # geometry. Never reconstruct a digest as geometry or equate hashes with shapes.
    return known.get("geometry") if isinstance(known.get("geometry"), dict) else None


class PositiveControlFailure(ValueError):
    """Classify a positive-control invariant without persisting payload details."""

    def __init__(self, reason: str):
        if reason not in POSITIVE_CONTROL_REASONS:
            raise ValueError("unapproved positive-control reason")
        super().__init__("positive control failed")
        self.reason = reason
        self.footprint_class = None


def positive_parity(session: requests.Session, geometry: dict, original_event: dict,
                    budget: dict) -> str:
    original = original_event["sentinel"][COLLECTION]["items"]
    known = next((item for item in original if isinstance(item.get("item_id"), str)
                  and isinstance(item.get("acquired_at"), str)), None)
    if known is None:
        raise PositiveControlFailure("no_frozen_scene")
    try:
        day = utc_datetime({"properties": {"datetime": known["acquired_at"]}}).date()
    except Exception:
        raise PositiveControlFailure("invalid_frozen_timestamp") from None
    body = query(geometry, day, day)
    try:
        get_url = _get_url(body)
    except ValueError:
        raise PositiveControlFailure("get_query_length") from None
    try:
        post = fetch_page(session, "POST", STAC_SEARCH, body, budget)
        get = fetch_page(session, "GET", get_url, None, budget)
    except Exception:
        raise PositiveControlFailure("stac_response") from None
    try:
        truncated = next_request(post, STAC_SEARCH, body) or next_request(get, STAC_SEARCH, body)
    except Exception:
        raise PositiveControlFailure("pagination_invalid") from None
    if truncated:
        raise PositiveControlFailure("first_page_truncated")
    a = {item["id"] for item in post["features"]}
    b = {item["id"] for item in get["features"]}
    if not a:
        raise PositiveControlFailure("empty_post")
    if not b:
        raise PositiveControlFailure("empty_get")
    if a != b:
        raise PositiveControlFailure("get_post_mismatch")
    if known["item_id"] not in a:
        raise PositiveControlFailure("known_scene_absent")
    expected_geometry = known.get("geometry_sha256")
    if not isinstance(expected_geometry, str) or not expected_geometry:
        raise PositiveControlFailure("missing_frozen_geometry_digest")
    expected_time = utc_datetime({"properties": {"datetime": known["acquired_at"]}})
    for payload in (get, post):
        hit = next(item for item in payload["features"] if item["id"] == known["item_id"])
        try:
            actual_time = utc_datetime(hit)
        except Exception:
            raise PositiveControlFailure("known_scene_timestamp_mismatch") from None
        if actual_time != expected_time:
            raise PositiveControlFailure("known_scene_timestamp_mismatch")
        if not isinstance(hit.get("geometry"), dict):
            raise PositiveControlFailure("known_scene_geometry_missing")
        if canonical_sha256(hit["geometry"]) != expected_geometry:
            failure = PositiveControlFailure("known_scene_footprint_mismatch")
            failure.footprint_class = footprint_discrepancy_class(
                hit["geometry"], frozen_footprint_geometry(original_event, known))
            raise failure
    return known["item_id"]


def screened(items: list[dict], anchor: date, first: date, last: date) -> dict:
    before, after = [], []
    for item in items:
        coverage, cloud, grid = (item.get("event_polygon_coverage_percent"),
                                 item.get("cloud_cover_percent"), item.get("grid_code"))
        if not (item.get("spatial_coverage_status") == "measured"
                and type(coverage) in (float, int) and 99.99 <= coverage <= 100
                and type(cloud) in (float, int) and 0 <= cloud <= 20
                and isinstance(grid, str) and GRID.fullmatch(grid)):
            continue
        day = utc_datetime({"properties": {"datetime": item.get("acquired_at")}}).date()
        if not first <= day <= last or day == anchor:
            continue
        row = (cloud, day.isoformat(), grid, hashlib.sha256(item["item_id"].encode()).hexdigest())
        (before if day < anchor else after).append(row)
    pairs = [(a, b) for a in before for b in after if a[2] == b[2]]
    best = min(pairs, key=lambda p: (p[0][0] + p[1][0], p)) if pairs else None
    return {
        "before": len(before), "after": len(after), "pairs": len(pairs),
        "best": ([{"cloud": row[0], "date": row[1], "item_sha256": row[3]}
                  for row in best] if best else None),
    }


def run(data_dir: Path, archive: Path, session: requests.Session | None = None,
        as_of: date | None = None) -> dict:
    frozen = guarded("frozen_report", lambda: frozen_report(archive))
    events = guarded("checked_cohort", lambda: checked_cohort(data_dir, frozen))
    today = as_of or datetime.now(timezone.utc).date()
    raw_client = session or requests.Session()
    raw_client.headers.update({"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json"})
    client = _PacedSession(raw_client)
    catalogue = guarded(
        "catalogue_preflight", lambda: _catalogue_preflight(client, API_BASE.rstrip("/")))
    advertised = catalogue.get("_search_links") or []

    def check_contract():
        for method in ("GET", "POST"):
            if not any(row.get("method") == method and row.get("_url") == STAC_SEARCH
                       for row in advertised):
                raise ValueError("required canonical STAC Search method not advertised")

    guarded("catalogue_contract", check_contract)
    budget = {"count": 0}
    summaries = []

    for index, (event, original) in enumerate(zip(events, frozen["events"], strict=True), 1):
        def plan():
            anchor = date.fromisoformat(event["provisional_anchor"])
            eligible = [row for row in plan_windows(anchor, today) if row["status"] == "eligible"]
            if not eligible:
                raise ValueError("frozen event has no mature windows")
            first = min(date.fromisoformat(row["start"]) for row in eligible)
            last = max(date.fromisoformat(row["end"]) for row in eligible)
            return anchor, eligible, first, last

        anchor, eligible, first, last = guarded("window_plan", plan, polygon=index)
        known_id = guarded(
            "positive_parity",
            lambda: positive_parity(client, event["geometry"], original, budget),
            polygon=index)

        def inventory():
            scenes: dict[str, dict] = {}
            pages = 0
            parts = segments(first, last)
            for low, high in parts:
                found, page_count = fetch_segment(client, event["geometry"], low, high, budget)
                pages += page_count
                for identifier, item in found.items():
                    if identifier in scenes and scenes[identifier] != item:
                        raise ValueError("conflicting item across segments")
                    scenes[identifier] = item
                if len(scenes) > MAX_ITEMS_PER_EVENT:
                    raise ValueError("item inventory budget exceeded")
            return scenes, pages, parts

        scenes, pages, parts = guarded("segment_inventory", inventory, polygon=index)

        def check_complete():
            if known_id not in scenes:
                raise ValueError("known positive-control item missing from complete inventory")

        guarded("inventory_completeness", check_complete, polygon=index)

        def screen():
            rows = []
            for window in eligible:
                result = screened(list(scenes.values()), anchor,
                                  date.fromisoformat(window["start"]),
                                  date.fromisoformat(window["end"]))
                rows.append({"before_days": window["before_days"],
                             "after_days": window["after_days"], **result})
            return rows

        rows = guarded("screen_windows", screen, polygon=index)
        summaries.append({
            "polygon": index, "anchor": anchor.isoformat(),
            "spatial_get_post_control": "matched",
            "segments_complete": len(parts), "pages_complete": pages,
            "unique_scenes": len(scenes), "windows": rows,
        })
    return {
        "schema_version": 1, "status": "complete", "metadata_only": True,
        "source_snapshot_id": frozen["source_snapshot_id"], "as_of_utc": today.isoformat(),
        "mature_window_count": sum(len(row["windows"]) for row in summaries),
        "events": summaries,
        "safety": {"asset_requests": 0, "raster_downloads": 0,
                   "archive_modified": False, "azure_writes": 0,
                   "customer_publication": False, "raw_geometry_persisted": False,
                   "raw_item_ids_persisted": False, "request_bodies_persisted": False,
                   "response_bodies_persisted": False,
                   "logical_stac_requests": budget["count"],
                   "logical_stac_request_limit": MAX_REQUESTS},
        "interpretation": "catalogue_scene_metadata_only_no_forest_change_conclusion",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/national"))
    parser.add_argument("--frozen-archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run(args.data_dir, args.frozen_archive)
        def write_complete():
            with args.output.open("x", encoding="utf-8") as file:
                json.dump(report, file, ensure_ascii=False, indent=2)
                file.write("\n")
        guarded("create_only_output", write_complete)
        print(json.dumps({"status": "complete", "events": len(report["events"]),
                          "mature_windows": report["mature_window_count"]}))
        return 0
    except Exception as exc:
        # Never log raw request URLs, event IDs, item IDs, coordinates or response bodies.
        diagnostic = {
            "status": "failed_closed",
            "error_type": exc.error_type if isinstance(exc, PilotFailure) else type(exc).__name__,
            "phase": exc.phase if isinstance(exc, PilotFailure) else "unclassified",
        }
        if isinstance(exc, PilotFailure) and exc.polygon is not None:
            diagnostic["polygon_index"] = exc.polygon
        if isinstance(exc, PilotFailure) and exc.reason is not None:
            diagnostic["reason"] = exc.reason
        if isinstance(exc, PilotFailure) and exc.footprint_class is not None:
            diagnostic["footprint_class"] = exc.footprint_class
        print(json.dumps(diagnostic))
        return 2


if __name__ == "__main__":
    sys.exit(main())
