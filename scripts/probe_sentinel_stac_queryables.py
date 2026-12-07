#!/usr/bin/env python3
"""Read-only inventory of Copernicus Sentinel-2 STAC queryables and collection metadata.

Only five fixed metadata endpoints are permitted. Requests never follow redirects;
assets, thumbnails, quicklooks, items and rasters are never requested.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

import requests

ROOT = "https://stac.dataspace.copernicus.eu/v1"
COLLECTIONS = ("sentinel-2-l1c", "sentinel-2-l2a")
TIMEOUT = (15, 45)
USER_AGENT = "Skog-Sentinel-STAC-Queryables-Diagnostic/1.1"
MAX_429_RETRIES = 2
MAX_RETRY_AFTER_SECONDS = 30
FIELDS_OF_INTEREST = (
    "s2:mgrs_tile",
    "grid:code",
    "datetime",
    "platform",
    "product:type",
    "processing:level",
)


def allowed_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "stac.dataspace.copernicus.eu":
        return False
    allowed_paths = {
        "/v1",
        *(f"/v1/collections/{collection}" for collection in COLLECTIONS),
        *(f"/v1/collections/{collection}/queryables" for collection in COLLECTIONS),
    }
    return parsed.path in allowed_paths and not parsed.query and not parsed.fragment


def retry_delay(value: str | None, retry_number: int) -> float:
    """Return a bounded delay; never trust an unbounded server Retry-After value."""
    fallback = float(2 ** retry_number)
    if not value:
        return fallback
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        try:
            target = parsedate_to_datetime(value)
            if target.tzinfo is None:
                target = target.replace(tzinfo=timezone.utc)
            seconds = (target - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            seconds = fallback
    return min(MAX_RETRY_AFTER_SECONDS, max(0.0, seconds))


def get_json(
    session: requests.Session,
    url: str,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int | None, dict[str, Any] | None, str | None, int]:
    if not allowed_url(url):
        raise ValueError("Request URL is outside the fixed STAC metadata allowlist")

    attempts = 0
    while True:
        attempts += 1
        try:
            response = session.get(url, timeout=TIMEOUT, allow_redirects=False)
        except requests.Timeout:
            return None, None, "timeout", attempts
        except requests.RequestException:
            return None, None, "request_error", attempts

        code = response.status_code
        if 300 <= code < 400:
            return code, None, "redirect_rejected", attempts
        if code == 429:
            if attempts <= MAX_429_RETRIES:
                sleep_fn(retry_delay(response.headers.get("Retry-After"), attempts))
                continue
            return code, None, "http_429", attempts
        if code < 200 or code >= 300:
            return code, None, f"http_{code}", attempts
        try:
            payload = response.json()
        except ValueError:
            return code, None, "non_json_response", attempts
        if not isinstance(payload, dict):
            return code, None, "unexpected_json_shape", attempts
        return code, payload, None, attempts


def schema_properties(payload: dict[str, Any]) -> dict[str, Any]:
    properties = payload.get("properties")
    if isinstance(properties, dict):
        return properties
    defs = payload.get("$defs")
    if isinstance(defs, dict):
        for value in defs.values():
            if isinstance(value, dict) and isinstance(value.get("properties"), dict):
                return value["properties"]
    return {}


def build_report(
    status: dict[str, Any],
    raw: dict[str, Any],
    actual_request_count: int,
) -> dict[str, Any]:
    targets_count = 5
    collections_report: dict[str, Any] = {}
    for collection in COLLECTIONS:
        key = f"{collection}_queryables"
        payload = raw.get(key, {})
        props = schema_properties(payload)
        collections_report[collection] = {
            "queryables_schema_available": bool(payload),
            "properties_count": len(props),
            "fields_of_interest": {field: field in props for field in FIELDS_OF_INTEREST},
            "available_property_names": sorted(props),
            "collection_metadata_available": f"{collection}_collection" in raw,
        }

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "complete" if len(status) == targets_count and all(
            item["error"] is None for item in status.values()
        ) else "partial",
        "purpose": "Read-only STAC root, collection and queryables metadata inventory",
        "request_count": targets_count,
        "actual_http_request_count": actual_request_count,
        "requests": status,
        "collections": collections_report,
        "safety": {
            "asset_urls_followed": 0,
            "asset_get_requests": 0,
            "thumbnail_or_quicklook_requests": 0,
            "raster_requests": 0,
            "azure_writes": 0,
            "item_search_requests": 0,
            "redirects_followed": 0,
        },
        "interpretation": (
            "Field presence is reported only from each collection's returned JSON Schema. "
            "A partial run is diagnostic evidence only and must not be treated as a "
            "complete schema inventory. No item search or historical reference verification "
            "is performed."
        ),
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def collect(
    session: requests.Session,
    output_dir: Path | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[dict[str, Any], dict[str, Any]]:
    targets = {"root": ROOT}
    for collection in COLLECTIONS:
        targets[f"{collection}_collection"] = f"{ROOT}/collections/{collection}"
        targets[f"{collection}_queryables"] = f"{ROOT}/collections/{collection}/queryables"

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)

    raw: dict[str, Any] = {}
    status: dict[str, Any] = {}
    actual_request_count = 0
    for key, url in targets.items():
        code, payload, error, attempts = get_json(session, url, sleep_fn=sleep_fn)
        actual_request_count += attempts
        status[key] = {
            "url": url,
            "http_status": code,
            "error": error,
            "attempts": attempts,
        }
        if payload is not None:
            raw[key] = payload
            if output_dir is not None:
                write_json(output_dir / f"{key}.json", payload)

        # Persist progress after every endpoint, including failures.
        report = build_report(status, raw, actual_request_count)
        if output_dir is not None:
            write_json(output_dir / "queryables-diagnostic-report.json", report)

    return build_report(status, raw, actual_request_count), raw


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    report, _ = collect(session, output_dir=args.output_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
