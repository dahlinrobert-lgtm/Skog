"""Common *offline* acquisition-policy rehearsal, no network or file I/O.

Normalized records and traces are supplied by fixtures, not authenticated
provider responses. No client, transport adapter, retry, custody or authority.
Use a provider-specific mapper only after its protocol/rights are qualified.
"""
from dataclasses import dataclass
import hashlib
import re
from urllib.parse import urlsplit

MAX_BYTES = 8 * 1024 * 1024  # candidate ceiling, not a universal source limit
MAX_TIME_MS = 60_000
MAX_CHUNKS = 4096
MAX_HEADER_BYTES = 4096


@dataclass(frozen=True)
class Scope:
    provider: str
    namespace: str
    revision: str


@dataclass(frozen=True)
class Record:
    scope: Scope
    object_id: str
    version: str
    size: int
    sha256: str
    expires_at: int  # explicit synthetic UTC epoch; unknown -> HOLD


@dataclass(frozen=True)
class Observation:
    before: Scope
    after: Scope
    candidates: tuple
    reported_total: int
    exact: Record | None
    observed_at: int


@dataclass(frozen=True)
class Policy:
    scope: Scope
    selected_id: str
    source_url: str
    redirect_host: str | None
    media_type: str
    byte_limit: int
    time_limit_ms: int


@dataclass(frozen=True)
class Hop:
    request_url: str
    method: str
    auth_present: bool
    cookie_present: bool
    status: int
    headers: tuple
    elapsed_ms: int


@dataclass(frozen=True)
class Transfer:
    hops: tuple
    chunks: tuple
    eof: bool
    body_elapsed_ms: int
    observed_at: int


@dataclass(frozen=True)
class Result:
    classification: str
    reason: str
    bytes_verified: int = 0
    decision: str = "HOLD"
    live_acquisition_allowed: bool = False
    publication_allowed: bool = False
    custody_verified: bool = False
    authenticated_provenance: bool = False


class _Reject(ValueError):
    pass


def _need(ok, reason):
    if not ok:
        raise _Reject(reason)


def _token(x):
    return type(x) is str and 0 < len(x) <= 256 and all(33 <= ord(c) <= 126 for c in x)


def _integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def _scope(s):
    return type(s) is Scope and all(_token(x) for x in (s.provider, s.namespace, s.revision))


def _url(value):
    # Synthetic origins only. No real URLs, userinfo, fragments, IPs, ports or
    # noncanonical hostname spelling; exact query is compared, not normalized.
    _need(type(value) is str and 0 < len(value) <= 2048
          and all(33 <= ord(c) <= 126 for c in value) and "\\" not in value,
          "url")
    try:
        p = urlsplit(value)
        _need(p.scheme == "https" and p.netloc == p.hostname
              and p.hostname is not None and p.hostname.endswith(".invalid")
              and re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)*\.invalid", p.hostname)
              and p.path.startswith("/") and "#" not in value, "url")
        return p
    except ValueError:
        raise _Reject("url") from None


def _policy(p):
    _need(type(p) is Policy and _scope(p.scope) and _token(p.selected_id)
          and _integer(p.byte_limit, 1, MAX_BYTES)
          and _integer(p.time_limit_ms, 1, MAX_TIME_MS)
          and p.media_type in ("application/zip", "application/json",
                               "application/octet-stream", "application/geo+json"),
          "policy")
    src = _url(p.source_url)
    if p.redirect_host is not None:
        _need(type(p.redirect_host) is str
              and _url("https://" + p.redirect_host + "/").hostname == p.redirect_host
              and p.redirect_host != src.hostname, "redirect_policy")


def _pin(p, obs):
    _policy(p)
    _need(type(obs) is Observation and _scope(obs.before) and _scope(obs.after)
          and obs.before == p.scope == obs.after
          and _integer(obs.observed_at, 1, 2**63 - 1), "scope_or_revision")
    _need(type(obs.candidates) is tuple and len(obs.candidates) == 1
          and type(obs.reported_total) is int and obs.reported_total == 1,
          "selection")
    rec = obs.candidates[0]
    _need(type(rec) is Record and _scope(rec.scope) and rec.scope == p.scope
          and _token(rec.object_id) and rec.object_id == p.selected_id
          and _token(rec.version), "object_identity")
    _need(_integer(rec.size, 1, p.byte_limit)
          and type(rec.sha256) is str
          and re.fullmatch(r"[0-9a-f]{64}", rec.sha256) is not None,
          "byte_pin")
    _need(_integer(rec.expires_at, obs.observed_at + 1, 2**63 - 1), "expiry")
    # Validate exact record independently: Python equality alone treats
    # bool==int and float==int; reject alternate types even on equality.
    exact = obs.exact
    _need(type(exact) is Record and _scope(exact.scope)
          and _token(exact.object_id) and _token(exact.version)
          and _integer(exact.size, 1, p.byte_limit)
          and _integer(exact.expires_at, obs.observed_at + 1, 2**63 - 1)
          and type(exact.sha256) is str and exact == rec, "exact_readback")
    return rec


def review_pin(policy, observation):
    try:
        _pin(policy, observation)
        return Result("synthetic_pin_consistent", "ok")
    except _Reject as e:
        return Result("unverified", str(e))


def _headers(values):
    _need(type(values) is tuple and len(values) <= 64, "header_shape")
    out, size = {}, 0
    for pair in values:
        _need(type(pair) is tuple and len(pair) == 2, "header_shape")
        key, val = pair
        _need(type(key) is str and type(val) is str and 0 < len(key) <= 128
              and 0 < len(val) <= MAX_HEADER_BYTES
              and re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", key) is not None
              and all(32 <= ord(c) <= 126 for c in val) and val.strip() == val,
              "header_shape")
        size += len(key) + len(val) + 4
        key = key.lower()
        _need(size <= MAX_HEADER_BYTES and key not in out, "header_budget_or_duplicate")
        out[key] = val
    return out


def _hop(h):
    _need(type(h) is Hop and h.method == "GET"
          and type(h.auth_present) is bool and type(h.cookie_present) is bool
          and type(h.status) is int and _integer(h.elapsed_ms, 0, MAX_TIME_MS),
          "hop")
    _url(h.request_url)
    return _headers(h.headers)


def _redirect_location(policy, status, headers):
    _need(policy.redirect_host is not None and status == 302
          and headers.get("content-length") == "0"
          and not ({"transfer-encoding", "content-encoding", "set-cookie"} & headers.keys())
          and "location" in headers, "redirect")
    location = headers["location"]
    target = _url(location)
    _need(target.hostname == policy.redirect_host, "redirect_origin")
    return location


def _response_length(policy, rec, status, headers):
    _need(status == 200 and not ({"location", "transfer-encoding", "set-cookie"} & headers.keys())
          and headers.get("content-encoding", "identity") == "identity"
          and headers.get("content-type") == policy.media_type,
          "response_policy")
    length = headers.get("content-length")
    _need(type(length) is str and re.fullmatch(r"[1-9][0-9]{0,9}", length)
          and int(length) == rec.size, "length")
    return int(length)


def review_transfer(policy, observation, transfer):
    """Check normalized trace and resident synthetic chunks, not wire limits.

    No adapter callbacks or body data returned. Each input must already have
    been framed by a separately qualified transport. Unknown length, transfer
    coding, compression and additional redirects are deliberately denied.
    """
    try:
        rec = _pin(policy, observation)
        _need(type(transfer) is Transfer
              and _integer(transfer.observed_at, observation.observed_at, rec.expires_at - 1)
              and type(transfer.hops) is tuple and len(transfer.hops) in (1, 2),
              "transfer_scope")
        first = transfer.hops[0]
        headers = _hop(first)
        _need(first.request_url == policy.source_url and not first.cookie_present,
              "request_binding")
        if len(transfer.hops) == 2:
            location = _redirect_location(policy, first.status, headers)
            last = transfer.hops[1]
            headers = _hop(last)
            _need(last.request_url == location
                  and not last.auth_present and not last.cookie_present, "redirect_binding_or_auth")
        else:
            last = first
        _response_length(policy, rec, last.status, headers)
        _need(_integer(transfer.body_elapsed_ms, 0, MAX_TIME_MS)
              and sum(h.elapsed_ms for h in transfer.hops) + transfer.body_elapsed_ms
              <= policy.time_limit_ms, "deadline")
        _need(type(transfer.eof) is bool and transfer.eof
              and type(transfer.chunks) is tuple and 0 < len(transfer.chunks) <= MAX_CHUNKS,
              "framing")
        n, hasher = 0, hashlib.sha256()
        for chunk in transfer.chunks:
            _need(type(chunk) is bytes and 0 < len(chunk) <= rec.size - n,
                  "body_budget")
            n += len(chunk)
            hasher.update(chunk)
        _need(n == rec.size, "short_body")
        _need(hasher.hexdigest() == rec.sha256, "digest")
        return Result("synthetic_bytes_consistent", "ok", n)
    except _Reject as e:
        return Result("unverified", str(e))
