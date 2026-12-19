"""Offline-only bounded streaming verification candidate.

This is NOT the existing activation transport (which requires complete bytes).
A trusted, single-threaded source must reserve every HTTP dispatch at its
transport boundary, before forwarding, including SDK-internal retries. Reserved
range bytes are a conservative requested-payload budget, not wire billing or
an authoritative bound on an untrusted HTTP response, headers, or RSS.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Protocol

from scripts.lantmateriet_pinned_activation import MAX_MANIFEST, MAX_PACKAGE

MAX_CHUNK = 1024 * 1024
_NAME = re.compile(r"deliveries/[A-Za-z0-9][A-Za-z0-9._-]{0,99}/packages/[0-9]{4}\.zip")
_MANIFEST = re.compile(r"deliveries/[A-Za-z0-9][A-Za-z0-9._-]{0,99}/manifest\.json")
_ETAG = re.compile(r'"[!#-+\--~]{1,253}"')
_SHA = re.compile(r"[0-9a-f]{64}")


class ReadBudgetExceeded(RuntimeError):
    """Stop; do not retry/rebase the read session."""


@dataclass(frozen=True)
class Head:
    size: int
    etag: str


@dataclass(frozen=True)
class Chunk:
    raw: bytes
    etag: str


@dataclass(frozen=True)
class Policy:
    max_requests: int
    max_reserved_bytes: int
    chunk_bytes: int
    max_attempts_per_range: int


@dataclass(frozen=True)
class VerificationReceipt:
    sha256: str
    bytes_verified: int
    etag: str
    forwarded_requests: int
    reserved_range_bytes: int
    largest_chunk_bytes: int
    live_readiness_verified: bool = False


class ReadBudget:
    """One-use read-session accounting; no refund on failed/partial response.

    The expected dispatch is set by the verifier. A range may be repeated only
    at the identical offset, length, revision and object. All other requests
    latch the session closed, including HEAD repeats and unexpected writes.
    """

    def __init__(self, *, name: str, expected_bytes: int, expected_etag: str, policy: Policy, manifest_only: bool = False):
        pattern = _MANIFEST if manifest_only else _NAME
        cap = MAX_MANIFEST if manifest_only else MAX_PACKAGE
        if (type(manifest_only) is not bool or type(name) is not str or not pattern.fullmatch(name)
                or type(expected_bytes) is not int or not 0 < expected_bytes <= cap
                or type(expected_etag) is not str or not _ETAG.fullmatch(expected_etag)
                or type(policy) is not Policy
                or any(type(value) is not int for value in (policy.max_requests, policy.max_reserved_bytes,
                      policy.chunk_bytes, policy.max_attempts_per_range))
                or not 2 <= policy.max_requests <= 1024
                or not expected_bytes <= policy.max_reserved_bytes <= 3 * cap
                or not 0 < policy.chunk_bytes <= MAX_CHUNK
                or not 1 <= policy.max_attempts_per_range <= 3):
            raise ReadBudgetExceeded("invalid approved read scope or budget")
        self.name = name
        self.expected_bytes = expected_bytes
        self.expected_etag = expected_etag
        self.policy = policy
        self.forwarded_requests = 0
        self.reserved_range_bytes = 0
        self.blocked_requests = 0
        self._closed = False
        self._started = False
        self._expected = None
        self._step_attempts = 0

    def close(self):
        self._closed = True
        self._expected = None

    def _deny(self, reason):
        self.blocked_requests += 1
        self.close()
        raise ReadBudgetExceeded(reason)

    def start(self):
        if self._closed or self._started:
            self._deny("read session cannot be reused")
        self._started = True
        self._expected = ("HEAD", self.name, None, None, None)
        self._step_attempts = 0

    def expect_range(self, offset, length):
        if (self._closed or not self._started or self._expected is not None
                or type(offset) is not int or type(length) is not int
                or offset < 0 or not 0 < length <= self.policy.chunk_bytes
                or offset + length > self.expected_bytes):
            self._deny("invalid range phase")
        self._expected = ("GET", self.name, self.expected_etag, offset, length)
        self._step_attempts = 0

    def reserve(self, method, name, *, etag=None, offset=None, length=None):
        """Must be called immediately before a real dispatch; no side effects on denial."""
        if (self._closed or self._expected is None
                or (method, name, etag, offset, length) != self._expected
                or (method == "GET" and (type(offset) is not int or type(length) is not int))):
            self._deny("dispatch outside approved phase or revision")
        attempts = 1 if method == "HEAD" else self.policy.max_attempts_per_range
        cost = 0 if method == "HEAD" else length
        if (self._step_attempts >= attempts or self.forwarded_requests >= self.policy.max_requests
                or self.reserved_range_bytes + cost > self.policy.max_reserved_bytes):
            self._deny("read request or reserved-byte budget exhausted")
        self._step_attempts += 1
        self.forwarded_requests += 1
        self.reserved_range_bytes += cost

    def finish_phase(self):
        if self._closed or self._expected is None or self._step_attempts == 0:
            self._deny("missing accounted dispatch")
        self._expected = None


class RangeSource(Protocol):
    def head(self, name: str) -> Head: ...
    def read_at(self, name: str, etag: str, offset: int, length: int) -> Chunk: ...


def verify_package(source: RangeSource, budget: ReadBudget, *, expected_sha256: str) -> VerificationReceipt:
    """Return only a digest receipt. No package buffer, pointer write, or live readiness."""
    if type(expected_sha256) is not str or not _SHA.fullmatch(expected_sha256):
        budget.close()
        raise ReadBudgetExceeded("invalid approved SHA-256")
    budget.start()
    try:
        head = source.head(budget.name)
        budget.finish_phase()
        if (type(head) is not Head or type(head.size) is not int
                or head.size != budget.expected_bytes or head.etag != budget.expected_etag):
            raise ReadBudgetExceeded("object identity/size changed")
        digest = hashlib.sha256()
        offset = largest = 0
        while offset < head.size:
            length = min(budget.policy.chunk_bytes, head.size - offset)
            budget.expect_range(offset, length)
            chunk = source.read_at(budget.name, head.etag, offset, length)
            budget.finish_phase()
            if (type(chunk) is not Chunk or chunk.etag != head.etag
                    or type(chunk.raw) is not bytes or len(chunk.raw) != length):
                raise ReadBudgetExceeded("range revision or byte count mismatch")
            digest.update(chunk.raw)
            largest = max(largest, len(chunk.raw))
            offset += length
            del chunk
        if digest.hexdigest() != expected_sha256:
            raise ReadBudgetExceeded("package digest mismatch")
        return VerificationReceipt(digest.hexdigest(), offset, head.etag,
                                  budget.forwarded_requests, budget.reserved_range_bytes, largest)
    finally:
        budget.close()
