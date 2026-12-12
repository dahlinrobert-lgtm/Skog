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


def positive_parity(session: requests.Session, geometry: dict, original_event: dict,
                    budget: dict) -> str:
    original = original_event["sentinel"][COLLECTION]["items"]
    known = next((item for item in original if isinstance(item.get("item_id"), str)
                  and isinstance(item.get("acquired_at"), str)), None)
    if known is None:
        raise ValueError("no known original-scene positive control")
    day = utc_datetime({"properties": {"datetime": known["acquired_at"]}}).date()
    body = query(geometry, day, day)
    post = fetch_page(session, "POST", STAC_SEARCH, body, budget)
    get = fetch_page(session, "GET", _get_url(body), None, budget)
    if next_request(post, STAC_SEARCH, body) or next_request(get, STAC_SEARCH, body):
        raise ValueError("positive-control first page truncated")
    a = {item["id"] for item in post["features"]}
    b = {item["id"] for item in get["features"]}
    if not a or a != b or known["item_id"] not in a:
        raise ValueError("spatial GET/POST positive-control parity failed")
    expected_geometry = known.get("geometry_sha256")
    if not isinstance(expected_geometry, str) or not expected_geometry:
        raise ValueError("missing frozen scene footprint digest")
    expected_time = utc_datetime({"properties": {"datetime": known["acquired_at"]}})
    for payload in (get, post):
        hit = next(item for item in payload["features"] if item["id"] == known["item_id"])
        if (utc_datetime(hit) != expected_time or
                not isinstance(hit.get("geometry"), dict) or
                canonical_sha256(hit["geometry"]) != expected_geometry):
            raise ValueError("spatial positive-control footprint or acquisition mismatch")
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
    frozen = frozen_report(archive)
    events = checked_cohort(data_dir, frozen)
    today = as_of or datetime.now(timezone.utc).date()
    raw_client = session or requests.Session()
    raw_client.headers.update({"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json"})
    client = _PacedSession(raw_client)
    catalogue = _catalogue_preflight(client, API_BASE.rstrip("/"))
    advertised = catalogue.get("_search_links") or []
    for method in ("GET", "POST"):
        if not any(row.get("method") == method and row.get("_url") == STAC_SEARCH for row in advertised):
            raise ValueError("required canonical STAC Search method not advertised")
    budget = {"count": 0}
    summaries = []
    for index, (event, original) in enumerate(zip(events, frozen["events"], strict=True), 1):
        anchor = date.fromisoformat(event["provisional_anchor"])
        eligible = [row for row in plan_windows(anchor, today) if row["status"] == "eligible"]
        if not eligible:
            raise ValueError("frozen event has no mature windows")
        first = min(date.fromisoformat(row["start"]) for row in eligible)
        last = max(date.fromisoformat(row["end"]) for row in eligible)
        known_id = positive_parity(client, event["geometry"], original, budget)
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
        if known_id not in scenes:
            raise ValueError("known positive-control item missing from complete inventory")
        rows = []
        for window in eligible:
            result = screened(list(scenes.values()), anchor,
                              date.fromisoformat(window["start"]),
                              date.fromisoformat(window["end"]))
            rows.append({"before_days": window["before_days"],
                         "after_days": window["after_days"], **result})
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
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write("\n")
        print(json.dumps({"status": "complete", "events": len(report["events"]),
                          "mature_windows": report["mature_window_count"]}))
        return 0
    except Exception as exc:
        # Never log raw request URLs, event IDs, item IDs, coordinates or response bodies.
        print(json.dumps({"status": "failed_closed", "error_type": type(exc).__name__}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
