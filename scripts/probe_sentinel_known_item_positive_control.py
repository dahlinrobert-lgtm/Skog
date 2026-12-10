#!/usr/bin/env python3
"""Bounded metadata-only positive control for CDSE STAC Item Search.

Selects one known Sentinel-2 L2A item ID already present in scene_index.json,
then searches for that exact ID via advertised GET and POST. The ID and raw
request/response payloads remain in memory and are never written to the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import requests

from scripts.probe_sentinel_transport_contract import (
    _PacedSession, _catalogue_preflight, _response_summary,
    transport_error_summary,
)

API_BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1"
COLLECTION = "sentinel-2-l2a"
TIMEOUT = (15, 30)
USER_AGENT = "Skog-Sentinel-Known-Item-Positive-Control/1.0"


def select_known_item(scene_index_path: Path) -> tuple[str, str]:
    index = json.loads(scene_index_path.read_text(encoding="utf-8"))
    for item_id, metadata in index.items():
        if isinstance(metadata, dict) and metadata.get("collection") == COLLECTION:
            acquired = metadata.get("acquired_at")
            if isinstance(item_id, str) and item_id and isinstance(acquired, str):
                return item_id, acquired
    raise RuntimeError("no known Sentinel-2 L2A item in scene index")


def _probe(session, method: str, url: str, item_id: str) -> dict:
    query = {"collections": [COLLECTION], "ids": [item_id], "limit": 1}
    headers = {"Accept": "application/geo+json, application/json", "User-Agent": USER_AGENT}
    kwargs = {"headers": headers, "timeout": TIMEOUT, "allow_redirects": False}
    if method == "POST":
        headers["Content-Type"] = "application/json"
        kwargs["json"] = query
        request_bytes = len(json.dumps(query, separators=(",", ":")).encode("utf-8"))
        url_bytes = len(url.encode("utf-8"))
    else:
        params = {"collections": COLLECTION, "ids": item_id, "limit": "1"}
        kwargs["params"] = params
        prepared = requests.Request("GET", url, params=params).prepare()
        request_bytes = 0
        url_bytes = len(prepared.url.encode("utf-8"))
    try:
        response = session.request(method, url, **kwargs)
        summary = _response_summary(response)
        parsed = None
        if response.status_code == 200 and not response.is_redirect:
            try:
                parsed = response.json()
            except (ValueError, requests.RequestException):
                pass
        features = parsed.get("features") if isinstance(parsed, dict) else None
        ids = [row.get("id") for row in features if isinstance(row, dict)] if isinstance(features, list) else []
        summary.update({
            "request_body_bytes": request_bytes,
            "encoded_url_bytes": url_bytes,
            "feature_count": len(features) if isinstance(features, list) else None,
            "expected_item_returned": item_id in ids,
        })
        return summary
    except requests.RequestException as exc:
        return {
            "outcome": "transport_error",
            "transport_error": transport_error_summary(exc),
            "request_body_bytes": request_bytes,
            "encoded_url_bytes": url_bytes,
            "feature_count": None,
            "expected_item_returned": False,
        }


def run_positive_control(scene_index_path: Path, session=None, *, api_base=API_BASE, pace=True):
    item_id, acquired_at = select_known_item(scene_index_path)
    client = session or requests.Session()
    if pace:
        client = _PacedSession(client)
    catalogue = _catalogue_preflight(client, api_base.rstrip("/"))
    links = catalogue.pop("_search_links")
    catalogue.pop("_landing", None)
    catalogue.pop("_landing_url", None)
    endpoints = {
        method: next((row["_url"] for row in links if row["method"] == method), None)
        for method in ("GET", "POST")
    }
    diagnostics = []
    for method in ("GET", "POST"):
        url = endpoints[method]
        if not url:
            diagnostics.append({"method": method, "outcome": "not_advertised",
                                "expected_item_returned": False, "feature_count": None})
        else:
            diagnostics.append({"method": method, **_probe(client, method, url, item_id)})
    return {
        "schema_version": 1,
        "status": "positive_control_passed" if all(
            row.get("expected_item_returned") is True for row in diagnostics
        ) else "positive_control_not_confirmed",
        "catalogue": catalogue,
        "known_item": {"collection": COLLECTION, "acquired_at": acquired_at},
        "diagnostics": diagnostics,
        "safety": {
            "metadata_only": True, "asset_requests": 0, "raster_downloads": 0,
            "quicklook_requests": 0, "pagination_requests": 0,
            "redirects_followed": 0, "request_bodies_persisted": False,
            "response_bodies_persisted": False, "item_ids_persisted": False,
            "asset_links_persisted": False, "archive_modified": False,
            "azure_writes": 0, "customer_publication": False,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene-index", type=Path, default=Path("data/scene_index.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_positive_control(args.scene_index)
        code = 0
    except Exception as exc:
        report = {
            "schema_version": 1, "status": "failed_closed",
            "error_type": type(exc).__name__,
            "diagnostics": [],
            "safety": {
                "metadata_only": True, "asset_requests": 0, "raster_downloads": 0,
                "quicklook_requests": 0, "pagination_requests": 0,
                "redirects_followed": 0, "request_bodies_persisted": False,
                "response_bodies_persisted": False, "item_ids_persisted": False,
                "asset_links_persisted": False, "archive_modified": False,
                "azure_writes": 0, "customer_publication": False,
            },
        }
        code = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "diagnostic_count": len(report["diagnostics"]),
                      "safety": report["safety"]}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
