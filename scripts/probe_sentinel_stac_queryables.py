#!/usr/bin/env python3
"""Read-only inventory of Copernicus Sentinel-2 STAC queryables and collection metadata.

The only permitted requests are fixed GETs to the public CDSE STAC root,
two collection documents, and their two queryables endpoints. No links are
followed; assets, thumbnails, quicklooks and rasters are never requested.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

ROOT = "https://stac.dataspace.copernicus.eu/v1"
COLLECTIONS = ("sentinel-2-l1c", "sentinel-2-l2a")
TIMEOUT = (15, 45)
USER_AGENT = "Skog-Sentinel-STAC-Queryables-Diagnostic/1.0"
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


def get_json(session: requests.Session, url: str) -> tuple[int, dict[str, Any] | None, str | None]:
    if not allowed_url(url):
        raise ValueError("Request URL is outside the fixed STAC metadata allowlist")
    response = session.get(url, timeout=TIMEOUT, allow_redirects=False)
    if response.is_redirect:
        return response.status_code, None, "redirect_rejected"
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError:
        return response.status_code, None, "non_json_response"
    if not isinstance(payload, dict):
        return response.status_code, None, "unexpected_json_shape"
    return response.status_code, payload, None


def schema_properties(payload: dict[str, Any]) -> dict[str, Any]:
    properties = payload.get("properties")
    if isinstance(properties, dict):
        return properties
    # Some STAC implementations wrap queryables in a JSON Schema $defs object.
    defs = payload.get("$defs")
    if isinstance(defs, dict):
        for value in defs.values():
            if isinstance(value, dict) and isinstance(value.get("properties"), dict):
                return value["properties"]
    return {}


def collect(session: requests.Session) -> dict[str, Any]:
    targets = {"root": f"{ROOT}"}
    for collection in COLLECTIONS:
        targets[f"{collection}_collection"] = f"{ROOT}/collections/{collection}"
        targets[f"{collection}_queryables"] = f"{ROOT}/collections/{collection}/queryables"

    raw: dict[str, Any] = {}
    status: dict[str, Any] = {}
    for key, url in targets.items():
        code, payload, error = get_json(session, url)
        status[key] = {"url": url, "http_status": code, "error": error}
        if payload is not None:
            raw[key] = payload

    collections_report: dict[str, Any] = {}
    for collection in COLLECTIONS:
        key = f"{collection}_queryables"
        payload = raw.get(key, {})
        props = schema_properties(payload)
        collections_report[collection] = {
            "queryables_schema_available": bool(payload),
            "properties_count": len(props),
            "fields_of_interest": {
                field: (field in props) for field in FIELDS_OF_INTEREST
            },
            "available_property_names": sorted(props),
            "collection_metadata_available": f"{collection}_collection" in raw,
        }

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "complete" if len(raw) == len(targets) else "partial",
        "purpose": "Read-only STAC root, collection and queryables metadata inventory",
        "request_count": len(targets),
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
            "Field presence is reported from each collection's returned JSON Schema. "
            "No field is assumed queryable unless present in that collection schema. "
            "This diagnostic does not search for items or verify historical references."
        ),
    }, raw


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    report, raw = collect(session)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in raw.items():
        (args.output_dir / f"{name}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    (args.output_dir / "queryables-diagnostic-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
