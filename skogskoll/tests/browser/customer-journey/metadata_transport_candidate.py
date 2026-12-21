"""Inert transport rehearsal. No socket, process, TLS or HTTP factory is provided.

Only an injected exchange and clock are used; neither test success nor the
returned report attests runtime limits, actual transport or authorization.
"""
from dataclasses import dataclass
import re
from urllib.parse import urlsplit

from review_runtime_metadata import (DIGEST, INDEX_TYPES, MANIFEST_FOR, MAX_BYTES,
                                     MAX_REQUEST_SECONDS, MAX_SECONDS, REGISTRY,
                                     RELEASE, TAG, Hold, need, review, review_prefix)

NS = 1_000_000_000
MS = 1_000_000
MAX_HEADER_CHARS = 32 * 1024


@dataclass(frozen=True)
class Request:
    url: str
    media_types: tuple
    expected_bytes: int | None
    remaining_bytes: int
    timeout_ns: int


def request_parts(request):
    """Return exact hostname/path only; reject other endpoints and policies."""
    need(type(request) is Request, "request_type")
    url = request.url
    need(type(url) is str and type(request.media_types) is tuple, "request_scope")
    if url == TAG:
        need(request.media_types == INDEX_TYPES and request.expected_bytes is None, "request_scope")
    elif url == RELEASE:
        need(request.media_types == ("application/json",) and request.expected_bytes is None,
             "request_scope")
    else:
        need(url.startswith(REGISTRY) and DIGEST.fullmatch(url[len(REGISTRY):])
             and request.media_types in tuple((t,) for t in MANIFEST_FOR.values())
             and type(request.expected_bytes) is int
             and 0 < request.expected_bytes <= MAX_BYTES, "request_scope")
    need(type(request.remaining_bytes) is int and 0 < request.remaining_bytes <= MAX_BYTES
         and (request.expected_bytes is None or request.expected_bytes <= request.remaining_bytes)
         and type(request.timeout_ns) is int and 0 < request.timeout_ns <= MAX_REQUEST_SECONDS * NS,
         "request_budget")
    parts = urlsplit(url)
    return parts.hostname, parts.path


def read_response(response, request):
    """Read one explicitly length-framed identity body; no redirects or decompression."""
    need(type(response.status) is int and response.status == 200, "http_status")
    fields = response.getheaders()
    need(type(fields) is list and len(fields) <= 100, "header_bounds")
    observed = {}
    total = 0
    relevant = {"content-length", "content-type", "content-encoding", "transfer-encoding",
                "docker-content-digest", "location", "www-authenticate", "proxy-authenticate"}
    for field in fields:
        need(type(field) is tuple and len(field) == 2
             and all(type(x) is str for x in field), "header_shape")
        key, value = field
        total += len(key) + len(value)
        need(total <= MAX_HEADER_CHARS and "\r" not in value and "\n" not in value,
             "header_bounds")
        key = key.lower()
        if key in relevant:
            need(key not in observed, "duplicate_header")
            observed[key] = value.strip()
    need(not any(k in observed for k in ("location", "www-authenticate", "proxy-authenticate",
                                         "transfer-encoding")), "response_scope")
    need(observed.get("content-encoding", "identity").lower() == "identity", "content_encoding")
    media = observed.get("content-type")
    need(media in request.media_types, "media_type")
    length = observed.get("content-length", "")
    need(re.fullmatch(r"[1-9][0-9]{0,6}", length), "content_length")
    size = int(length)
    need(size <= request.remaining_bytes, "byte_bounds")
    need(request.expected_bytes is None or size == request.expected_bytes, "child_binding")
    content_digest = observed.get("docker-content-digest")
    if request.url == RELEASE:
        need(content_digest is None, "unexpected_digest")
    else:
        need(type(content_digest) is str and DIGEST.fullmatch(content_digest), "registry_digest")
    body = response.read(size)
    need(type(body) is bytes and len(body) == size, "body_length")
    return dict(status=200, media_type=media, content_digest=content_digest, body=body)


def exchange_with_factory(request, connection_factory):
    """One direct connection candidate; supplied factory must be separately reviewed.

    No default factory or CLI. Timeout is a requested socket timeout, not a hard
    DNS/TLS/read deadline. No credentials, proxy, cookie, redirect or retry logic.
    """
    host, path = request_parts(request)
    connection = connection_factory(host, 443, request.timeout_ns / NS)
    try:
        connection.request("GET", path, headers={
            "Accept": ", ".join(request.media_types),
            "Accept-Encoding": "identity", "Connection": "close",
        })
        return read_response(connection.getresponse(), request)
    finally:
        connection.close()


def collect(exchange, clock_ns):
    """No default exchange/clock; validate each prefix before another request."""
    rows = []
    calls = 0
    report = review([])
    def now():
        try:
            return clock_ns()
        except Exception:
            raise Hold("clock_failed") from None

    try:
        origin = now()
        need(type(origin) is int and origin >= 0, "clock_invalid")
        previous_end = origin
        for _ in range(3):
            prefix = review_prefix(rows)
            need("next_url" in prefix, prefix["reason"])
            start = now()
            need(type(start) is int and previous_end <= start, "clock_invalid")
            timeout = min(MAX_REQUEST_SECONDS * NS, MAX_SECONDS * NS - (start - origin))
            request = Request(prefix["next_url"], prefix["next_media_types"],
                              prefix["next_expected_bytes"], MAX_BYTES - prefix["body_bytes"],
                              timeout)
            request_parts(request)
            calls += 1
            try:
                reply = exchange(request)
            except Exception:
                raise Hold("exchange_failed") from None
            end = now()
            need(type(end) is int and start <= end, "clock_invalid")
            need(end - start <= timeout and end - origin <= MAX_SECONDS * NS, "time_bounds")
            previous_end = end
            need(type(reply) is dict and set(reply) == {"status", "media_type", "content_digest", "body"},
                 "reply_fields")
            rows.append(dict(reply, url=request.url, method="GET", redirected=False,
                             credentials=False, retried=False, start_ms=(start-origin)//MS,
                             end_ms=(end-origin)//MS))
            report = review_prefix(rows)
            if len(rows) < 3:
                need("next_url" in report, report["reason"])
        report = review(rows)
    except Hold as exc:
        report = dict(report, metadata_status="unverified", reason=str(exc))
    except Exception:
        report = dict(report, metadata_status="unverified", reason="exchange_or_clock_failed")
    for key in ("next_url", "next_media_types", "next_expected_bytes"):
        report.pop(key, None)
    return dict(report, exchange_calls=calls, status="hold", transport_verified=False,
                acquisition_authorized=False, execution_authorized=False,
                hard_deadline_verified=False, network_bytes_verified=False)
