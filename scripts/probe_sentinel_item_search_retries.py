#!/usr/bin/env python3
"""Metadata-only per-attempt diagnostics for Sentinel Item Search HTTP-200 HTML responses.

Uses the same bounded request/response fingerprinting code as the existing CDSE
search diagnostic. This module intentionally contains no event identifiers or
geometries; the manually selected event queries are supplied as a local input
only by a future controlled workflow step.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from datetime import date
import hashlib

import requests

from scripts.probe_cdse_stac_search import _request, _json_or_none, API_BASE, QUERY, SAFE_RESPONSE_HEADERS
from scripts.probe_sentinel_retrospective_l2a import (
    _event_date_window,
    _feature_id,
    _reported_date,
    select_representative_sample,
    stac_query_body,
)
from scripts.build_sentinel_reference_cohort import build_report
from scripts.completed_snapshot_store import read_latest_completed_archive



def run_item_search_retry_diagnostic(session=None, *, query=None, retry_count=3):
    """Fingerprint each safe HTTP attempt; never persist response payloads."""
    if retry_count < 0 or retry_count > 3:
        raise ValueError("retry_count must be between 0 and 3")
    client = session or requests.Session()
    request_body = query or QUERY
    if not isinstance(request_body, dict):
        raise ValueError("query must be an object")

    attempts = []
    url = API_BASE + "/search"
    for attempt in range(retry_count + 1):
        try:
            response = _request(client, "POST", url, body=request_body)
        except requests.RequestException as exc:
            attempts.append({"attempt": attempt + 1, "transport_error_type": type(exc).__name__})
            break

        content = response.content if isinstance(response.content, bytes) else b""
        summary = {
            "attempt": attempt + 1,
            "http_status": response.status_code,
            "content_type": str(response.headers.get("Content-Type", "unknown"))[:120],
            "response_bytes": len(content),
            "body_sha256": hashlib.sha256(content).hexdigest(),
            "safe_headers": {key: str(response.headers[key])[:200] for key in SAFE_RESPONSE_HEADERS if key in response.headers},
            "redirect_rejected": bool(response.is_redirect),
        }
        attempts.append(summary)
        if response.is_redirect:
            summary["outcome"] = "redirect_rejected"
            break
        if response.status_code != 200:
            summary["outcome"] = "non_200_response"
            break
        parsed = _json_or_none(response)
        if parsed is not None:
            summary["outcome"] = "json_object"
            summary["json_type"] = parsed.get("type")
            features = parsed.get("features")
            summary["feature_count"] = len(features) if isinstance(features, list) else None
            summary["has_next_link"] = any(
                isinstance(link, dict) and link.get("rel") == "next"
                for link in parsed.get("links", [])
            ) if isinstance(parsed.get("links"), list) else False
            break
        summary["outcome"] = "http_200_non_json"
        if attempt >= retry_count:
            break

    final = attempts[-1] if attempts else {}
    succeeded = final.get("outcome") == "json_object" and final.get("json_type") == "FeatureCollection"
    return {
        "status": "feature_collection_returned" if succeeded else "unresolved",
        "attempt_count": len(attempts),
        "attempts": attempts,
        "retry_limit": retry_count,
    }


def build_target_queries(data_dir: Path, indices: tuple[int, ...] = (6, 9, 11)) -> list[dict]:
    latest = json.loads((data_dir / "completed_latest.json").read_text(encoding="utf-8"))
    archive_name, collection = read_latest_completed_archive(data_dir / "snapshots")
    if not archive_name or not isinstance(collection, dict):
        raise RuntimeError("no complete reconstructable completed-harvest archive")
    base_report = build_report(latest, archive_name, collection)
    if base_report.get("status") != "candidate_inventory_complete":
        raise RuntimeError("completed-harvest candidate inventory is incomplete")
    features = {_feature_id(row): row for row in collection.get("features", [])}
    sample = select_representative_sample(base_report["candidate_records"])
    queries = []
    for index in indices:
        if index < 1 or index > len(sample):
            raise ValueError("sample index outside selected cohort")
        record = sample[index - 1]
        feature = features.get(str(record["source_record_id"]))
        if not isinstance(feature, dict) or not isinstance(feature.get("geometry"), dict):
            raise RuntimeError("selected record has no matching source polygon")
        anchor = _reported_date(record["reported_date_local"])
        queries.append(stac_query_body(feature["geometry"], anchor))
    return queries




def run_selected_diagnostics(queries: list[dict], session: requests.Session | None = None) -> dict:
    if len(queries) != 3 or any(not isinstance(query, dict) for query in queries):
        raise ValueError("exactly three query objects are required")
    client = session or requests.Session()
    rows = []
    for index, query in enumerate(queries, start=1):
        try:
            rows.append({
                "diagnostic_index": index,
                **run_item_search_retry_diagnostic(client, query=query),
            })
        except Exception as exc:
            rows.append({
                "diagnostic_index": index,
                "status": "failed_closed",
                "error_type": type(exc).__name__,
            })
    return {
        "schema_version": 1,
        "status": "complete" if all(row["status"] == "feature_collection_returned" for row in rows) else "partial",
        "diagnostics": rows,
        "safety": {
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "quicklook_requests": 0,
            "response_bodies_persisted": False,
            "event_ids_persisted": False,
            "event_geometries_persisted": False,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--indices", type=int, nargs=3, default=(6, 9, 11),
                        help="Three selected-sample indexes to diagnose (default: 6 9 11).")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        queries = build_target_queries(args.data_dir, tuple(args.indices))
        report = run_selected_diagnostics(queries)
    except Exception as exc:
        report = {
            "schema_version": 1,
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "safety": {
                "metadata_only": True,
                "asset_requests": 0,
                "raster_downloads": 0,
                "quicklook_requests": 0,
                "response_bodies_persisted": False,
                "event_ids_persisted": False,
                "event_geometries_persisted": False,
                "archive_modified": False,
                "azure_writes": 0,
                "customer_publication": False,
            },
        }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "diagnostic_count": len(report.get("diagnostics", [])),
                      "safety": report["safety"]}, ensure_ascii=False))
    return 0




if __name__ == "__main__":
    raise SystemExit(main())
