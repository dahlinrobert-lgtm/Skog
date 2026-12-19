"""Offline-only version-specific SDK streaming read rehearsal.

A trusted local wire fixture calls before_dispatch before each actual SDK
request, and accept_response before giving any response entity to the SDK.
Not a live transport/parser, not a production reader or activation input.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit

from scripts.lantmateriet_pinned_activation import MAX_MANIFEST, MAX_PACKAGE, _hash
from scripts.lantmateriet_pinned_version_custody import VersionPin, VersionSnapshot, _pin
from scripts.lantmateriet_pinned_read_budget import (
    Chunk, Head, MAX_CHUNK, Policy, ReadBudget, ReadBudgetExceeded,
    VerificationReceipt, verify_package,
)
from scripts.lantmateriet_pinned_response_guard import EnvelopePolicy, ResponseGuard

_PACKAGE = re.compile(r"deliveries/[A-Za-z0-9][A-Za-z0-9._-]{0,99}/packages/[0-9]{4}\.zip")
_MANIFEST = re.compile(r"deliveries/[A-Za-z0-9][A-Za-z0-9._-]{0,99}/manifest\.json")
_RANGE = re.compile(r"bytes=([0-9]{1,9})-([0-9]{1,9})")


@dataclass(frozen=True)
class VersionDigestReceipt:
    pin: VersionPin
    digest: VerificationReceipt


class VersionReadGate:
    """One-use exact scope/version/HTTP route and range/response session."""

    def __init__(self, pin, *, duration_ns=30_000_000_000):
        if type(pin) is not VersionPin or type(pin.name) is not str:
            raise ReadBudgetExceeded("invalid pinned object")
        is_manifest = _MANIFEST.fullmatch(pin.name) is not None
        if not is_manifest and not _PACKAGE.fullmatch(pin.name):
            raise ReadBudgetExceeded("outside exact delivery read scope")
        _pin(pin, pin.name, MAX_MANIFEST if is_manifest else MAX_PACKAGE)
        self.pin = pin
        ranges = (pin.size + MAX_CHUNK - 1) // MAX_CHUNK
        self.budget = ReadBudget(name=pin.name, expected_bytes=pin.size,
                                 expected_etag=pin.etag,
                                 policy=Policy(ranges+1, pin.size, MAX_CHUNK, 1),
                                 manifest_only=is_manifest)
        self.guard = ResponseGuard(self.budget, EnvelopePolicy(duration_ns, 32, 4096, pin.size),
                                   expected_version_id=pin.version_id)

    def before_dispatch(self, method, url, headers):
        """For the actual request URL, not caller kwargs. Reject before dispatch."""
        try:
            self.guard.check_time()
            if type(url) is not str or len(url) > 1024 or any(ord(c) < 33 or ord(c) > 126 for c in url):
                self.guard.stop("invalid URL")
            p = self.pin
            u = urlsplit(url)
            query = parse_qsl(u.query, keep_blank_values=True, strict_parsing=True,
                              max_num_fields=1, encoding="ascii", errors="strict")
            if (u.scheme != "https" or u.netloc != f"{p.scope.account}.blob.core.windows.net"
                    or u.path != f"/{p.scope.container}/{p.name}" or u.fragment or "#" in url
                    or query != [("versionid", p.version_id)]):
                self.guard.stop("versioned request route mismatch")
            h = {}
            for name, value in headers:
                if type(name) is not str or type(value) is not str or name.lower() in h:
                    self.guard.stop("ambiguous request headers")
                h[name.lower()] = value
            # This local rehearsal carries no credentials or alternate selectors.
            if any(k in h for k in ("authorization", "x-ms-copy-source", "x-ms-version-id",
                                    "if-none-match", "if-modified-since", "if-unmodified-since")):
                self.guard.stop("unexpected request condition")
            if method == "HEAD":
                if any(k in h for k in ("if-match", "range", "x-ms-range")):
                    self.guard.stop("unexpected HEAD condition")
                self.guard.before_dispatch("HEAD")
                self.budget.reserve("HEAD", p.name)
            elif method == "GET":
                if "range" in h and "x-ms-range" in h:
                    self.guard.stop("ambiguous range")
                match = _RANGE.fullmatch(h.get("x-ms-range", h.get("range", "")))
                if not match:
                    self.guard.stop("missing bounded range")
                begin, end = map(int, match.groups())
                length = end-begin+1
                self.guard.before_dispatch("GET", offset=begin, length=length)
                self.budget.reserve("GET", p.name, etag=h.get("if-match"),
                                    offset=begin, length=length)
            else:
                self.guard.stop("unexpected method")
        except ReadBudgetExceeded:
            self.budget.close()
            raise
        except Exception:
            self.guard.stop("invalid versioned request")

    def accept_response(self, status, pairs, raw):
        return self.guard.accept(status, pairs, raw)


class _SdkVersionSource:
    def __init__(self, container, gate):
        self.container, self.gate = container, gate

    def head(self, name):
        from scripts.lantmateriet_pinned_sdk_candidate import _NO_RETRY
        props = self.container.get_blob_client(name, version_id=self.gate.pin.version_id).get_blob_properties(**_NO_RETRY)
        self.gate.guard.check_time()
        # The response version was independently checked at the fixture wire.
        if getattr(props, "version_id", None) != self.gate.pin.version_id:
            self.gate.guard.stop("SDK HEAD version mismatch")
        return Head(props.size, props.etag)

    def read_at(self, name, etag, offset, length):
        from azure.core import MatchConditions
        from scripts.lantmateriet_pinned_sdk_candidate import _NO_RETRY
        stream = self.container.get_blob_client(name, version_id=self.gate.pin.version_id).download_blob(
            offset=offset, length=length, etag=etag,
            match_condition=MatchConditions.IfNotModified, max_concurrency=1, **_NO_RETRY)
        raw = stream.readall()
        self.gate.guard.check_time()
        if getattr(stream.properties, "version_id", None) != self.gate.pin.version_id:
            self.gate.guard.stop("SDK GET version mismatch")
        return Chunk(raw, stream.properties.etag)


def _verify_source(source, gate):
    if type(gate) is not VersionReadGate:
        raise ReadBudgetExceeded("invalid versioned session")
    receipt = verify_package(source, gate.budget,
                             expected_sha256=gate.pin.sha256)
    if (gate.guard.observed_body_bytes != gate.pin.size
            or gate.guard.response_count != receipt.forwarded_requests):
        gate.guard.stop("incomplete response evidence")
    return VersionDigestReceipt(gate.pin, receipt)


def verify_version_sdk(container, gate):
    """Digest receipt only; no complete bytes, no CAS, no active-reader routing."""
    return _verify_source(_SdkVersionSource(container, gate), gate)


class _CaptureSource:
    def __init__(self, source, gate):
        self.source, self.gate = source, gate
        self.parts = bytearray()

    def head(self, name):
        return self.source.head(name)

    def read_at(self, name, etag, offset, length):
        chunk = self.source.read_at(name, etag, offset, length)
        if (type(chunk.raw) is not bytes or len(chunk.raw) != length
                or len(self.parts) != offset or offset + length > self.gate.pin.size):
            self.gate.guard.stop("invalid full-byte capture")
        self.parts.extend(chunk.raw)
        return chunk


def read_full_version_sdk(container, gate, *, max_bytes):
    """Explicit bounded buffer, released only after the shared wire/byte gate.

    Full-byte mode has additional memory cost (capture + immutable copy).
    Trusted local SDK fixture only, not a production transport or deadline.
    """
    return _capture_full_version(_SdkVersionSource(container, gate), gate, max_bytes=max_bytes)


def _capture_full_version(source, gate, *, max_bytes):
    """Shared bounded capture for the SDK and trusted offline range fixture."""
    if (type(gate) is not VersionReadGate or type(max_bytes) is not int
            or not gate.pin.size <= max_bytes <= MAX_PACKAGE):
        raise ReadBudgetExceeded("invalid full-byte capture cap")
    source = _CaptureSource(source, gate)
    try:
        _verify_source(source, gate)
        raw = bytes(source.parts)
        if len(raw) != gate.pin.size or _hash(raw) != gate.pin.sha256:
            gate.guard.stop("full-byte capture differs from verified pin")
        return VersionSnapshot(gate.pin, raw)
    finally:
        source.parts.clear()
