#!/usr/bin/env python3
"""Read-only Copernicus STAC metadata probe for historical Skogsstyrelsen image refs.

Only POSTs to the fixed STAC /search endpoint. It never follows STAC links,
reads item assets, downloads quicklooks, or requests raster data.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

STAC_SEARCH = "https://stac.dataspace.copernicus.eu/v1/search"
COLLECTIONS = ("sentinel-2-l1c", "sentinel-2-l2a")
TIMEOUT = (15, 45)
USER_AGENT = "Skog-Sentinel-Historical-Metadata-Probe/1.0"
PARSER_VERSION = "1.0.0"

REFERENCE_IDS = (
    "S2AT33VWKL1C160721102059MS",
    "S2B170701102023T34VDR_S2MSI1C_170701102023",
    "S2A180624103022T34VDR_S2MSI1C_180624141219",
    "S2B_MSI_20190721T121512_A012389_T34VDR",
    "S2B_MSI_L1C_TL_MPS__20200625T123149_A017251_T34VDR",
)


def parse_reference(raw: str) -> dict[str, Any]:
    """Parse explicit date/tile patterns without modifying the source value."""
    tile_match = re.search(r"T(\d{2}[A-Z]{3})", raw)
    iso_match = re.search(r"(20\d{6})T(\d{6})", raw)
    compact_match = re.search(r"L1C(\d{6})(\d{6})", raw)
    legacy_match = re.match(r"S2[AB](?:T\d{2}[A-Z]{3})?(\d{6})(\d{6})", raw)

    if iso_match:
        date_text, time_text = iso_match.groups()
        date_value = datetime.strptime(date_text + time_text, "%Y%m%d%H%M%S").date()
        pattern = "YYYYMMDDTHHMMSS"
    elif compact_match:
        date_text, time_text = compact_match.groups()
        date_value = datetime.strptime("20" + date_text + time_text, "%Y%m%d%H%M%S").date()
        pattern = "YYMMDDHHMMSS_after_L1C"
    elif legacy_match:
        date_text, time_text = legacy_match.groups()
        date_value = datetime.strptime("20" + date_text + time_text, "%Y%m%d%H%M%S").date()
        pattern = "YYMMDDHHMMSS_after_mission_or_tile"
    else:
        date_value = None
        pattern = "unparsed"

    return {
        "raw_reference": raw,
        "parser_version": PARSER_VERSION,
        "mission": raw[:3] if raw.startswith(("S2A", "S2B")) else None,
        "sensing_date_candidate": date_value.isoformat() if date_value else None,
        "mgrs_tile_candidate": tile_match.group(1) if tile_match else None,
        "name_pattern": pattern,
        "parse_status": "date_and_tile_candidate" if date_value and tile_match else (
            "date_candidate_only" if date_value else "unresolved"
        ),
    }


def _safe_item(item: dict[str, Any]) -> dict[str, Any]:
    props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    return {
        "item_id": item.get("id"),
        "collection": item.get("collection"),
        "datetime": props.get("datetime") or props.get("start_datetime"),
        "created": props.get("created"),
        "updated": props.get("updated"),
        "platform": props.get("platform"),
        "instruments": props.get("instruments"),
        "constellation": props.get("constellation"),
        "mgrs_tile": props.get("s2:mgrs_tile"),
        "processing_level": props.get("processing:level"),
        "proj_epsg": props.get("proj:epsg"),
        "cloud_cover": props.get("eo:cloud_cover"),
        "bbox": item.get("bbox"),
        "geometry": item.get("geometry"),
    }


def search_reference(
    session: requests.Session,
    parsed: dict[str, Any],
    collections: tuple[str, ...] = COLLECTIONS,
) -> dict[str, Any]:
    day = parsed.get("sensing_date_candidate")
    tile = parsed.get("mgrs_tile_candidate")
    result: dict[str, Any] = {
        "raw_reference": parsed["raw_reference"],
        "parsed": parsed,
        "status": "unresolved",
        "collections_queried": list(collections),
        "candidate_count": 0,
        "candidates": [],
        "possibly_truncated": False,
    }
    if not day or not tile:
        result["reason"] = "date_or_tile_not_unambiguously_parseable"
        return result

    start = datetime.combine(date.fromisoformat(day), time.min, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    body = {
        "collections": list(collections),
        "datetime": f"{start.isoformat().replace('+00:00', 'Z')}/{end.isoformat().replace('+00:00', 'Z')}",
        "limit": 100,
        "query": {"s2:mgrs_tile": {"eq": tile}},
        "fields": {"exclude": ["assets", "links"]},
    }
    try:
        response = session.post(
            STAC_SEARCH,
            json=body,
            timeout=TIMEOUT,
            allow_redirects=False,
        )
        if response.is_redirect:
            result["status"] = "request_rejected_redirect"
            result["http_status"] = response.status_code
            return result
        result["http_status"] = response.status_code
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        result["status"] = "request_error"
        result["error_type"] = type(exc).__name__
        return result
    except ValueError:
        result["status"] = "non_json_response"
        return result

    if not isinstance(payload, dict) or not isinstance(payload.get("features"), list):
        result["status"] = "unexpected_response_shape"
        return result

    features = payload["features"]
    candidates = [_safe_item(item) for item in features if isinstance(item, dict)]
    result["candidate_count"] = len(candidates)
    result["candidates"] = candidates
    result["possibly_truncated"] = len(features) >= body["limit"]
    if len(candidates) == 1 and not result["possibly_truncated"]:
        result["status"] = "candidate"
    elif len(candidates) > 1 or result["possibly_truncated"]:
        result["status"] = "ambiguous"
    else:
        result["status"] = "unresolved"
        result["reason"] = "no_stac_items_returned_for_date_tile_and_collections"
    return result


def collect_report(
    session: requests.Session,
    references: tuple[str, ...] = REFERENCE_IDS,
) -> dict[str, Any]:
    unique = list(dict.fromkeys(references))
    results = [search_reference(session, parse_reference(raw)) for raw in unique]
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "metadata_probe_complete",
        "endpoint": STAC_SEARCH,
        "purpose": "Historical Sentinel-2 STAC item metadata only",
        "parser_version": PARSER_VERSION,
        "references_checked": len(results),
        "results": results,
        "asset_links_followed": 0,
        "asset_get_requests": 0,
        "quicklook_requests": 0,
        "raster_requests": 0,
        "azure_writes": 0,
        "match_policy": (
            "A single result is only a candidate. No result is verified without "
            "independent confirmation of source identifier semantics and spatial "
            "coverage against the original reference polygon."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/geo+json, application/json",
    })
    report = collect_report(session)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
