#!/usr/bin/env python3
"""Bounded read-only STAC comparison of temporal, bbox and polygon filters.

This diagnostic uses a *completed-harvest* reference polygon (sample 6), NOT
one of the five planned-harvest polygons. It is a transport/filter isolation
step, not satellite change detection. Never persist geometry, feature IDs,
query bodies, raw URLs, assets, or STAC response bodies.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import requests
from shapely.geometry import shape

from scripts.probe_cdse_stac_search import API_BASE, _request
from scripts.probe_sentinel_item_search_retries import build_target_queries
from scripts.probe_sentinel_geographic_size_series import _simplified_geometry
from scripts.probe_sentinel_transport_contract import (
    COLLECTION, _PacedSession, _catalogue_preflight, _response_summary,
    transport_error_summary,
)

MAX_ITEM_SEARCH_REQUESTS = 6
LIMIT = 1
FIELDS = {"exclude": ["assets", "links"]}


def _scoped_queries(source: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    if not isinstance(source, dict) or source.get("collections") != [COLLECTION]:
        raise ValueError("a Sentinel-2 L2A query is required")
    if not isinstance(source.get("datetime"), str) or "/" not in source["datetime"]:
        raise ValueError("a bounded datetime interval is required")
    if any(key in source for key in ("ids", "filter", "bbox")):
        raise ValueError("unexpected query constraint")
    geometry = source.get("intersects")
    if not isinstance(geometry, dict):
        raise ValueError("a source intersects polygon is required")
    polygon = shape(geometry)
    if polygon.is_empty or not polygon.is_valid or polygon.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("invalid or nonpolygonal source geometry")
    west, south, east, north = polygon.bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("source polygon must be valid WGS84")
    common = {"collections": [COLLECTION], "datetime": source["datetime"],
              "fields": {"exclude": ["assets", "links"]}, "limit": LIMIT}
    return [
        ("datetime_only", dict(common)),
        ("bbox_datetime", {**common, "bbox": [west, south, east, north]}),
        ("simplified_2m_datetime", {**common, "intersects": _simplified_geometry(geometry, 2.0)}),
    ]


def _get_params(query: dict[str, Any]) -> dict[str, str]:
    params = {"collections": ",".join(query["collections"]),
              "datetime": query["datetime"], "limit": str(query["limit"]),
              "fields": "-assets,-links"}
    if "bbox" in query:
        params["bbox"] = ",".join(str(v) for v in query["bbox"])
    if "intersects" in query:
        params["intersects"] = json.dumps(query["intersects"], separators=(",", ":"))
    return params


def _safety(attempted=0):
    return {"metadata_only": True,
            "item_search_requests_attempted": attempted,
            "item_search_requests_max": MAX_ITEM_SEARCH_REQUESTS,
            "asset_requests": 0, "raster_downloads": 0, "quicklook_requests": 0,
            "pagination_requests": 0, "redirects_followed": 0,
            "request_bodies_persisted": False, "response_bodies_persisted": False,
            "event_geometries_persisted": False, "event_ids_persisted": False,
            "item_ids_persisted": False, "asset_links_persisted": False,
            "archive_modified": False, "azure_writes": 0, "customer_publication": False}


def run_isolation(source: dict[str, Any], session=None, *, api_base=API_BASE, pace=True):
    queries = _scoped_queries(source)
    client = session or requests.Session()
    if pace:
        client = _PacedSession(client)
    catalogue = _catalogue_preflight(client, api_base.rstrip("/"))
    links = catalogue.pop("_search_links")
    catalogue.pop("_landing", None)
    catalogue.pop("_landing_url", None)
    endpoints = {method: next((row["_url"] for row in links if row["method"] == method), None)
                 for method in ("GET", "POST")}
    if not all(endpoints.values()):
        raise RuntimeError("both advertised GET and POST Search methods are required")

    rows = []
    for variant, query in queries:
        results = []
        for method in ("GET", "POST"):
            try:
                if method == "GET":
                    response = _request(client, method, endpoints[method], params=_get_params(query))
                else:
                    response = _request(client, method, endpoints[method], body=query)
                summary = _response_summary(response)
            except requests.RequestException as exc:
                summary = {"outcome": "transport_error", "transport_error": transport_error_summary(exc)}
            results.append({"method": method, **summary})
        rows.append({"variant": variant,
                     "get": results[0], "post": results[1],
                     "comparable_feature_counts": (
                         results[0].get("feature_count") == results[1].get("feature_count")
                         if all(r.get("outcome") == "feature_collection" for r in results)
                         else None)})
    return {"schema_version": 1,
            "status": "complete",  # all experiments recorded, NOT all requests valid
            "sample_semantics": "completed_harvest_reference_not_planned_notification",
            "comparison": rows,
            "interpretation": "metadata_only_diagnostic; never infer no imagery or no change from zero features",
            "safety": _safety(6)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--sample-index", type=int, default=6)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        source = build_target_queries(args.data_dir, (args.sample_index,))[0]
        report = run_isolation(source)
        status = 0
    except Exception as exc:
        report = {"schema_version": 1, "status": "failed_closed",
                  "error_type": type(exc).__name__, "safety": _safety()}
        status = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "safety": report["safety"]}))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
