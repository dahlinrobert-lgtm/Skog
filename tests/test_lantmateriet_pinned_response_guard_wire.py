"""Actual SDK with response envelope guard in the local simulated transport.

Malformed entities are never handed to the SDK; this is not a real HTTP parser
or socket implementation. Network is blocked as in the previous SDK tests.
"""
import re
import unittest
from unittest.mock import patch

from azure.storage.blob import ContainerClient

from scripts.lantmateriet_pinned_read_budget import MAX_CHUNK, ReadBudgetExceeded, verify_package
from scripts.lantmateriet_pinned_response_guard import ResponseGuard
from tests.test_lantmateriet_pinned_read_budget import expected, make
from tests.test_lantmateriet_pinned_read_budget_wire import BudgetWire, SdkRangeSource
from tests.test_lantmateriet_pinned_response_guard import Body, Clock, policy
from tests.test_lantmateriet_pinned_sdk_wire import CONTAINER, HOST, STAMP


class GuardWire(BudgetWire):
    def __init__(self, budget, guard, clock):
        super().__init__(budget)
        self.guard, self.clock = guard, clock
        self.fault = None
        self.bodies = []
        self.sdk_responses = []

    def send(self, request, **kwargs):
        if request.method == "HEAD":
            self.guard.before_dispatch("HEAD")
        else:
            h = {str(k).lower(): str(v) for k, v in request.headers.items()}
            match = re.fullmatch(r"bytes=([0-9]+)-([0-9]+)", h.get("x-ms-range", h.get("range", "")))
            if not match:
                self.guard.stop("bad SDK range")
            start, end = map(int, match.groups())
            self.guard.before_dispatch("GET", offset=start, length=end-start+1)
        return super().send(request, **kwargs)

    def response(self, request, status, *, raw=b"", headers=None, broken=False):
        if broken:
            raise AssertionError("not a retry rehearsal")
        fields = {"Date": STAMP, "x-ms-request-id": "synthetic-http",
                  "x-ms-version": "2023-11-03", "Content-Length": str(len(raw))}
        fields.update(headers or {})
        pairs = list(fields.items())
        advance = 0
        if request.method == "GET":
            if self.fault == "length":
                pairs = [(k, str(len(raw)+1) if k.lower() == "content-length" else v) for k,v in pairs]
            elif self.fault == "duplicate":
                pairs.append(("content-length", str(len(raw))))
            elif self.fault == "extra":
                raw += b"x"
            elif self.fault == "short":
                raw = raw[:-1]
            elif self.fault == "late-response":
                self.clock.now = self.guard.policy.duration_ns
            elif self.fault == "late-read":
                advance = self.guard.policy.duration_ns
        body = Body(raw, self.clock, advance)
        # Keep only call metadata, not body copies; accept closes the BytesIO.
        self.bodies.append(body)
        accepted = self.guard.accept(status, pairs, body)
        self.sdk_responses.append((request.method, len(accepted)))
        return super().response(request, status, raw=accepted, headers=fields)


class GuardedSource(SdkRangeSource):
    def __init__(self, client, guard):
        super().__init__(client)
        self.guard = guard

    def head(self, name):
        result = super().head(name)
        self.guard.check_time()
        return result

    def read_at(self, name, etag, offset, length):
        result = super().read_at(name, etag, offset, length)
        self.guard.check_time()
        return result


class ActualSdkGuardTests(unittest.TestCase):
    def setUp(self):
        for target in ("socket.getaddrinfo", "socket.socket.connect", "socket.socket.connect_ex",
                       "requests.sessions.Session.send"):
            guard = patch(target, side_effect=AssertionError("real network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def create(self, size):
        b = make(size)
        clock = Clock()
        g = ResponseGuard(b, policy(size, fields=32, header_bytes=4096), clock)
        wire = GuardWire(b, g, clock)
        client = ContainerClient(f"https://{HOST}", CONTAINER, credential=None, transport=wire)
        self.addCleanup(client.close)
        return b, g, wire, clock, GuardedSource(client, g)

    def test_exact_multirange_body_passes_before_sdk_hashing(self):
        size = 2*MAX_CHUNK+13
        b, g, w, _, source = self.create(size)
        receipt = verify_package(source, b, expected_sha256=expected(size))
        self.assertEqual(receipt.bytes_verified, size)
        self.assertEqual(g.observed_body_bytes, size)
        self.assertEqual(g.response_count, 4)
        self.assertEqual(w.sdk_responses, [("HEAD", 0), ("GET", MAX_CHUNK), ("GET", MAX_CHUNK), ("GET", 13)])
        self.assertTrue(all(body.closed for body in w.bodies))

    def test_invalid_headers_never_expose_get_to_sdk(self):
        for fault in ("length", "duplicate"):
            with self.subTest(fault=fault):
                b, g, w, _, source = self.create(4)
                w.fault = fault
                with self.assertRaises(ReadBudgetExceeded):
                    verify_package(source, b, expected_sha256=expected(4))
                self.assertEqual(w.sdk_responses, [("HEAD", 0)])
                self.assertEqual(w.bodies[-1].calls, [])
                self.assertEqual(w.attempted, 2)
                self.assertEqual(g.observed_body_bytes, 0)
                self.assertTrue(w.bodies[-1].closed)

    def test_short_and_extra_entities_rejected_before_sdk(self):
        for fault, observed in (("short", 3), ("extra", 5)):
            with self.subTest(fault=fault):
                b, g, w, _, source = self.create(4)
                w.fault = fault
                with self.assertRaises(ReadBudgetExceeded):
                    verify_package(source, b, expected_sha256=expected(4))
                self.assertEqual(w.sdk_responses, [("HEAD", 0)])
                self.assertEqual(g.observed_body_bytes, observed)
                self.assertEqual(w.attempted, 2)

    def test_deadline_before_dispatch_or_during_entity_never_retries(self):
        for fault in ("before", "late-response", "late-read"):
            with self.subTest(fault=fault):
                b, g, w, c, source = self.create(4)
                w.fault = fault
                if fault == "before":
                    c.now = g.policy.duration_ns
                with self.assertRaises(ReadBudgetExceeded):
                    verify_package(source, b, expected_sha256=expected(4))
                self.assertEqual(w.attempted, 0 if fault == "before" else 2)
                self.assertNotIn(("GET", 4), w.sdk_responses)
                self.assertEqual(g.observed_body_bytes, 4 if fault == "late-read" else 0)


if __name__ == "__main__":
    unittest.main()
