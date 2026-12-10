#!/usr/bin/env python3
"""Small, metadata-only diagnostic for Copernicus CDSE STAC Item Search.

The probe compares the advertised POST search endpoint with canonical POST and
GET search requests. It never follows redirects, downloads assets, or stores
STAC item payloads or asset links. Only response fingerprints and safe headers
are written to the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlencode, urlsplit

import requests

API_BASE = os.environ.get(
    "COPERNICUS_STAC_API_BASE_URL",
    "https://stac.opensearch.dataspace.copernicus.eu/v1",
).rstrip("/")
ALLOWED_HOSTS = {
    "stac.opensearch.dataspace.copernicus.eu",
    "stac.dataspace.copernicus.eu",
}
COLLECTION = "sentinel-2-l2a"
USER_AGENT = "Skog-CDSE-STAC-Search-Diagnostic/1.0"
TIMEOUT = (15, 30)
SAFE_RESPONSE_HEADERS = (
    "server", "via", "date", "content-length", "retry-after",
    "x-request-id", "x-correlation-id", "cf-ray",
)
QUERY = {
    "collections": [COLLECTION],
    "datetime": "2024-06-01T00:00:00Z/2024-06-30T23:59:59Z",
    "bbox": [18.0, 63.0, 19.0, 64.0],
    "limit": 1,
    "fields": {"exclude": ["assets", "links"]},
}


def _approved_https_url(url: str) -> bool:
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.hostname in ALLOWED_HOSTS


def _json_or_none(response: requests.Response):
    try:
        value = response.json()
    except (ValueError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _response_summary(response: requests.Response) -> dict:
    content = response.content if isinstance(response.content, bytes) else b""
    parsed = _json_or_none(response)
    summary = {
        "http_status": response.status_code,
        "content_type": str(response.headers.get("Content-Type", "unknown"))[:120],
        "response_bytes": len(content),
        "body_sha256": hashlib.sha256(content).hexdigest(),
        "response_url": response.url,
        "safe_headers": {
            key: str(response.headers[key])[:200]
            for key in SAFE_RESPONSE_HEADERS if key in response.headers
        },
        "json_object": parsed is not None,
    }
    if parsed is not None:
        features = parsed.get("features")
        summary["json_type"] = parsed.get("type")
        summary["feature_count"] = len(features) if isinstance(features, list) else None
        summary["has_next_link"] = any(
            isinstance(link, dict) and link.get("rel") == "next"
            for link in parsed.get("links", [])
        ) if isinstance(parsed.get("links"), list) else False
        summary["error_keys"] = sorted(
            key for key in parsed if key.lower() in {"error", "errors", "detail", "message", "code"}
        )
    return summary


def _request(session: requests.Session, method: str, url: str, *, body=None, params=None):
    if not _approved_https_url(url):
        raise RuntimeError("refusing URL outside approved HTTPS Copernicus STAC hosts")
    headers = {
        "Accept": "application/geo+json, application/json",
        "User-Agent": USER_AGENT,
    }
    if method == "POST":
        headers["Content-Type"] = "application/json"
    return session.request(
        method, url, json=body, params=params, headers=headers,
        timeout=TIMEOUT, allow_redirects=False,
    )


def run_diagnostic(session: requests.Session | None = None) -> dict:
    client = session or requests.Session()
    if not _approved_https_url(API_BASE + "/"):
        raise RuntimeError("STAC API base URL is outside approved HTTPS Copernicus hosts")

    landing_response = _request(client, "GET", API_BASE + "/")
    landing = _json_or_none(landing_response)
    if landing_response.is_redirect or landing is None:
        raise RuntimeError("STAC landing page did not return a JSON Catalog")
    if not isinstance(landing.get("links"), list):
        raise RuntimeError("STAC landing page has no valid links array")

    collection_response = _request(client, "GET", f"{API_BASE}/collections/{COLLECTION}")
    collection = _json_or_none(collection_response)
    if collection_response.is_redirect or not collection or collection.get("id") != COLLECTION:
        raise RuntimeError("STAC collection preflight failed")

    advertised = next(
        (link for link in landing["links"]
         if isinstance(link, dict) and link.get("rel") == "search" and link.get("href")),
        None,
    )
    advertised_url = urljoin(API_BASE + "/", advertised["href"]) if advertised else API_BASE + "/search"
    if not _approved_https_url(advertised_url):
        raise RuntimeError("advertised STAC search link is outside approved HTTPS Copernicus hosts")

    canonical_url = API_BASE + "/search"
    targets = [
        ("advertised_post", "POST", advertised_url),
        ("canonical_get", "GET", canonical_url),
    ]
    if canonical_url != advertised_url:
        targets.append(("canonical_post", "POST", canonical_url))

    results = []
    for label, method, url in targets:
        try:
            if method == "POST":
                response = _request(client, method, url, body=QUERY)
            else:
                params = {
                    "collections": COLLECTION,
                    "datetime": QUERY["datetime"],
                    "bbox": ",".join(str(value) for value in QUERY["bbox"]),
                    "limit": str(QUERY["limit"]),
                    "fields": json.dumps(QUERY["fields"], separators=(",", ":")),
                }
                response = _request(client, method, url, params=params)
            summary = _response_summary(response)
            summary.update({"probe": label, "method": method, "request_url": url})
            summary["redirect_rejected"] = bool(response.is_redirect)
            results.append(summary)
        except requests.RequestException as exc:
            results.append({
                "probe": label, "method": method, "request_url": url,
                "transport_error_type": type(exc).__name__,
                "transport_error": str(exc)[:240],
            })

    successful = [
        row for row in results
        if row.get("http_status") == 200 and row.get("json_object")
        and row.get("json_type") == "FeatureCollection"
    ]
    return {
        "schema_version": 1,
        "status": "search_variant_returned_feature_collection" if successful else "search_variants_unresolved",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "api_base": API_BASE,
        "catalogue": {
            "id": landing.get("id"),
            "stac_version": landing.get("stac_version"),
            "preflight_status": "ok",
            "collection_id": collection.get("id"),
            "advertised_search_href": advertised_url,
        },
        "query_scope": {
            "collection": COLLECTION,
            "datetime": QUERY["datetime"],
            "bbox_wgs84": QUERY["bbox"],
            "limit": QUERY["limit"],
            "fields_exclude": ["assets", "links"],
        },
        "probes": results,
        "safety": {
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "quicklook_requests": 0,
            "response_payloads_persisted": False,
            "asset_links_persisted": False,
            "redirects_followed": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        },
    }



def run_item_search_retry_diagnostic(
    session: requests.Session | None = None,
    *,
    query: dict | None = None,
    retry_count: int = 3,
) -> dict:
    """Fingerprint each HTTP-200 non-JSON retry for a bounded metadata query."""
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
            attempts.append({
                "attempt": attempt + 1,
                "transport_error_type": type(exc).__name__,
                "transport_error": str(exc)[:240],
            })
            break

        content = response.content if isinstance(response.content, bytes) else b""
        summary = {
            "attempt": attempt + 1,
            "http_status": response.status_code,
            "content_type": str(response.headers.get("Content-Type", "unknown"))[:120],
            "response_bytes": len(content),
            "body_sha256": hashlib.sha256(content).hexdigest(),
            "safe_headers": {
                key: str(response.headers[key])[:200]
                for key in SAFE_RESPONSE_HEADERS if key in response.headers
            },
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_diagnostic()
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({
            "status": report["status"],
            "preflight": report["catalogue"]["preflight_status"],
            "probes": [
                {key: row.get(key) for key in ("probe", "method", "http_status", "content_type", "response_bytes", "body_sha256", "json_type", "feature_count", "transport_error_type")}
                for row in report["probes"]
            ],
            "safety": report["safety"],
        }, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "error_message": str(exc)[:300],
            "metadata_only": True,
            "asset_requests": 0,
            "raster_downloads": 0,
            "quicklook_requests": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
