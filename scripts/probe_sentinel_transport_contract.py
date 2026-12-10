#!/usr/bin/env python3
"""Metadata-only diagnostics for the advertised CDSE STAC Search contract.

The probe inspects the catalogue's rel=search and rel=service-desc links,
summarizes the OpenAPI GET/POST contract, measures request-shape metadata, and
compares three bounded queries against the new endpoint. One POST control query
is sent to the still-supported legacy endpoint. Query geometries and payloads
remain in memory only; reports never contain URLs with query strings, bodies,
event identifiers, geometries, item payloads, or asset links.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

from scripts.probe_cdse_stac_search import (
    API_BASE,
    ALLOWED_HOSTS,
    SAFE_RESPONSE_HEADERS,
    _approved_https_url,
    _json_or_none,
    _request,
)
from scripts.probe_sentinel_item_search_retries import build_target_queries

LEGACY_API_BASE = os.environ.get(
    "COPERNICUS_STAC_LEGACY_API_BASE_URL",
    "https://stac.dataspace.copernicus.eu/v1",
).rstrip("/")
COLLECTION = "sentinel-2-l2a"
TIMEOUT = (15, 30)
MIN_REQUEST_INTERVAL_SECONDS = 1.1
OPAQUE_ID_HEADERS = {"x-request-id", "x-correlation-id", "cf-ray", "x-azure-ref"}
SAFE_HEADERS = set(SAFE_RESPONSE_HEADERS) | {
    "content-type", "x-cache", "x-cache-hits", "x-envoy-upstream-service-time",
    "x-amz-cf-pop", "ratelimit-limit", "ratelimit-remaining", "ratelimit-reset",
    "x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-reset",
}


class _PacedSession:
    """Apply a conservative unauthenticated request cadence to the live probe."""

    def __init__(self, delegate, interval: float = MIN_REQUEST_INTERVAL_SECONDS):
        self._delegate = delegate
        self._interval = interval
        self._last_request = None

    def request(self, method, url, **kwargs):
        now = time.monotonic()
        if self._last_request is not None:
            wait = self._interval - (now - self._last_request)
            if wait > 0:
                time.sleep(wait)
        self._last_request = time.monotonic()
        return self._delegate.request(method, url, **kwargs)


def endpoint_label(url: str) -> dict[str, str]:
    parsed = urlsplit(url)
    return {"host": parsed.hostname or "unknown", "path": parsed.path or "/"}


def _safe_header_summary(headers) -> dict:
    result = {}
    for key, value in headers.items():
        name = str(key).lower()
        if name not in SAFE_HEADERS:
            continue
        value = str(value)[:200]
        if name in OPAQUE_ID_HEADERS:
            result[name + "_sha256"] = hashlib.sha256(value.encode("utf-8")).hexdigest()
        else:
            result[name] = value
    return result


def _response_summary(response: requests.Response) -> dict:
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
        "safe_headers": _safe_header_summary(response.headers),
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


def _exception_nodes(exc: BaseException) -> list[BaseException]:
    pending = [exc]
    seen = set()
    nodes = []
    while pending and len(nodes) < 8:
        current = pending.pop(0)
        if id(current) in seen:
            continue
        seen.add(id(current))
        nodes.append(current)
        for candidate in (
            getattr(current, "__cause__", None),
            getattr(current, "__context__", None),
            getattr(current, "reason", None),
            getattr(current, "original_error", None),
        ):
            if isinstance(candidate, BaseException):
                pending.append(candidate)
        for candidate in getattr(current, "args", ()):
            if isinstance(candidate, BaseException):
                pending.append(candidate)
    return nodes


def transport_error_summary(exc: requests.RequestException) -> dict:
    nodes = _exception_nodes(exc)
    names = [type(node).__name__ for node in nodes]
    errnos = sorted({
        int(getattr(node, "errno"))
        for node in nodes
        if isinstance(getattr(node, "errno", None), int)
    })
    lowered = set(names)
    if "SSLError" in lowered or "CertificateError" in lowered:
        category = "tls_error"
    elif "ProxyError" in lowered:
        category = "proxy_error"
    elif "NameResolutionError" in lowered or "gaierror" in lowered:
        category = "dns_error"
    elif "ConnectTimeout" in lowered or "ReadTimeout" in lowered or "Timeout" in lowered:
        category = "timeout"
    elif "ConnectionRefusedError" in lowered:
        category = "connection_refused"
    elif "ConnectionResetError" in lowered or "RemoteDisconnected" in lowered or "ProtocolError" in lowered:
        category = "connection_reset_or_remote_close"
    else:
        category = "connection_error"
    return {
        "category": category,
        "exception_chain": names,
        "errno_values": errnos,
    }


def _search_links(landing: dict, landing_url: str) -> list[dict]:
    rows = []
    for link in landing.get("links", []):
        if not isinstance(link, dict) or link.get("rel") != "search":
            continue
        href = link.get("href")
        if not isinstance(href, str) or not href.strip():
            continue
        resolved = urljoin(landing_url, href)
        if not _approved_https_url(resolved):
            raise RuntimeError("advertised Search link is outside approved HTTPS Copernicus STAC hosts")
        method = str(link.get("method") or "GET").upper()
        if method not in {"GET", "POST"}:
            continue
        rows.append({
            "method": method,
            "endpoint": endpoint_label(resolved),
            "_url": resolved,
            "type": str(link.get("type") or "")[:100],
        })
    return rows


def _service_desc_summary(session: requests.Session, landing: dict, landing_url: str) -> dict:
    links = [
        link for link in landing.get("links", [])
        if isinstance(link, dict) and link.get("rel") == "service-desc"
        and isinstance(link.get("href"), str) and link.get("href").strip()
    ]
    if not links:
        return {"status": "not_advertised"}
    url = urljoin(landing_url, links[0]["href"])
    if not _approved_https_url(url):
        return {"status": "rejected_unapproved_host", "endpoint": endpoint_label(url)}
    try:
        response = _request(session, "GET", url)
    except requests.RequestException as exc:
        return {"status": "transport_error", "endpoint": endpoint_label(url),
                "transport_error": transport_error_summary(exc)}
    if response.is_redirect:
        return {"status": "redirect_rejected", "endpoint": endpoint_label(url),
                "http_status": response.status_code}
    spec = _json_or_none(response)
    if response.status_code != 200 or not isinstance(spec, dict):
        return {"status": "non_json_or_non_200", "endpoint": endpoint_label(url),
                "http_status": response.status_code,
                "content_type": str(response.headers.get("Content-Type", "unknown"))[:120],
                "response_bytes": len(response.content or b"")}
    paths = spec.get("paths") if isinstance(spec.get("paths"), dict) else {}
    search_path = next((path for path in paths if str(path).rstrip("/").endswith("/search")), None)
    operations = paths.get(search_path, {}) if search_path else {}
    get_op = operations.get("get") if isinstance(operations, dict) else None
    post_op = operations.get("post") if isinstance(operations, dict) else None
    get_parameters = []
    if isinstance(get_op, dict):
        get_parameters = sorted({
            str(parameter.get("name"))
            for parameter in get_op.get("parameters", [])
            if isinstance(parameter, dict) and parameter.get("in") == "query"
            and parameter.get("name")
        })
    post_media_types = []
    if isinstance(post_op, dict):
        request_body = post_op.get("requestBody")
        if isinstance(request_body, dict) and isinstance(request_body.get("content"), dict):
            post_media_types = sorted(request_body["content"].keys())
    return {
        "status": "ok",
        "endpoint": endpoint_label(url),
        "openapi_version": str(spec.get("openapi") or "")[:20],
        "search_path": search_path,
        "search_operations": sorted(
            method for method in ("get", "post")
            if isinstance(operations, dict) and isinstance(operations.get(method), dict)
        ),
        "get_query_parameters": get_parameters,
        "post_request_media_types": post_media_types,
    }


def _catalogue_preflight(session: requests.Session, api_base: str) -> dict:
    if not _approved_https_url(api_base + "/"):
        raise RuntimeError("catalogue base is outside approved HTTPS Copernicus STAC hosts")
    landing_url = api_base.rstrip("/") + "/"
    landing_response = _request(session, "GET", landing_url)
    if landing_response.is_redirect or landing_response.status_code != 200:
        raise RuntimeError("STAC landing page preflight failed")
    landing = _json_or_none(landing_response)
    if not isinstance(landing, dict) or not isinstance(landing.get("links"), list):
        raise RuntimeError("STAC landing page is not a valid JSON Catalog")
    collection_url = api_base.rstrip("/") + f"/collections/{COLLECTION}"
    collection_response = _request(session, "GET", collection_url)
    if collection_response.is_redirect or collection_response.status_code != 200:
        raise RuntimeError("STAC collection preflight failed")
    collection = _json_or_none(collection_response)
    if not isinstance(collection, dict) or collection.get("id") != COLLECTION:
        raise RuntimeError("STAC collection metadata did not match sentinel-2-l2a")
    links = _search_links(landing, landing_url)
    return {
        "catalogue_id": landing.get("id"),
        "stac_version": landing.get("stac_version"),
        "collection_id": collection.get("id"),
        "endpoint": endpoint_label(api_base),
        "search_links": [
            {"method": row["method"], "endpoint": row["endpoint"], "type": row["type"]}
            for row in links
        ],
        "_search_links": links,
        "_landing": landing,
        "_landing_url": landing_url,
    }


def _request_shape(method: str, url: str, query: dict) -> dict:
    headers = {
        "Accept": "application/geo+json, application/json",
        "User-Agent": "Skog-CDSE-Transport-Contract-Diagnostic/1.0",
    }
    if method == "POST":
        headers["Content-Type"] = "application/json"
        prepared = requests.Request("POST", url, json=query, headers=headers).prepare()
        body = prepared.body or b""
        body_size = len(body if isinstance(body, bytes) else str(body).encode("utf-8"))
        return {
            "request_header_names": sorted(headers),
            "json_body_bytes": body_size,
            "encoded_url_bytes": len(prepared.url.encode("utf-8")),
            "query_parameter_names": [],
        }
    from scripts.probe_sentinel_item_search_transport import build_get_params
    params = build_get_params(query)
    prepared = requests.Request("GET", url, params=params, headers=headers).prepare()
    return {
        "request_header_names": sorted(headers),
        "json_body_bytes": 0,
        "encoded_url_bytes": len(prepared.url.encode("utf-8")),
        "query_parameter_names": sorted(params),
    }


def _probe(session: requests.Session, method: str, url: str, query: dict) -> dict:
    shape = _request_shape(method, url, query)
    try:
        if method == "POST":
            response = _request(session, method, url, body=query)
        else:
            from scripts.probe_sentinel_item_search_transport import build_get_params
            response = _request(session, method, url, params=build_get_params(query))
        return {"endpoint": endpoint_label(url), "request_shape": shape,
                **_response_summary(response)}
    except requests.RequestException as exc:
        return {"endpoint": endpoint_label(url), "request_shape": shape,
                "transport_error": transport_error_summary(exc)}


def run_contract_diagnostics(
    queries: list[dict],
    session: requests.Session | None = None,
    *,
    new_api_base: str = API_BASE,
    legacy_api_base: str = LEGACY_API_BASE,
    sample_indices: tuple[int, ...] = (6, 9, 11),
    pace_requests: bool = False,
) -> dict:
    if len(queries) != 3 or any(not isinstance(query, dict) for query in queries):
        raise ValueError("exactly three query objects are required")
    if len(sample_indices) != 3:
        raise ValueError("exactly three sample indexes are required")
    client = session or requests.Session()
    if pace_requests:
        client = _PacedSession(client)

    new_catalogue = _catalogue_preflight(client, new_api_base.rstrip("/"))
    new_links = new_catalogue.pop("_search_links")
    landing = new_catalogue.pop("_landing")
    landing_url = new_catalogue.pop("_landing_url")
    new_catalogue["service_description"] = _service_desc_summary(client, landing, landing_url)

    method_links = {}
    for method in ("GET", "POST"):
        candidates = [row for row in new_links if row["method"] == method]
        method_links[method] = candidates[0]["_url"] if candidates else None

    diagnostics = []
    for index, query in zip(sample_indices, queries):
        row = {"sample_index": index}
        for method in ("POST", "GET"):
            url = method_links[method]
            row[method.lower()] = (
                {"status": "not_advertised"}
                if not url else _probe(client, method, url, query)
            )
        diagnostics.append(row)

    legacy_control = {"status": "not_run"}
    try:
        legacy = _catalogue_preflight(client, legacy_api_base.rstrip("/"))
        legacy_links = legacy.pop("_search_links")
        legacy.pop("_landing", None)
        legacy.pop("_landing_url", None)
        legacy_post = next((row["_url"] for row in legacy_links if row["method"] == "POST"), None)
        if legacy_post:
            legacy_control = {
                "status": "probed",
                "catalogue": legacy,
                "sample_index": sample_indices[0],
                "post": _probe(client, "POST", legacy_post, queries[0]),
            }
        else:
            legacy_control = {"status": "post_not_advertised", "catalogue": legacy}
    except Exception as exc:
        legacy_control = {
            "status": "failed_closed",
            "error_type": type(exc).__name__,
        }

    spec = new_catalogue.get("service_description", {})
    advertised_methods = sorted({row["method"] for row in new_catalogue["search_links"]})
    spec_methods = [method.upper() for method in spec.get("search_operations", [])] if spec.get("status") == "ok" else []
    return {
        "schema_version": 1,
        "status": "complete",
        "new_catalogue": new_catalogue,
        "contract_comparison": {
            "advertised_search_methods": advertised_methods,
            "openapi_search_methods": spec_methods,
            "advertised_methods_missing_from_openapi": sorted(set(advertised_methods) - set(spec_methods)),
            "openapi_methods_not_advertised": sorted(set(spec_methods) - set(advertised_methods)),
        },
        "new_endpoint_diagnostics": diagnostics,
        "legacy_control": legacy_control,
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
            "raw_request_urls_persisted": False,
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
        report = run_contract_diagnostics(queries, sample_indices=tuple(args.indices), pace_requests=True)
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
                "raw_request_urls_persisted": False,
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
        "advertised_methods": report.get("contract_comparison", {}).get("advertised_search_methods", []),
        "openapi_methods": report.get("contract_comparison", {}).get("openapi_search_methods", []),
        "diagnostic_count": len(report.get("new_endpoint_diagnostics", [])),
        "legacy_control_status": report.get("legacy_control", {}).get("status"),
        "safety": report["safety"],
    }, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
