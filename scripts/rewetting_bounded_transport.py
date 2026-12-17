"""Bounded rewetting transport policy; no live exchange implementation or CLI.

The injected exchange receives an immutable exact HTTPS request and timeout.
It must provide framed, incremental raw body reads and honor timeout/close.
This policy checks deadlines before/after each call, but cannot interrupt a
blocking or dishonest backend. DNS/TLS/header/framing and hard cancellation
must be separately verified before a real source pilot. No default retries.
"""
from __future__ import annotations

import json
import math
import re
import time
from dataclasses import dataclass, replace
from urllib.parse import urlencode

from scripts import rewetting_publication_contract as contract

ID_PARAMS = {"where": "1=1", "returnIdsOnly": "true", "returnGeometry": "false", "f": "json"}
FEATURE_PARAMS = {"outFields": "*", "returnGeometry": "true", "outSR": "3006",
                  "returnZ": "false", "returnM": "false", "f": "json"}
MiB = 1024 * 1024


class TransportError(RuntimeError):
    """Sanitized failure; never includes source response data."""


class PreResponseFailure(Exception):
    """Injected backend reports a transient failure before response headers.

    This does NOT prove the remote side never received the request.
    """


@dataclass(frozen=True)
class Limits:
    attempts: int = 23
    retries: int = 0
    metadata_bytes: int = MiB
    inventory_bytes: int = MiB
    feature_bytes: int = 8 * MiB
    total_bytes: int = 32 * MiB
    header_bytes: int = 16 * 1024
    request_seconds: float = 20
    idle_seconds: float = 5
    total_seconds: float = 120

    def __post_init__(self):
        for name, upper in (("attempts", 23), ("metadata_bytes", MiB),
                            ("inventory_bytes", MiB), ("feature_bytes", 8 * MiB),
                            ("total_bytes", 32 * MiB), ("header_bytes", 16 * 1024)):
            n = getattr(self, name)
            if type(n) is not int or not 1 <= n <= upper:
                raise ValueError("Invalid integer transport limit")
        if type(self.retries) is not int or self.retries not in (0, 1):
            raise ValueError("Invalid retry limit")
        for name, upper in (("request_seconds", 20), ("idle_seconds", 5), ("total_seconds", 120)):
            n = getattr(self, name)
            if type(n) not in (int, float) or not math.isfinite(n) or not 0 < n <= upper:
                raise ValueError("Invalid deadline limit")


@dataclass(frozen=True)
class Request:
    method: str
    url: str
    headers: tuple
    body: bytes
    kind: str
    response_limit: int | None = None
    header_limit: int | None = None


def build_request(url, params):
    """Allow only exact layer metadata, unfiltered ID GET and feature form POST."""
    if type(params) is not dict or any(type(k) is not str or type(v) is not str
                                      for k, v in params.items()):
        raise TransportError("Invalid request parameters")
    headers = (("Accept", "application/json"), ("Accept-Encoding", "identity"),
               ("User-Agent", "Skogssikt-rewetting-candidate"),
               ("Connection", "close"))
    if url == contract.LAYER_URL and params == {"f": "pjson"}:
        return Request("GET", url + "?f=pjson", headers, b"", "metadata")
    if url == contract.QUERY_URL and params == ID_PARAMS:
        return Request("GET", url + "?" + urlencode(ID_PARAMS), headers, b"", "inventory")
    if url != contract.QUERY_URL or set(params) != set(FEATURE_PARAMS) | {"objectIds"}:
        raise TransportError("Request outside exact allowlist")
    if any(params.get(k) != v for k, v in FEATURE_PARAMS.items()):
        raise TransportError("Feature query parameters differ")
    raw = params["objectIds"]
    if len(raw) > 10_000:
        raise TransportError("Feature ID parameter exceeds size limit")
    ids = raw.split(",")
    if not 1 <= len(ids) <= 500 or any(not x.isascii() or not x.isdecimal()
            or len(x) > 19 or x.startswith("0") or int(x) > 2**63 - 1 for x in ids):
        raise TransportError("Invalid feature ID parameter")
    if len(ids) != len(set(ids)):
        raise TransportError("Duplicate requested IDs")
    body = urlencode({**FEATURE_PARAMS, "objectIds": raw}).encode("ascii")
    if len(body) > 16 * 1024:
        raise TransportError("Request body exceeds limit")
    return Request("POST", url, headers + (("Content-Type", "application/x-www-form-urlencoded"),
                                           ("Content-Length", str(len(body)))), body, "features")


def _pairs(value):
    out = {}
    for key, item in value:
        if key in out:
            raise ValueError("Duplicate JSON key")
        out[key] = item
    return out


def _constant(_):
    raise ValueError("Non-finite JSON value")


def _float(value):
    item = float(value)
    if not math.isfinite(item):
        raise ValueError("Non-finite JSON number")
    return item


class BoundedTransport:
    """Single observation budget; a terminal failure poisons the instance.

    exchange(request, timeout) -> response with status, headers (list of pairs),
    read(max_bytes, timeout) and close(). No implicit network/client factory.
    The backend must not follow redirects, retry, decompress, or use proxies.
    It must enforce pre-header limits, TLS trust and absolute deadlines itself.
    """

    def __init__(self, exchange, *, limits=Limits(), clock=time.monotonic):
        if not callable(exchange) or not callable(clock) or type(limits) is not Limits:
            raise ValueError("Explicit exchange, clock and validated limits required")
        self.exchange, self.limits, self.clock = exchange, limits, clock
        self.deadline = clock() + limits.total_seconds
        self.attempts = self.retries = self.body_bytes = 0
        self.failed = False

    def _remaining(self, deadline):
        remaining = min(deadline, self.deadline) - self.clock()
        if not math.isfinite(remaining) or remaining <= 0:
            raise TransportError("Transport deadline exhausted")
        return min(remaining, self.limits.idle_seconds)

    def __call__(self, url, params):
        if self.failed:
            raise TransportError("Transport already failed; new observation required")
        try:
            request = build_request(url, params)
            deadline = min(self.deadline, self.clock() + self.limits.request_seconds)
            while True:
                timeout = self._remaining(deadline)
                if self.attempts >= self.limits.attempts:
                    raise TransportError("Attempt budget exhausted")
                if self.body_bytes >= self.limits.total_bytes:
                    raise TransportError("Response body budget exhausted")
                kind_limit = {"metadata": self.limits.metadata_bytes,
                              "inventory": self.limits.inventory_bytes,
                              "features": self.limits.feature_bytes}[request.kind]
                request = replace(request, response_limit=min(kind_limit, self.limits.total_bytes - self.body_bytes),
                                  header_limit=self.limits.header_bytes)
                self.attempts += 1
                started = self.clock()
                try:
                    response = self.exchange(request, timeout)
                except PreResponseFailure:
                    if self.clock() - started > timeout:
                        raise TransportError("Exchange exceeded phase timeout") from None
                    if self.retries >= self.limits.retries or self.attempts >= self.limits.attempts:
                        raise TransportError("Pre-response failure; retry budget exhausted") from None
                    self._remaining(deadline)
                    self.retries += 1
                    continue
                break
            try:
                if self.clock() - started > timeout:
                    raise TransportError("Exchange exceeded phase timeout")
                self._remaining(deadline)
                result = self._read_json(response, request.kind, deadline)
            finally:
                response.close()
            self._remaining(deadline)
            return result
        except TransportError:
            self.failed = True
            raise
        except Exception:
            self.failed = True
            raise TransportError("Exchange, framing or response processing failed") from None

    def _read_json(self, response, kind, deadline):
        if type(response.status) is not int or response.status != 200:
            raise TransportError("Non-success HTTP status; no redirect or retry")
        headers = {}
        size = 0
        if not isinstance(response.headers, (list, tuple)):
            raise TransportError("Invalid response headers")
        for pair in response.headers:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise TransportError("Invalid response header")
            key, val = pair
            if type(key) is not str or type(val) is not str or not key or not key.isascii() or not val.isascii():
                raise TransportError("Invalid response header")
            if re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", key) is None:
                raise TransportError("Invalid response header name")
            if any(ord(c) < 32 or ord(c) == 127 for c in key + val):
                raise TransportError("Invalid response header control character")
            size += len(key) + len(val) + 4
            if size > self.limits.header_bytes:
                raise TransportError("Response header budget exceeded")
            key = key.lower()
            if key in headers:
                # A strict pilot: reject repeated headers instead of guessing framing.
                raise TransportError("Duplicate response header")
            headers[key] = val.strip()

        ctype = headers.get("content-type", "").lower().replace(" ", "")
        if ctype not in ("application/json", "application/json;charset=utf-8"):
            raise TransportError("Unexpected JSON content type")
        if headers.get("content-encoding", "identity").lower() != "identity":
            raise TransportError("Compressed response not accepted")
        limit = {"metadata": self.limits.metadata_bytes, "inventory": self.limits.inventory_bytes,
                 "features": self.limits.feature_bytes}[kind]
        available = min(limit, self.limits.total_bytes - self.body_bytes)
        if available <= 0:
            raise TransportError("Response body budget exhausted")
        length = headers.get("content-length")
        mode = headers.get("transfer-encoding")
        if length is not None:
            if mode is not None or not length.isascii() or not length.isdecimal() or len(length) > 10:
                raise TransportError("Ambiguous or invalid HTTP framing")
            length = int(length)
            if not 0 < length <= available:
                raise TransportError("Declared response size outside budget")
            available = min(available, length)
        elif mode is None or mode.lower() != "chunked":
            raise TransportError("Explicit response framing required")

        body = bytearray()
        # The injected exchange must supply decoded chunk framing, not decoded
        # compression. Read at most the available budget (+1 rejection sentinel).
        while True:
            requested = min(65536, available - len(body) + 1)
            timeout = self._remaining(deadline)
            started = self.clock()
            part = response.read(requested, timeout)
            if type(part) is not bytes:
                raise TransportError("Invalid byte response")
            self.body_bytes += len(part)
            if self.clock() - started > timeout:
                raise TransportError("Read exceeded phase timeout")
            self._remaining(deadline)
            if len(part) > requested or len(body) + len(part) > available:
                raise TransportError("Response body limit exceeded")
            if not part:
                break
            body.extend(part)
        if not body or (length is not None and len(body) != length):
            raise TransportError("Empty or truncated HTTP body")
        try:
            value = json.loads(body.decode("utf-8"), object_pairs_hook=_pairs,
                               parse_constant=_constant, parse_float=_float)
        except (ValueError, RecursionError, UnicodeError):
            raise TransportError("Invalid strict UTF-8 JSON") from None
        self._remaining(deadline)
        if type(value) is not dict or "error" in value:
            raise TransportError("Invalid or failed source JSON")
        return value
