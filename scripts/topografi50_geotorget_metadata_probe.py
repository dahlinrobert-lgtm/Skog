"""Bounded read-only probe for an existing Topografi 50 Geotorget order.

Only fixed metadata GETs; no redirects, directory traversal, assets, order
creation, delivery creation or raw response output. Basic auth only.
"""
from __future__ import annotations

import base64
import http.client
import json
import os
import re
import socket
import ssl
import sys
import time

HOST = "api.lantmateriet.se"
BASE = "/geotorget/nedladdning/v1/"
SUFFIXES = ("", "/leverans/latest", "/leverans/latest/files")
MAX_JSON = 256 * 1024
MAX_ENTRIES = 128
TIMEOUT = 15
MAX_BYTES_FIELD = (1 << 63) - 1
PRODUCT = "Topografi 50 Nedladdning, vektor"


class ProbeError(ValueError):
    """Fixed diagnostic only; never includes untrusted value or URL."""


class RetryableTransportError(ProbeError):
    """Known transient transport failure; the public probe reason stays fixed."""

    def __init__(self, kind):
        super().__init__("transport_failed")
        self.kind = kind


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ProbeError("invalid_json")
        result[key] = value
    return result


def _constant(_):
    raise ProbeError("invalid_json")


def _parse(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise ProbeError("invalid_json") from None


def _valid_order_id(value):
    return type(value) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value) is not None


def _size(value):
    if type(value) is not int or not 0 <= value <= MAX_BYTES_FIELD:
        raise ProbeError("invalid_byte_count")
    return value


def _auth(username, password):
    if (type(username) is not str or type(password) is not str
            or not username or not password or ":" in username
            or max(len(username), len(password)) > 1024
            or any(ord(c) < 32 or ord(c) == 127 for c in username + password)):
        raise ProbeError("invalid_credentials")
    try:
        return "Basic " + base64.b64encode(
            (username + ":" + password).encode("utf-8")).decode("ascii")
    except UnicodeError:
        raise ProbeError("invalid_credentials") from None


def _get_json(order_id, suffix, auth):
    if not _valid_order_id(order_id) or suffix not in SUFFIXES:
        raise ProbeError("endpoint_denied")
    conn = None
    try:
        deadline = time.monotonic() + TIMEOUT
        conn = http.client.HTTPSConnection(HOST, 443, timeout=TIMEOUT,
                                          context=ssl.create_default_context())
        conn.request("GET", BASE + order_id + suffix, headers={
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "Authorization": auth,
            "User-Agent": "Skogssikt-Geotorget-metadata-only/1.0",
        })
        response = conn.getresponse()
        # Raw HTTP client does not follow redirects, even same-origin.
        if response.status != 200:
            reason = {401: "http_401", 403: "http_403", 404: "http_404",
                      429: "http_429"}.get(response.status, "http_status_denied")
            if 300 <= response.status < 400:
                reason = "redirect_denied"
            raise ProbeError(reason)
        if response.getheader("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
            raise ProbeError("content_type_denied")
        if response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise ProbeError("content_encoding_denied")
        length = response.getheader("Content-Length")
        if length is not None:
            if not re.fullmatch(r"[0-9]{1,12}", length):
                raise ProbeError("invalid_content_length")
            if int(length) > MAX_JSON:
                raise ProbeError("metadata_size_exceeded")
        chunks = bytearray()
        while True:
            if time.monotonic() >= deadline:
                raise ProbeError("metadata_timeout")
            # read1 avoids waiting for an entire large chunk; bounded even
            # when the response lacks Content-Length.
            part = response.read1(min(16384, MAX_JSON + 1 - len(chunks)))
            if time.monotonic() >= deadline:
                raise ProbeError("metadata_timeout")
            if not part:
                break
            chunks.extend(part)
            if len(chunks) > MAX_JSON:
                raise ProbeError("metadata_size_exceeded")
        if length is not None and len(chunks) != int(length):
            raise ProbeError("metadata_length_mismatch")
        return _parse(chunks)
    except ProbeError:
        raise
    except TimeoutError:
        raise RetryableTransportError("socket_timeout") from None
    except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
            ConnectionRefusedError, http.client.RemoteDisconnected):
        raise RetryableTransportError("connection_failure") from None
    except socket.gaierror as exc:
        if exc.errno == socket.EAI_AGAIN:
            raise RetryableTransportError("temporary_dns") from None
        raise ProbeError("transport_failed") from None
    except (OSError, ValueError, UnicodeError, http.client.HTTPException):
        raise ProbeError("transport_failed") from None
    finally:
        if conn is not None:
            conn.close()


def _order_summary(value, order_id):
    if (type(value) is not dict or value.get("objektidentitet") != order_id
            or value.get("produktnamn") != PRODUCT
            or value.get("produktTyp") != "NEDLADDNING"):
        raise ProbeError("order_identity_or_product_mismatch")
    info = value.get("produktinformation")
    if type(info) is not dict:
        raise ProbeError("order_schema")
    params = info.get("uttagsparametrar")
    if type(params) is not dict:
        raise ProbeError("order_schema")
    # Only the documented key "indelning" is interpreted. Do not infer
    # geography from other unknown fields or arbitrary parameter text.
    division = params.get("indelning")
    signal = "unreviewed"
    if type(division) is str:
        signal = {"sverige": "national_label", "län": "county_division_label",
                  "norrbottens län": "norrbotten_label"}.get(division.casefold(), "unreviewed")
    status = value.get("status")
    if type(status) is not str or status not in ("AKTIV", "AVSLUTAD"):
        raise ProbeError("order_schema")
    subscription = value.get("abonnemang")
    return {
        "order_status": status,
        "subscription": subscription if type(subscription) is bool else None,
        "declared_epsg3006": (type(info.get("srs")) is str and info["srs"] == "3006")
                             or (type(info.get("srs")) is int and info["srs"] == 3006),
        "division_signal": signal,
        "parameter_count": len(params),
    }


def _delivery_summary(value):
    if type(value) is not dict or type(value.get("objektidentitet")) is not str or not value["objektidentitet"]:
        raise ProbeError("delivery_schema")
    status = value.get("status")
    if type(status) is not str or status not in ("LYCKAD", "PÅGÅENDE", "MISSLYCKAD", "MAKULERAD"):
        raise ProbeError("delivery_schema")
    if status != "LYCKAD":
        raise ProbeError("delivery_not_ready")
    metadata = value.get("metadata")
    if type(metadata) is not dict:
        raise ProbeError("delivery_schema")
    return {"delivery_status": status,
            "delivery_size_bytes_declared": _size(metadata["size"]) if "size" in metadata else None}


def _listing_summary(entries):
    if type(entries) is not list or not 0 < len(entries) <= MAX_ENTRIES:
        raise ProbeError("listing_schema_or_limit")
    files, dirs, mark_other = 0, 0, 0
    national_mark = None
    candidate_bytes = None
    seen = set()
    for entry in entries:
        if type(entry) is not dict:
            raise ProbeError("listing_schema_or_limit")
        title, kind = entry.get("title"), entry.get("type")
        if type(title) is not str or not 0 < len(title) <= 256:
            raise ProbeError("listing_schema_or_limit")
        if title in seen:
            raise ProbeError("listing_duplicate_title")
        seen.add(title)
        if kind == "application/json":
            dirs += 1
            continue  # never dereference path, even if a directory
        if kind != "application/octet-stream":
            raise ProbeError("listing_schema_or_limit")
        files += 1
        length = _size(entry.get("length"))
        if title == "mark_sverige.zip":
            national_mark = length
        elif title.startswith("mark_") and title.endswith(".zip"):
            mark_other += 1
            candidate_bytes = length
    return {
        "root_files": files,
        "root_directories_not_followed": dirs,
        "listing_flat": dirs == 0,
        "national_mark_bytes_declared": national_mark,
        "other_mark_filename_candidates": mark_other,
        "single_other_mark_candidate_bytes_declared": candidate_bytes if mark_other == 1 else None,
    }


def diagnose(order_id, username, password, *, confirmed=False):
    if confirmed is not True:
        raise ProbeError("confirmation_required")
    if not _valid_order_id(order_id):
        raise ProbeError("invalid_order_id")
    auth = _auth(username, password)
    report = _order_summary(_get_json(order_id, SUFFIXES[0], auth), order_id)
    report.update(_delivery_summary(_get_json(order_id, SUFFIXES[1], auth)))
    report.update(_listing_summary(_get_json(order_id, SUFFIXES[2], auth)))
    report.update({
        "status": "root_metadata_diagnostic_complete",
        "metadata_get_count": 3,
        "same_delivery_pinned": False,
        "county_pilot_verified": False,
        "archive_contents_verified": False,
        "asset_requests": 0,
        "download_authorized": False,
    })
    return report


def main():
    try:
        if sys.argv[1:] != ["--confirm-metadata-only"]:
            raise ProbeError("confirmation_required")
        report = diagnose(os.environ.get("GEOTORGET_ORDER_ID", ""),
                          os.environ.get("GEOTORGET_USERNAME", ""),
                          os.environ.get("GEOTORGET_PASSWORD", ""), confirmed=True)
        print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    except ProbeError as error:
        print(json.dumps({"status": "failed_closed", "reason": str(error)}))
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"unexpected_failure"}')
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
