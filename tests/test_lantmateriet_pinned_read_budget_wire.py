"""Actual Azure SDK range pipeline against a network-free, lazy fixture.

The budget is reserved at every simulated wire dispatch, including retries.
No package is fully materialized in either the fixture or verifier.
"""
import re
import tracemalloc
import unittest
from urllib.parse import unquote, urlsplit
from unittest.mock import patch

from azure.core import MatchConditions
from azure.storage.blob import ContainerClient

from scripts.lantmateriet_pinned_read_budget import (
    Chunk, Head, MAX_CHUNK, ReadBudgetExceeded, verify_package,
)
from scripts.lantmateriet_pinned_sdk_candidate import _NO_RETRY
from tests.test_lantmateriet_pinned_read_budget import ETAG, NAME, expected, make, payload
from tests.test_lantmateriet_pinned_sdk_wire import CONTAINER, HOST, STAMP, Wire


class BudgetWire(Wire):
    """Reuse #1846 response harness, but generate only approved requested bytes."""
    def __init__(self, budget):
        super().__init__()
        self.budget = budget
        self.attempted = 0
        self.forwarded = []
        self.breaks = 0

    def send(self, request, **kwargs):
        self.attempted += 1
        url = urlsplit(request.url)
        h = {str(k).lower(): str(v) for k, v in request.headers.items()}
        if (url.scheme != "https" or url.netloc != HOST or url.query
                or not url.path.startswith(f"/{CONTAINER}/") or self.attempted > 110
                or "authorization" in h):
            raise AssertionError("unexpected SDK route; no network")
        name = unquote(url.path).removeprefix(f"/{CONTAINER}/")
        method = request.method
        if method == "HEAD":
            self.budget.reserve(method, name, etag=h.get("if-match"))
            self.forwarded.append((method, None, None))
            return self.response(request, 200, headers={
                "Content-Length": str(self.budget.expected_bytes), "ETag": ETAG,
                "Last-Modified": STAMP, "x-ms-blob-type": "BlockBlob",
                "Content-Type": "application/octet-stream"})
        if method != "GET":
            self.budget.reserve(method, name)
            raise AssertionError("unexpected dispatch")
        match = re.fullmatch(r"bytes=([0-9]+)-([0-9]+)", h.get("x-ms-range", h.get("range", "")))
        if not match:
            raise AssertionError("missing bounded range")
        start, end = map(int, match.groups())
        length = end-start+1
        # Reserve before generating even one byte or forwarding the request.
        self.budget.reserve(method, name, etag=h.get("if-match"), offset=start, length=length)
        self.forwarded.append((method, start, length))
        broken = self.breaks > 0
        if broken:
            self.breaks -= 1
        return self.response(request, 206, raw=payload(start, length), broken=broken,
                             headers={"ETag": ETAG, "Last-Modified": STAMP,
                                      "Content-Range": f"bytes {start}-{end}/{self.budget.expected_bytes}",
                                      "x-ms-blob-type": "BlockBlob",
                                      "Content-Type": "application/octet-stream"})


class SdkRangeSource:
    """Test-only SDK invocation mapping; not the production activation adapter."""
    def __init__(self, client):
        self.client = client

    def head(self, name):
        props = self.client.get_blob_client(name).get_blob_properties(**_NO_RETRY)
        return Head(props.size, props.etag)

    def read_at(self, name, etag, offset, length):
        stream = self.client.get_blob_client(name).download_blob(
            offset=offset, length=length, etag=etag,
            match_condition=MatchConditions.IfNotModified, max_concurrency=1, **_NO_RETRY)
        return Chunk(stream.readall(), stream.properties.etag)


class ActualSdkBudgetTests(unittest.TestCase):
    def setUp(self):
        for target in ("socket.getaddrinfo", "socket.socket.connect", "socket.socket.connect_ex",
                       "requests.sessions.Session.send"):
            guard = patch(target, side_effect=AssertionError("real network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def create(self, budget):
        wire = BudgetWire(budget)
        client = ContainerClient(f"https://{HOST}", CONTAINER, credential=None, transport=wire)
        self.addCleanup(client.close)
        return SdkRangeSource(client), wire

    def test_large_package_real_sdk_exact_ranges_and_memory(self):
        size = 74_293_248
        b = make(size)
        source, wire = self.create(b)
        sha = expected(size)
        tracemalloc.start()
        try:
            result = verify_package(source, b, expected_sha256=sha)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(result.bytes_verified, size)
        self.assertEqual(result.reserved_range_bytes, size)
        expected_ranges = [("GET", i, min(MAX_CHUNK, size-i)) for i in range(0, size, MAX_CHUNK)]
        self.assertEqual(wire.forwarded, [("HEAD", None, None)]+expected_ranges)
        self.assertEqual(wire.attempted, result.forwarded_requests)
        self.assertLess(peak, 16*MAX_CHUNK)
        print(f"actual SDK synthetic read: bytes={size} requests={wire.attempted} python_peak={peak}")

    def test_internal_retry_charges_again_then_succeeds(self):
        size = MAX_CHUNK
        b = make(size, requests=3, reserve=2*size)
        source, wire = self.create(b)
        wire.breaks = 1
        with patch("azure.storage.blob._download.time.sleep"):
            result = verify_package(source, b, expected_sha256=expected(size))
        self.assertEqual(result.forwarded_requests, 3)
        self.assertEqual(result.reserved_range_bytes, 2*size)
        self.assertEqual(wire.forwarded, [("HEAD", None, None), ("GET", 0, size), ("GET", 0, size)])

    def test_byte_budget_stops_internal_retry_before_dispatch(self):
        size = MAX_CHUNK
        b = make(size, requests=10, reserve=size)
        source, wire = self.create(b)
        wire.breaks = 3
        with patch("azure.storage.blob._download.time.sleep"):
            with self.assertRaises(ReadBudgetExceeded):
                verify_package(source, b, expected_sha256=expected(size))
        self.assertEqual(wire.forwarded, [("HEAD", None, None), ("GET", 0, size)])
        self.assertEqual(wire.attempted, 3)
        self.assertEqual(b.reserved_range_bytes, size)
        self.assertEqual(b.blocked_requests, 1)

    def test_request_budget_stops_third_get_even_with_byte_headroom(self):
        size = MAX_CHUNK
        b = make(size, requests=3, reserve=3*size)
        source, wire = self.create(b)
        wire.breaks = 3
        with patch("azure.storage.blob._download.time.sleep"):
            with self.assertRaises(ReadBudgetExceeded):
                verify_package(source, b, expected_sha256=expected(size))
        self.assertEqual(wire.forwarded, [("HEAD", None, None), ("GET", 0, size), ("GET", 0, size)])
        self.assertEqual(wire.attempted, 4)
        self.assertEqual(b.reserved_range_bytes, 2*size)
        self.assertEqual(b.blocked_requests, 1)


if __name__ == "__main__":
    unittest.main()
