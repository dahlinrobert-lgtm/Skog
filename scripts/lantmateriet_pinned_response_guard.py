"""Offline-only response envelope / cooperative deadline candidate.

Call before an SDK receives/buffers a response. Requires a trusted parser that
preserves duplicate header fields, a bounded raw reader honoring read(n), and
a monotonic clock. No socket/HTTP parser, hard cancellation, TLS or billing
measurement is implemented here. Response-body bytes counted exclude framing,
headers and bytes already buffered below this boundary.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass

from scripts.lantmateriet_pinned_read_budget import MAX_CHUNK, ReadBudget, ReadBudgetExceeded

_HEADER = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
_DECIMAL = re.compile(r"(?:0|[1-9][0-9]{0,9})")
READ_STEP = 64 * 1024


@dataclass(frozen=True)
class EnvelopePolicy:
    duration_ns: int
    max_header_fields: int
    max_header_bytes: int
    max_observed_body_bytes: int


class ResponseGuard:
    """One-use read session; fail closed and close the associated read budget."""

    def __init__(self, budget: ReadBudget, policy: EnvelopePolicy, clock_ns=time.monotonic_ns, *, expected_version_id=None):
        if (type(budget) is not ReadBudget or type(policy) is not EnvelopePolicy
                or (expected_version_id is not None and (type(expected_version_id) is not str
                    or not 1 <= len(expected_version_id) <= 128
                    or any(not 33 <= ord(c) <= 126 for c in expected_version_id)))
                or any(type(v) is not int for v in (policy.duration_ns, policy.max_header_fields,
                        policy.max_header_bytes, policy.max_observed_body_bytes))
                or not 0 < policy.duration_ns <= 300_000_000_000
                or not 1 <= policy.max_header_fields <= 128
                or not 1 <= policy.max_header_bytes <= 32768
                or not budget.expected_bytes <= policy.max_observed_body_bytes <= budget.policy.max_reserved_bytes):
            raise ReadBudgetExceeded("invalid response envelope policy")
        self.budget = budget
        self.expected_version_id = expected_version_id
        self.policy = policy
        self._clock = clock_ns
        self._started = self._last = clock_ns()
        if type(self._started) is not int or self._started < 0:
            budget.close()
            raise ReadBudgetExceeded("invalid monotonic clock")
        self._failed = False
        self._dispatch = None
        self.observed_body_bytes = 0
        self.probe_bytes = 0
        self.response_count = 0
        self.largest_read_request = 0

    def stop(self, reason):
        self._failed = True
        self.budget.close()
        raise ReadBudgetExceeded(reason)

    def check_time(self):
        if self._failed:
            self.stop("response session stopped")
        now = self._clock()
        if (type(now) is not int or now < self._last
                or now - self._started >= self.policy.duration_ns):
            self.stop("response deadline exceeded or invalid clock")
        self._last = now

    def before_dispatch(self, method, *, offset=None, length=None):
        self.check_time()
        if self._dispatch is not None:
            self.stop("previous response unfinished")
        if method == "HEAD":
            if offset is not None or length is not None:
                self.stop("invalid HEAD interval")
        elif method == "GET":
            if (type(offset) is not int or type(length) is not int or offset < 0
                    or not 0 < length <= MAX_CHUNK or offset + length > self.budget.expected_bytes):
                self.stop("invalid response interval")
        else:
            self.stop("unexpected response method")
        self._dispatch = (method, offset, length)

    def _headers(self, pairs):
        fields, total = {}, 0
        for index, pair in enumerate(pairs):
            if index >= self.policy.max_header_fields:
                self.stop("too many response header fields")
            if type(pair) not in (tuple, list) or len(pair) != 2:
                self.stop("invalid header field")
            name, value = pair
            if (type(name) is not str or type(value) is not str
                    or len(name) + len(value) + 4 > self.policy.max_header_bytes
                    or not _HEADER.fullmatch(name)
                    or any(not 32 <= ord(ch) <= 126 for ch in value)):
                self.stop("invalid or oversized header field")
            total += len(name) + len(value) + 4
            if total > self.policy.max_header_bytes or name.lower() in fields:
                self.stop("duplicate or oversized headers")
            fields[name.lower()] = value
        return fields

    def _read(self, raw, count, *, probe=False):
        self.check_time()
        # A single-byte EOF probe is required even if the body budget is
        # exhausted. An observed extra byte is accounted and causes rejection.
        if not probe and self.observed_body_bytes + count > self.policy.max_observed_body_bytes:
            self.stop("observed payload budget exhausted")
        self.largest_read_request = max(self.largest_read_request, count)
        try:
            part = raw.read(count)
        except Exception:
            self.stop("raw reader failed")
        if type(part) is not bytes:
            self.stop("non-bytes response payload")
        self.observed_body_bytes += len(part)
        if probe:
            self.probe_bytes += len(part)
        if len(part) > count or self.observed_body_bytes > self.policy.max_observed_body_bytes:
            self.stop("oversized raw response")
        self.check_time()
        return part

    def accept(self, status, header_pairs, raw):
        """Validate one bounded entity before handing it to the SDK.

        The reader is closed even when an envelope is rejected. No partial data
        or error body is returned. A raw reader blocking past the deadline can
        only be rejected when it returns; OS-level cancellation is separate.
        """
        try:
            self.check_time()
            if self._dispatch is None:
                self.stop("unsolicited response")
            method, offset, length = self._dispatch
            self.response_count += 1
            h = self._headers(header_pairs)
            if ("transfer-encoding" in h or h.get("content-encoding", "identity") != "identity"
                    or h.get("etag") != self.budget.expected_etag
                    or (self.expected_version_id is not None
                        and h.get("x-ms-version-id") != self.expected_version_id)):
                self.stop("unsupported framing or revision")
            declared = h.get("content-length", "")
            if not _DECIMAL.fullmatch(declared):
                self.stop("missing or invalid Content-Length")
            if method == "HEAD":
                if status != 200 or int(declared) != self.budget.expected_bytes or "content-range" in h:
                    self.stop("invalid HEAD envelope")
                expected = 0
            else:
                if (status != 206 or int(declared) != length
                        or h.get("content-range") != f"bytes {offset}-{offset+length-1}/{self.budget.expected_bytes}"):
                    self.stop("invalid range envelope")
                expected = length
            result = bytearray()
            while len(result) < expected:
                part = self._read(raw, min(READ_STEP, expected-len(result)))
                if not part:
                    self.stop("truncated response body")
                result.extend(part)
            # Do not silently drop extra bytes beyond the agreed entity.
            if self._read(raw, 1, probe=True):
                self.stop("unexpected extra response byte")
            self.check_time()
            self._dispatch = None
            accepted = bytes(result)
        except ReadBudgetExceeded:
            self._failed = True
            self.budget.close()
            raise
        except Exception:
            self.stop("response envelope failed")
        finally:
            try:
                raw.close()
            except Exception:
                self.stop("response close failed")
        self.check_time()
        return accepted
