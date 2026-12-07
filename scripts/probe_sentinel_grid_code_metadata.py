#!/usr/bin/env python3
"""Read-only, two-pass CDSE STAC metadata probe for historical Sentinel-2 refs.

For each reference and each collection, compare a date-only search with a
schema-backed grid:code search. Only item metadata is retained; assets and
links are excluded and redirects are never followed.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date, datetime, time as day_time, timedelta, timezone
from pathlib import Path
from typing import Any

import requests

STAC_SEARCH = "https://stac.dataspace.copernicus.eu/v1/search"
COLLECTIONS = ("sentinel-2-l1c", "sentinel-2-l2a")
TIMEOUT = (15, 45)
USER_AGENT = "Skog-Sentinel-Grid-Code-Metadata-Probe/1.0"
PARSER_VERSION = "1.1.0"
LIMIT = 100
MAX_RETRIES = 2
MAX_RETRY_AFTER_SECONDS = 30

REFERENCE_IDS = (
    "S2AT33VWKL1C160721102059MS",
    "S2B170701102023T34VDR_S2MSI1C_170701102023",
    "S2A180624103022T34VDR_S2MSI1C_180624141219",
    "S2B_MSI_20190721T121512_A012389_T34VDR",
    "S2B_MSI_L1C_TL_MPS__20200625T123149_A017251_T34VDR",
)


def parse_reference(raw: str) -> dict[str, Any]:
    """Parse date/tile candidates while preserving the original identifier."""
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

    tile = tile_match.group(1) if tile_match else None
    return {
        "raw_reference": raw,
        "parser_version": PARSER_VERSION,
        "mission": raw[:3] if raw.startswith(("S2A", "S2B")) else None,
        "sensing_date_candidate": date_value.isoformat() if date_value else None,
        "mgrs_tile_candidate": tile,
        "grid_code_candidate": f"MGRS-{tile}" if tile else None,
        "name_pattern": pattern,
        "parse_status": "date_and_tile_candidate" if date_value and tile else (
            "date_candidate_only" if date_value else "unresolved"
        ),
    }


def _safe_item(item: dict[str, Any]) -> dict[str, Any]:
    """Keep only an explicit allowlist of item identity and spatial metadata."""
    props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    return {
        "item_id": item.get("id"),
        "collection": item.get("collection"),
        "datetime": props.get("datetime") or props.get("start_datetime"),
        "platform": props.get("platform"),
        "product_type": props.get("product:type"),
        "grid_code": props.get("grid:code"),
        "legacy_mgrs_tile": props.get("s2:mgrs_tile"),
        "processing_version": props.get("processing:version"),
        "published": props.get("published"),
        "bbox": item.get("bbox"),
        "geometry": item.get("geometry"),
    }


def _retry_delay(response: Any, retry_index: int) -> float:
    raw = response.headers.get("Retry-After") if response is not None else None
    if raw:
        try:
            return min(max(float(raw), 0.0), MAX_RETRY_AFTER_SECONDS)
        except (TypeError, ValueError):
            pass
    return min(2 ** retry_index, MAX_RETRY_AFTER_SECONDS)


def _post_search(session: requests.Session, body: dict[str, Any]) -> dict[str, Any]:
    """One logical POST with bounded 429 retries and sanitized outcomes."""
    attempts = 0
    while True:
        attempts += 1
        response = None
        try:
            response = session.post(
                STAC_SEARCH,
                json=body,
                timeout=TIMEOUT,
                allow_redirects=False,
            )
            if response.is_redirect:
                return {"status": "redirect_rejected", "http_status": response.status_code,
                        "attempts": attempts}
            if response.status_code == 429 and attempts <= MAX_RETRIES:
                time.sleep(_retry_delay(response, attempts - 1))
                continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("features"), list):
                return {"status": "unexpected_response_shape",
                        "http_status": response.status_code, "attempts": attempts}
            items = [_safe_item(item) for item in payload["features"] if isinstance(item, dict)]
            return {
                "status": "success",
                "http_status": response.status_code,
                "attempts": attempts,
                "candidate_count": len(items),
                "possibly_truncated": len(payload["features"]) >= LIMIT,
                "candidates": items,
            }
        except requests.RequestException as exc:
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            if status_code == 429 and attempts <= MAX_RETRIES:
                time.sleep(_retry_delay(getattr(exc, "response", None), attempts - 1))
                continue
            return {"status": "request_error", "http_status": status_code,
                    "error_type": type(exc).__name__, "attempts": attempts}
        except ValueError:
            return {"status": "non_json_response",
                    "http_status": getattr(response, "status_code", None),
                    "attempts": attempts}


def _query_body(collection: str, day: str, grid_code: str | None) -> dict[str, Any]:
    start = datetime.combine(date.fromisoformat(day), day_time.min, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    body: dict[str, Any] = {
        "collections": [collection],
        "datetime": f"{start.isoformat().replace('+00:00', 'Z')}/{end.isoformat().replace('+00:00', 'Z')}",
        "limit": LIMIT,
        "fields": {"exclude": ["assets", "links"]},
    }
    if grid_code:
        body["query"] = {"grid:code": {"eq": grid_code}}
    return body


def probe_reference(
    session: requests.Session,
    parsed: dict[str, Any],
    collections: tuple[str, ...] = COLLECTIONS,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "raw_reference": parsed["raw_reference"],
        "parsed": parsed,
        "collection_results": {},
        "status": "unresolved",
    }
    day = parsed.get("sensing_date_candidate")
    grid_code = parsed.get("grid_code_candidate")
    if not day or not grid_code:
        result["reason"] = "date_or_tile_not_unambiguously_parseable"
        return result

    all_ok = True
    for collection in collections:
        date_only = _post_search(session, _query_body(collection, day, None))
        grid_filtered = _post_search(session, _query_body(collection, day, grid_code))
        all_ok = all_ok and date_only["status"] == "success" and grid_filtered["status"] == "success"

        broad_items = date_only.get("candidates", [])
        filtered_items = grid_filtered.get("candidates", [])
        broad_ids = {item.get("item_id") for item in broad_items if item.get("item_id")}
        filtered_ids = {item.get("item_id") for item in filtered_items if item.get("item_id")}
        result["collection_results"][collection] = {
            "date_only": date_only,
            "grid_code_filter": grid_filtered,
            "filtered_ids_present_in_date_only": sorted(filtered_ids & broad_ids),
            "filtered_ids_missing_from_date_only": sorted(filtered_ids - broad_ids),
            "all_filtered_items_have_expected_grid_code": (
                all(item.get("grid_code") == grid_code for item in filtered_items)
                if filtered_items else None
            ),
        }
    result["status"] = "complete" if all_ok else "partial"
    return result


def collect_report(
    session: requests.Session,
    references: tuple[str, ...] = REFERENCE_IDS,
) -> dict[str, Any]:
    unique = list(dict.fromkeys(references))
    parsed = [parse_reference(raw) for raw in unique]
    results = [probe_reference(session, item) for item in parsed]
    logical_queries = sum(
        2 for item in results for _ in item.get("collection_results", {})
    )
    actual_requests = sum(
        outcome.get("attempts", 0)
        for item in results
        for collection in item.get("collection_results", {}).values()
        for outcome in (collection["date_only"], collection["grid_code_filter"])
    )
    all_complete = all(item["status"] == "complete" for item in results)
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "complete" if all_complete else "partial",
        "endpoint": STAC_SEARCH,
        "purpose": "Date-wide versus schema-backed MGRS grid-code item metadata comparison",
        "parser_version": PARSER_VERSION,
        "references_checked": len(results),
        "logical_item_queries": logical_queries,
        "actual_http_request_count": actual_requests,
        "collections_queried": list(COLLECTIONS),
        "limit_per_query": LIMIT,
        "results": results,
        "safety": {
            "asset_links_followed": 0,
            "asset_get_requests": 0,
            "quicklook_requests": 0,
            "raster_requests": 0,
            "azure_writes": 0,
            "redirects_followed": 0,
        },
        "match_policy": (
            "A query result is only a candidate. No reference is verified without "
            "independent confirmation of source identifier semantics, acquisition "
            "datetime, full Item ID and spatial coverage against the original polygon."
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
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
