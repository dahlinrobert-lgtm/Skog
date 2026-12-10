#!/usr/bin/env python3
"""Metadata-only POST/GET transport comparison for selected Sentinel Item Search queries.

The three selected query geometries are reconstructed from the latest complete
completed-harvest archive and used only in memory. Reports contain response
fingerprints and safe metadata, never request URLs with query parameters,
request bodies, event identifiers, geometries, response bodies, or asset links.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

from scripts.probe_cdse_stac_search import (
    API_BASE,
    SAFE_RESPONSE_HEADERS,
    _approved_https_url,
    _json_or_none,
    _request,
)
from scripts.probe_sentinel_item_search_retries import build_target_queries


def _endpoint_label(url: str) -> dict[str, str]:
    parsed = urlsplit(url)
    return {"host": parsed.hostname or "unknown", "path": parsed.path or "/"}


def build_get_params(query: dict) -> dict[str, str]:
    """Translate the existing POST search body to equivalent STAC GET parameters."""
    if not isinstance(query, dict):
        raise ValueError("query must be an object")
    geometry = query.get("intersects")
    collections = query.get("collections")
    if not isinstance(geometry, dict) or not isinstance(collections, list) or not collections:
        raise ValueError("query is missing required intersects/collections values")
    fields = query.get("fields") if isinstance(query.get("fields"), dict) else {}
    excluded = fields.get("exclude", [])
    if not isinstance(excluded, list) or any(not isinstance(value, str) for value in excluded):
        raise ValueError("query fields.exclude must be a list of strings")
    params = {
        "collections": ",".join(str(value) for value in collections),
        "intersects": json.dumps(geometry, ensure_ascii=False, separators=(",", ":")),
    }
    if query.get("datetime") is not None:
        params["datetime"] = str(query["datetime"])
    if query.get("limit") is not None:
        params["limit"] = str(query["limit"])
    if excluded:
        params["fields"] = ",".join(f"-{value}" for value in excluded)
    return params


def _catalogue_preflight(session: requests.Session) -> dict:
    landing_url = API_BASE + "/"
    collection_url = API_BASE + "/collections/sentinel-2-l2a"
    landing_response = _request(session, "GET", landing_url)
    if landing_response.is_redirect or landing_response.status_code != 200:
        raise RuntimeError("STAC landing page preflight failed")
    landing = _json_or_none(landing_response)
    if not isinstance(landing, dict) or not isinstance(landing.get("links"), list):
        raise RuntimeError("STAC landing page is not a valid JSON Catalog")

    collection_response = _request(session, "GET", collection_url)
    if collection_response.is_redirect or collection_response.status_code != 200:
        raise RuntimeError("STAC collection preflight failed")
    collection = _json_or_none(collection_response)
    if not isinstance(collection, dict) or collection.get("id") != "sentinel-2-l2a":
        raise RuntimeError("STAC collection metadata did not match sentinel-2-l2a")

    search_links = []
    for link in landing["links"]:
        if not isinstance(link, dict) or link.get("rel") != "search":
            continue
        href = link.get("href")
        if not isinstance(href, str) or not href.strip():
            continue
        resolved = urljoin(landing_url, href)
        if not _approved_https_url(resolved):
            raise RuntimeError("advertised Search link is outside approved Copernicus STAC hosts")
        method = str(link.get("method") or "GET").upper()
        if method not in {"GET", "POST"}:
            continue
        search_links.append({"method": method, "url": resolved})
    if not search_links:
        raise RuntimeError("STAC landing page has no usable rel=search link")

    post_url = next((row["url"] for row in search_links if row["method"] == "POST"), None)
    get_url = next((row["url"] for row in search_links if row["method"] == "GET"), None)
    fallback_url = search_links[0]["url"]
    post_url = post_url or fallback_url
    get_url = get_url or fallback_url
    if not _approved_https_url(post_url) or not _approved_https_url(get_url):
        raise RuntimeError("resolved Search endpoint is outside approved Copernicus STAC hosts")

    return {
        "catalogue_id": landing.get("id"),
        "stac_version": landing.get("stac_version"),
        "collection_id": collection.get("id"),
        "search_link_methods": sorted({row["method"] for row in search_links}),
        "post_endpoint": _endpoint_label(post_url),
        "get_endpoint": _endpoint_label(get_url),
        "_post_url": post_url,
        "_get_url": get_url,
    }


def _fingerprint(response: requests.Response) -> dict:
    content = response.content if isinstance(response.content, bytes) else b""
    parsed = _json_or_none(response)
    if response.is_redirect:
        outcome = "redirect_rejected"
    elif response.status_code != 200:
        outcome = "non_200_response"
    elif parsed is None:
        outcome = "http_200_non_json"
    elif parsed.get("type") == "FeatureCollection" and isinstance(parsed.get("features"), list):
        outcome = "feature_collection"
    else:
        outcome = "json_other"
    summary = {
        "http_status": response.status_code,
        "content_type": str(response.headers.get("Content-Type", "unknown"))[:120],
        "response_bytes": len(content),
        "body_sha256": hashlib.sha256(content).hexdigest(),
        "safe_headers": {
            key: str(response.headers[key])[:200]
            for key in SAFE_RESPONSE_HEADERS if key in response.headers
        },
        "redirect_rejected": bool(response.is_redirect),
        "outcome": outcome,
    }
    if parsed is not None:
        features = parsed.get("features")
        summary["json_type"] = parsed.get("type")
        summary["feature_count"] = len(features) if isinstance(features, list) else None
        summary["has_next_link"] = any(
            isinstance(link, dict) and link.get("rel") == "next"
            for link in parsed.get("links", [])
        ) if isinstance(parsed.get("links"), list) else False
    return summary


def _request_profile(method: str) -> dict[str, str | None]:
    return {
        "accept": "application/geo+json, application/json",
        "content_type": "application/json" if method == "POST" else None,
    }


def run_transport_diagnostics(
    queries: list[dict],
    session: requests.Session | None = None,
    sample_indices: tuple[int, ...] = (6, 9, 11),
) -> dict:
    if len(queries) != 3 or any(not isinstance(query, dict) for query in queries):
        raise ValueError("exactly three query objects are required")
    if len(sample_indices) != 3:
        raise ValueError("exactly three sample indexes are required")
    client = session or requests.Session()
    catalogue = _catalogue_preflight(client)
    post_url = catalogue.pop("_post_url")
    get_url = catalogue.pop("_get_url")

    diagnostics = []
    for sample_index, query in zip(sample_indices, queries):
        row = {"sample_index": sample_index}
        for method, url in (("POST", post_url), ("GET", get_url)):
            try:
                if method == "POST":
                    response = _request(client, method, url, body=query)
                else:
                    response = _request(client, method, url, params=build_get_params(query))
                row[method.lower()] = {
                    "request_headers": _request_profile(method),
                    "endpoint": _endpoint_label(url),
                    **_fingerprint(response),
                }
            except requests.RequestException as exc:
                row[method.lower()] = {
                    "request_headers": _request_profile(method),
                    "endpoint": _endpoint_label(url),
                    "transport_error_type": type(exc).__name__,
                }
            except Exception as exc:
                row[method.lower()] = {
                    "request_headers": _request_profile(method),
                    "endpoint": _endpoint_label(url),
                    "error_type": type(exc).__name__,
                }
        diagnostics.append(row)

    return {
        "schema_version": 1,
        "status": "complete" if len(diagnostics) == 3 else "partial",
        "catalogue": catalogue,
        "diagnostics": diagnostics,
        "safety": {
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "quicklook_requests": 0,
            "request_bodies_persisted": False,
            "response_bodies_persisted": False,
            "event_ids_persisted": False,
            "event_geometries_persisted": False,
            "asset_links_persisted": False,
            "redirects_followed": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--indices", type=int, nargs=3, default=(6, 9, 11))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        queries = build_target_queries(args.data_dir, tuple(args.indices))
        report = run_transport_diagnostics(queries, sample_indices=tuple(args.indices))
        exit_code = 0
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
                "request_bodies_persisted": False,
                "response_bodies_persisted": False,
                "event_ids_persisted": False,
                "event_geometries_persisted": False,
                "asset_links_persisted": False,
                "redirects_followed": 0,
                "archive_modified": False,
                "azure_writes": 0,
                "customer_publication": False,
            },
        }
        exit_code = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "diagnostic_count": len(report.get("diagnostics", [])),
        "safety": report["safety"],
    }, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
