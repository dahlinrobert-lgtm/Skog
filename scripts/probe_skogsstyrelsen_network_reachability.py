#!/usr/bin/env python3
"""Read-only DNS, TCP, TLS and HTTP reachability probe for Skogsstyrelsen.

Run the same script from GitHub Actions and an independent workstation/network.
Only sanitized connection metadata is written; no source payloads are persisted.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import socket
import ssl
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

HOST = "geodpags.skogsstyrelsen.se"
REST_URL = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
    "Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer"
)
ZIP_URL = "https://geodpags.skogsstyrelsen.se/geodataport/data/sksAvverkAnm_gpkg.zip"
XML_FEED_URL = "https://geodpags.skogsstyrelsen.se/geodataport/feeds/AvverkAnm.xml"
EGRESS_ENDPOINTS = {
    "ipify": "https://api.ipify.org?format=json",
    "amazon_checkip": "https://checkip.amazonaws.com/",
}
DOH_ENDPOINTS = {
    "cloudflare": "https://cloudflare-dns.com/dns-query",
    "google": "https://dns.google/resolve",
}
CONNECT_TIMEOUT = 8
HTTP_TIMEOUT = (8, 12)
MAX_TLS_ADDRESSES = 3
MAX_HTTP_BYTES = 4096
MAX_EGRESS_RESPONSE_BYTES = 256
USER_AGENT = "Skogsstyrelsen-Network-Reachability-Diagnostic/1.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def classify_exception(exc: BaseException) -> str:
    if isinstance(exc, requests.exceptions.SSLError):
        return "tls_certificate_or_handshake_error"
    if isinstance(exc, requests.exceptions.ConnectTimeout):
        return "connect_timeout"
    if isinstance(exc, requests.exceptions.ReadTimeout):
        return "read_timeout"
    if isinstance(exc, requests.exceptions.Timeout):
        return "request_timeout"
    if isinstance(exc, requests.exceptions.ConnectionError):
        message = str(exc).lower()
        if any(term in message for term in (
            "name or service not known",
            "temporary failure in name resolution",
            "name resolution",
            "getaddrinfo failed",
            "nodename nor servname",
        )):
            return "dns_resolution_error"
        if "connection refused" in message:
            return "connection_refused"
        if "network is unreachable" in message or "no route to host" in message:
            return "network_unreachable"
        return "connection_error"
    if isinstance(exc, (socket.gaierror,)):
        return "dns_resolution_error"
    if isinstance(exc, OSError):
        # getaddrinfo may raise a plain OSError in mocked/platform-specific environments.
        message = str(exc).lower()
        if any(term in message for term in (
            "name or service not known",
            "temporary failure in name resolution",
            "name resolution",
            "getaddrinfo failed",
            "nodename nor servname",
        )):
            return "dns_resolution_error"
        if "connection refused" in message:
            return "connection_refused"
        if "network is unreachable" in message or "no route to host" in message:
            return "network_unreachable"
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return "connect_or_handshake_timeout"
    if isinstance(exc, ssl.SSLError):
        return "tls_certificate_or_handshake_error"
    return "unexpected_error"


def system_dns_lookup(host: str = HOST) -> dict[str, Any]:
    try:
        records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        addresses = sorted({item[4][0] for item in records})
        return {
            "status": "success" if addresses else "empty",
            "address_count": len(addresses),
            "addresses": addresses[:10],
        }
    except Exception as exc:
        return {
            "status": "failed",
            "error_category": classify_exception(exc),
        }


def doh_lookup(provider: str, endpoint: str) -> dict[str, Any]:
    try:
        response = requests.get(
            endpoint,
            params={"name": HOST, "type": "A"},
            headers={"Accept": "application/dns-json", "User-Agent": USER_AGENT},
            timeout=HTTP_TIMEOUT,
        )
        result: dict[str, Any] = {"http_status": response.status_code}
        if not response.ok:
            result.update(status="failed", error_category=f"http_{response.status_code}")
            return result
        payload = response.json()
        status_code = payload.get("Status")
        answers = payload.get("Answer", [])
        addresses = sorted({
            str(answer.get("data"))
            for answer in answers
            if isinstance(answer, dict) and answer.get("type") == 1
        })
        result.update(
            status="success" if status_code == 0 and addresses else "no_a_record",
            dns_status=status_code,
            address_count=len(addresses),
            addresses=addresses[:10],
        )
        return result
    except Exception as exc:
        return {"status": "failed", "error_category": classify_exception(exc)}



def public_egress_lookup(provider: str, endpoint: str) -> dict[str, Any]:
    """Return only the public IP observed by an external reflector."""
    response = None
    try:
        response = requests.get(
            endpoint,
            headers={
                "Accept": "application/json, text/plain",
                "Accept-Encoding": "identity",
                "User-Agent": USER_AGENT,
            },
            timeout=HTTP_TIMEOUT,
            allow_redirects=False,
            stream=True,
        )
        if not 200 <= response.status_code < 300:
            return {"status": "failed", "error_category": f"http_{response.status_code}"}
        sample = response.raw.read(MAX_EGRESS_RESPONSE_BYTES)
        text = sample.decode("utf-8", errors="strict").strip()
        if provider == "ipify":
            payload = json.loads(text)
            candidate = payload.get("ip") if isinstance(payload, dict) else None
        else:
            candidate = text
        address = ipaddress.ip_address(candidate)
        return {
            "status": "success",
            "ip_address": str(address),
            "ip_version": address.version,
        }
    except Exception as exc:
        return {"status": "failed", "error_category": classify_exception(exc)}
    finally:
        if response is not None:
            response.close()


def public_egress_probe() -> dict[str, Any]:
    providers = {
        provider: public_egress_lookup(provider, endpoint)
        for provider, endpoint in EGRESS_ENDPOINTS.items()
    }
    addresses = sorted({
        result["ip_address"]
        for result in providers.values()
        if result.get("status") == "success"
    })
    if len(addresses) == 1 and all(
        result.get("status") == "success" for result in providers.values()
    ):
        status = "matched"
    elif len(addresses) > 1:
        status = "provider_mismatch"
    elif len(addresses) == 1:
        status = "partial"
    else:
        status = "failed"
    return {
        "status": status,
        "observed_ip_count": len(addresses),
        "addresses": addresses,
        "providers": providers,
    }


def transport_probe(addresses: list[str]) -> dict[str, Any]:
    """Separate TCP connection establishment from TLS negotiation per resolved IP."""
    attempts = []
    for address in addresses[:MAX_TLS_ADDRESSES]:
        item: dict[str, Any] = {
            "address": address,
            "ip_version": ipaddress.ip_address(address).version,
            "tcp_status": "not_attempted",
            "tls_status": "not_attempted",
        }
        raw_socket = None
        tls_socket = None
        try:
            raw_socket = socket.create_connection((address, 443), timeout=CONNECT_TIMEOUT)
            item["tcp_status"] = "success"
        except Exception as exc:
            item["tcp_status"] = "failed"
            item["tcp_error_category"] = classify_exception(exc)
            attempts.append(item)
            continue
        try:
            context = ssl.create_default_context()
            tls_socket = context.wrap_socket(raw_socket, server_hostname=HOST)
            certificate = tls_socket.getpeercert(binary_form=True)
            item.update(
                tls_status="success",
                tls_version=tls_socket.version(),
                cipher=tls_socket.cipher()[0] if tls_socket.cipher() else None,
                certificate_sha256=hashlib.sha256(certificate).hexdigest(),
            )
        except Exception as exc:
            item["tls_status"] = "failed"
            item["tls_error_category"] = classify_exception(exc)
        finally:
            if tls_socket is not None:
                tls_socket.close()
            elif raw_socket is not None:
                raw_socket.close()
        attempts.append(item)
    return {
        "tcp_status": "success" if any(x["tcp_status"] == "success" for x in attempts) else "failed",
        "tls_status": "success" if any(x["tls_status"] == "success" for x in attempts) else "failed",
        "attempts": attempts,
    }


def http_probe(url: str, *, range_request: bool = False) -> dict[str, Any]:
    headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
    if range_request:
        headers["Range"] = "bytes=0-0"
    try:
        with requests.get(
            url,
            headers=headers,
            timeout=HTTP_TIMEOUT,
            stream=True,
            allow_redirects=False,
        ) as response:
            result: dict[str, Any] = {
                "status": "response_received",
                "http_status": response.status_code,
                "content_type": response.headers.get("Content-Type"),
                "content_length": response.headers.get("Content-Length"),
                "content_range": response.headers.get("Content-Range"),
                "accept_ranges": response.headers.get("Accept-Ranges"),
            }
            if 300 <= response.status_code < 400:
                location = response.headers.get("Location")
                result["redirect_host"] = urlparse(location).hostname if location else None
            elif response.status_code < 400:
                sample = response.raw.read(MAX_HTTP_BYTES, decode_content=False)
                result["sample_bytes_read"] = len(sample)
                result["body_signature"] = (
                    "zip_local_file_header" if sample.startswith(b"PK\x03\x04")
                    else "json_object" if sample.lstrip().startswith(b"{")
                    else "xml_document" if sample.lstrip().startswith(b"<?xml") or sample.lstrip().startswith(b"<")
                    else "other_or_empty"
                )
            return result
    except Exception as exc:
        return {
            "status": "failed",
            "error_category": classify_exception(exc),
        }


def run_diagnostic(environment_label: str) -> dict[str, Any]:
    system_dns = system_dns_lookup()
    doh = {
        provider: doh_lookup(provider, endpoint)
        for provider, endpoint in DOH_ENDPOINTS.items()
    }

    addresses = list(system_dns.get("addresses", []))
    for provider_result in doh.values():
        for address in provider_result.get("addresses", []):
            if address not in addresses:
                addresses.append(address)

    return {
        "schema_version": 1,
        "diagnostic": "skogsstyrelsen_dns_tcp_tls_http_reachability",
        "checked_at_utc": utc_now(),
        "environment_label": environment_label,
        "host": HOST,
        "public_egress": public_egress_probe(),
        "dns": {
            "system_resolver": system_dns,
            "dns_over_https": doh,
        },
        "transport": transport_probe(addresses),
        "http": {
            "rest_service_metadata": http_probe(REST_URL + "?f=pjson"),
            "planned_harvest_zip_range": http_probe(ZIP_URL, range_request=True),
            "planned_harvest_xml_feed": http_probe(XML_FEED_URL),
        },
        "safety": {
            "read_only": True,
            "source_payload_persisted": False,
            "response_body_persisted": False,
            "zip_downloaded": False,
            "source_features_persisted": False,
            "object_ids_persisted": False,
            "snapshots_written": False,
            "database_writes": False,
            "azure_writes": False,
            "customer_publication": False,
            "notifications_sent": False,
            "tls_verification_disabled": False,
            "http_response_sample_max_bytes": MAX_HTTP_BYTES,
            "xml_feed_payload_persisted": False,
        },
        "interpretation_limits": [
            "Public egress addresses are the addresses observed by two external reflectors; they are not guaranteed to be the runner VM addresses and may vary between jobs.",
            "A mismatch or partial response from public egress reflectors is inconclusive and must not be used as an allowlist decision.",
            "A successful DNS-over-HTTPS lookup is a resolver comparison, not an independent network path.",
            "Run this same script on a workstation or network outside GitHub Actions and compare reports for an independent network vantage point.",
            "A ZIP HTTP response does not establish GeoPackage validity or REST/ZIP data parity.",
            "A timeout from one environment does not establish general service outage.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--environment-label",
        required=True,
        help="Descriptive label such as github-actions or local-windows.",
    )
    parser.add_argument(
        "--output",
        default="skogsstyrelsen-network-reachability.json",
        help="Path for the sanitized report.",
    )
    args = parser.parse_args()
    report = run_diagnostic(args.environment_label)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "report_path": str(output),
        "environment_label": report["environment_label"],
        "public_egress_status": report["public_egress"]["status"],
        "public_egress_addresses": report["public_egress"]["addresses"],
        "system_dns": report["dns"]["system_resolver"]["status"],
        "tcp": report["transport"]["tcp_status"],
        "tls": report["transport"]["tls_status"],
        "rest_http": report["http"]["rest_service_metadata"]["status"],
        "zip_http": report["http"]["planned_harvest_zip_range"]["status"],
        "xml_feed_http": report["http"]["planned_harvest_xml_feed"]["status"],
        "safety": report["safety"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
