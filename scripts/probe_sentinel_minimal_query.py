#!/usr/bin/env python3
"""Bounded metadata-only CDSE STAC query-size diagnostics.

First sends a minimal collection+datetime query without intersects, separately
via advertised GET and POST. Then sends the same event query with progressively
simplified geometries. Geometry and request/response bodies remain in memory
only; only sizes, response fingerprints and safe transport classifications are
written to the report. No pagination or asset links are followed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import requests
from pyproj import Transformer
from shapely import transform as shapely_transform
from shapely.geometry import mapping, shape

from scripts.probe_sentinel_transport_contract import (
    COLLECTION, _PacedSession, _catalogue_preflight, _response_summary,
    transport_error_summary,
)
from scripts.probe_sentinel_item_search_retries import build_target_queries

NEW_API_BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1"
TIMEOUT = (15, 30)
USER_AGENT = "Skog-Sentinel-Minimal-Query-Diagnostic/1.0"
TO_METRES = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True).transform
TO_WGS84 = Transformer.from_crs("EPSG:6933", "EPSG:4326", always_xy=True).transform
SIMPLIFY_TOLERANCES_M = (100.0, 500.0, 2000.0)


def _request_shape(method: str, url: str, query: dict) -> dict:
    headers = {"Accept": "application/geo+json, application/json", "User-Agent": USER_AGENT}
    if method == "POST":
        headers["Content-Type"] = "application/json"
        prepared = requests.Request("POST", url, json=query, headers=headers).prepare()
    else:
        params = {
            "collections": ",".join(query["collections"]),
            "datetime": query["datetime"],
            "limit": str(query["limit"]),
        }
        if isinstance(query.get("intersects"), dict):
            params["intersects"] = json.dumps(query["intersects"], separators=(",", ":"))
        prepared = requests.Request("GET", url, params=params, headers=headers).prepare()
    body = prepared.body or b""
    return {
        "json_body_bytes": len(body if isinstance(body, bytes) else str(body).encode("utf-8")),
        "encoded_url_bytes": len(prepared.url.encode("utf-8")),
        "query_parameter_names": sorted(
            ["collections", "datetime", "limit"] +
            (["intersects"] if isinstance(query.get("intersects"), dict) else [])
        ) if method == "GET" else [],
        "geometry_coordinate_count": _coordinate_count(query.get("intersects")),
    }


def _coordinate_count(geometry):
    if not isinstance(geometry, dict):
        return 0
    def count(value):
        if isinstance(value, (list, tuple)):
            if len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
                return 1
            return sum(count(item) for item in value)
        return 0
    return count(geometry.get("coordinates"))


def _simplified_geometry(geometry: dict, tolerance_m: float) -> dict:
    original = shape(geometry)
    if original.is_empty or not original.is_valid or original.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("sample geometry is empty, invalid or not polygonal")
    projected = shapely_transform(original, TO_METRES, interleaved=False)
    simplified = projected.simplify(tolerance_m, preserve_topology=True)
    if simplified.is_empty or not simplified.is_valid or simplified.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("simplification did not produce a valid polygon")
    result = shapely_transform(simplified, TO_WGS84, interleaved=False)
    if not result.is_valid or result.is_empty:
        raise ValueError("transformed simplified geometry is invalid")
    return mapping(result)


def _probe(session, method: str, url: str, query: dict) -> dict:
    profile = _request_shape(method, url, query)
    headers = {"Accept": "application/geo+json, application/json", "User-Agent": USER_AGENT}
    kwargs = {"headers": headers, "timeout": TIMEOUT, "allow_redirects": False}
    if method == "POST":
        headers["Content-Type"] = "application/json"
        kwargs["json"] = query
    else:
        params = {
            "collections": ",".join(query["collections"]),
            "datetime": query["datetime"],
            "limit": str(query["limit"]),
        }
        if isinstance(query.get("intersects"), dict):
            params["intersects"] = json.dumps(query["intersects"], separators=(",", ":"))
        kwargs["params"] = params
    try:
        response = session.request(method, url, **kwargs)
        if response.is_redirect:
            return {"request_shape": profile, "outcome": "redirect_rejected",
                    "http_status": response.status_code}
        return {"request_shape": profile, **_response_summary(response)}
    except requests.RequestException as exc:
        return {"request_shape": profile, "outcome": "transport_error",
                "transport_error": transport_error_summary(exc)}


def run_diagnostics(query: dict, session=None, *, api_base=NEW_API_BASE, pace=True):
    if not isinstance(query, dict) or not isinstance(query.get("intersects"), dict):
        raise ValueError("one polygon query with intersects is required")
    client = session or requests.Session()
    if pace:
        client = _PacedSession(client)
    catalogue = _catalogue_preflight(client, api_base.rstrip("/"))
    links = catalogue.pop("_search_links")
    catalogue.pop("_landing", None)
    catalogue.pop("_landing_url", None)
    endpoints = {method: next((row["_url"] for row in links if row["method"] == method), None)
                 for method in ("GET", "POST")}
    minimal = {
        "collections": [COLLECTION],
        "datetime": query["datetime"],
        "limit": 1,
    }
    diagnostics = []
    for method in ("GET", "POST"):
        url = endpoints[method]
        diagnostics.append({
            "stage": "minimal_without_intersects", "method": method,
            "result": {"outcome": "not_advertised"} if not url else _probe(client, method, url, minimal),
        })
    for tolerance in SIMPLIFY_TOLERANCES_M:
        reduced = {**query, "intersects": _simplified_geometry(query["intersects"], tolerance), "limit": 1}
        for method in ("GET", "POST"):
            url = endpoints[method]
            diagnostics.append({
                "stage": "simplified_geometry", "tolerance_m": tolerance,
                "method": method,
                "result": {"outcome": "not_advertised"} if not url else _probe(client, method, url, reduced),
            })
    return {
        "schema_version": 1,
        "status": "complete",
        "catalogue": catalogue,
        "diagnostics": diagnostics,
        "interpretation_note": "complete means all bounded diagnostic attempts were recorded, not that STAC Search succeeded",
        "safety": {
            "metadata_only": True, "asset_requests": 0, "raster_downloads": 0,
            "quicklook_requests": 0, "pagination_requests": 0,
            "request_bodies_persisted": False, "response_bodies_persisted": False,
            "event_ids_persisted": False, "event_geometries_persisted": False,
            "asset_links_persisted": False, "raw_request_urls_persisted": False,
            "redirects_followed": 0, "archive_modified": False,
            "azure_writes": 0, "customer_publication": False,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--index", type=int, default=6)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        queries = build_target_queries(args.data_dir, (args.index, 9, 11))
        report = run_diagnostics(queries[0], pace=True)
        exit_code = 0
    except Exception as exc:
        report = {
            "schema_version": 1, "status": "failed_closed",
            "error_type": type(exc).__name__,
            "safety": {
                "metadata_only": True, "asset_requests": 0, "raster_downloads": 0,
                "quicklook_requests": 0, "pagination_requests": 0,
                "request_bodies_persisted": False, "response_bodies_persisted": False,
                "event_ids_persisted": False, "event_geometries_persisted": False,
                "asset_links_persisted": False, "raw_request_urls_persisted": False,
                "redirects_followed": 0, "archive_modified": False,
                "azure_writes": 0, "customer_publication": False,
            },
        }
        exit_code = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "diagnostic_count": len(report.get("diagnostics", [])),
                      "safety": report["safety"]}, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
