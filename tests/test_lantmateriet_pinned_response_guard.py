"""Deterministic stdlib tests; no real HTTP, sockets, delays or data."""
import io
import unittest

from scripts.lantmateriet_pinned_read_budget import ReadBudgetExceeded
from scripts.lantmateriet_pinned_response_guard import EnvelopePolicy, READ_STEP, ResponseGuard
from tests.test_lantmateriet_pinned_read_budget import ETAG, NAME, make


class Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


class Body(io.BytesIO):
    def __init__(self, raw, clock=None, advance=0):
        super().__init__(raw)
        self.calls = []
        self.clock, self.advance = clock, advance

    def read(self, n):
        self.calls.append(n)
        if self.clock:
            self.clock.now += self.advance
        return super().read(n)


def policy(size, *, duration=100, fields=20, header_bytes=1024, body_bytes=None):
    return EnvelopePolicy(duration, fields, header_bytes, size if body_bytes is None else body_bytes)


def headers(size=4, *, offset=0, total=4):
    return [("ETag", ETAG), ("Content-Length", str(size)),
            ("Content-Range", f"bytes {offset}-{offset+size-1}/{total}")]


class GuardTests(unittest.TestCase):
    def create(self, size=4, **options):
        b = make(size)
        clock = Clock()
        g = ResponseGuard(b, policy(size, **options), clock)
        return b, clock, g

    def test_exact_head_and_range_and_eof(self):
        b, _, g = self.create(size=2*READ_STEP+1)
        g.before_dispatch("HEAD")
        body = Body(b"")
        self.assertEqual(g.accept(200, [("ETag", ETAG), ("Content-Length", str(b.expected_bytes))], body), b"")
        self.assertTrue(body.closed)
        g.before_dispatch("GET", offset=0, length=b.expected_bytes)
        body = Body(b"x"*b.expected_bytes)
        self.assertEqual(len(g.accept(206, headers(b.expected_bytes, total=b.expected_bytes), body)), b.expected_bytes)
        self.assertEqual(body.calls, [READ_STEP, READ_STEP, 1, 1])
        self.assertEqual(g.observed_body_bytes, b.expected_bytes)
        self.assertEqual(g.probe_bytes, 0)
        self.assertTrue(body.closed)

    def test_bad_envelopes_do_not_read_body(self):
        cases = [
            (200, headers()), (206, headers(5, total=4)),
            (206, headers(offset=1, total=5)), (206, headers(total=5)),
            (206, headers()+[("Content-Length", "4")]),
            (206, headers()+[("content-encoding", "gzip")]),
            (206, headers()+[("Transfer-Encoding", "chunked")]),
            (206, [("ETag", '"other"')]+headers()[1:]),
            (206, [("ETag", ETAG), ("Content-Length", "04"), headers()[2]]),
            (206, headers()+[("X", "x\r\ny")]),
        ]
        for status, h in cases:
            with self.subTest(status=status, headers=h):
                b, _, g = self.create()
                g.before_dispatch("GET", offset=0, length=4)
                raw = Body(b"xxxx")
                with self.assertRaises(ReadBudgetExceeded):
                    g.accept(status, h, raw)
                self.assertEqual(raw.calls, [])
                self.assertTrue(raw.closed)
                with self.assertRaises(ReadBudgetExceeded):
                    b.start()

    def test_header_count_and_total_bytes_bounded(self):
        for options, h in (({"fields": 3}, headers()+[("X", "y")]),
                           ({"header_bytes": 100}, headers()+[("X", "z"*90)])):
            with self.subTest(options=options):
                _, _, g = self.create(**options)
                g.before_dispatch("GET", offset=0, length=4)
                raw = Body(b"xxxx")
                with self.assertRaises(ReadBudgetExceeded):
                    g.accept(206, h, raw)
                self.assertEqual(raw.calls, [])

    def test_short_and_extra_body_rejected_even_with_correct_header(self):
        for data, observed in ((b"abc", 3), (b"abcde", 5)):
            with self.subTest(data=data):
                _, _, g = self.create()
                g.before_dispatch("GET", offset=0, length=4)
                raw = Body(data)
                with self.assertRaises(ReadBudgetExceeded):
                    g.accept(206, headers(), raw)
                self.assertEqual(g.observed_body_bytes, observed)
                self.assertTrue(raw.closed)
                self.assertLessEqual(max(raw.calls), 4)

    def test_head_extra_byte_rejected(self):
        _, _, g = self.create()
        g.before_dispatch("HEAD")
        raw = Body(b"x")
        with self.assertRaises(ReadBudgetExceeded):
            g.accept(200, [("ETag", ETAG), ("Content-Length", "4")], raw)
        self.assertEqual(g.probe_bytes, 1)
        self.assertEqual(g.observed_body_bytes, 1)

    def test_deadline_before_dispatch_and_clock_regression(self):
        for now in (100, -1):
            with self.subTest(now=now):
                _, c, g = self.create()
                c.now = now
                with self.assertRaises(ReadBudgetExceeded):
                    g.before_dispatch("HEAD")

    def test_deadline_after_dispatch_before_body(self):
        _, c, g = self.create()
        g.before_dispatch("GET", offset=0, length=4)
        c.now = 100
        raw = Body(b"abcd")
        with self.assertRaises(ReadBudgetExceeded):
            g.accept(206, headers(), raw)
        self.assertEqual(raw.calls, [])
        self.assertTrue(raw.closed)

    def test_deadline_during_read_no_returned_payload(self):
        _, c, g = self.create()
        g.before_dispatch("GET", offset=0, length=4)
        raw = Body(b"abcd", c, 100)
        with self.assertRaises(ReadBudgetExceeded):
            g.accept(206, headers(), raw)
        self.assertEqual(raw.calls, [4])
        self.assertEqual(g.observed_body_bytes, 4)
        self.assertTrue(raw.closed)

    def test_noncooperative_reader_reports_overrun(self):
        _, _, g = self.create()
        g.before_dispatch("GET", offset=0, length=4)
        class Overrun(Body):
            def read(self, n):
                return b"x"*(n+1)
        raw = Overrun(b"")
        with self.assertRaises(ReadBudgetExceeded):
            g.accept(206, headers(), raw)
        self.assertEqual(g.observed_body_bytes, 5)
        self.assertTrue(raw.closed)

    def test_budget_charged_for_all_entity_reads(self):
        # Even two syntactically valid ranges cannot exceed the session total.
        _, _, g = self.create()
        g.before_dispatch("GET", offset=0, length=4)
        self.assertEqual(g.accept(206, headers(), Body(b"abcd")), b"abcd")
        g.before_dispatch("GET", offset=0, length=4)
        raw = Body(b"abcd")
        with self.assertRaises(ReadBudgetExceeded):
            g.accept(206, headers(), raw)
        self.assertEqual(raw.calls, [])
        self.assertEqual(g.observed_body_bytes, 4)


if __name__ == "__main__":
    unittest.main()
