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

from scripts.probe_cdse_stac_search import run_item_search_retry_diagnostic
from scripts.probe_sentinel_retrospective_l2a import (
    _event_date_window,
    _feature_id,
    _reported_date,
    select_representative_sample,
    stac_query_body,
)
from scripts.build_sentinel_reference_cohort import build_report
from scripts.completed_snapshot_store import read_latest_completed_archive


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
        rows.append({
            "diagnostic_index": index,
            **run_item_search_retry_diagnostic(client, query=query),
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
    queries = build_target_queries(args.data_dir, tuple(args.indices))
    report = run_selected_diagnostics(queries)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "diagnostic_count": len(report["diagnostics"]),
                      "safety": report["safety"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
