"""Stdlib-only synthetic lazy range source and budget tests."""
import hashlib
import tracemalloc
import unittest

from scripts.lantmateriet_pinned_read_budget import (
    Chunk, Head, MAX_CHUNK, Policy, ReadBudget, ReadBudgetExceeded, verify_package,
)
from scripts.lantmateriet_pinned_activation import MAX_PACKAGE

NAME = "deliveries/synthetic-v1/packages/9768.zip"
ETAG = '"revision-fixture"'


def payload(offset, count):
    # Synthetic deterministic data, different across fixed 1 MiB boundaries.
    return bytes([(offset // MAX_CHUNK) % 251]) * count


def expected(size):
    h = hashlib.sha256()
    for offset in range(0, size, MAX_CHUNK):
        h.update(payload(offset, min(MAX_CHUNK, size-offset)))
    return h.hexdigest()


class Source:
    def __init__(self, budget):
        self.b = budget
        self.forwarded = []
        self.repeat = 0
        self.wrong = None

    def head(self, name):
        self.b.reserve("HEAD", name)
        self.forwarded.append("HEAD")
        return Head(self.b.expected_bytes, ETAG if self.wrong != "head" else '"other"')

    def read_at(self, name, etag, offset, length):
        for _ in range(self.repeat+1):
            self.b.reserve("GET", name, etag=etag, offset=offset, length=length)
            self.forwarded.append("GET")
        raw = payload(offset, length)
        if self.wrong == "short":
            raw = raw[:-1]
        elif self.wrong == "digest":
            raw = b"x" * length
        return Chunk(raw, etag if self.wrong != "etag" else '"other"')


def make(size, requests=100, reserve=None, attempts=3):
    return ReadBudget(name=NAME, expected_bytes=size, expected_etag=ETAG,
                      policy=Policy(requests, size if reserve is None else reserve,
                                    MAX_CHUNK, attempts))


class BudgetTests(unittest.TestCase):
    def test_large_lazy_package_memory_and_exact_tail(self):
        size = 74_293_248  # historic pilot byte scale; entirely synthetic bytes
        b = make(size)
        source = Source(b)
        sha = expected(size)
        tracemalloc.start()
        try:
            result = verify_package(source, b, expected_sha256=sha)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(result.bytes_verified, size)
        self.assertEqual(result.reserved_range_bytes, size)
        self.assertEqual(result.forwarded_requests, 1 + (size + MAX_CHUNK - 1)//MAX_CHUNK)
        self.assertEqual(result.largest_chunk_bytes, MAX_CHUNK)
        self.assertLess(peak, 4*MAX_CHUNK)
        self.assertFalse(result.live_readiness_verified)
        print(f"stdlib synthetic read: bytes={size} requests={result.forwarded_requests} python_peak={peak}")

    def test_retries_charge_full_range_even_if_no_data(self):
        size = MAX_CHUNK
        b = make(size, requests=4, reserve=3*size)
        source = Source(b)
        source.repeat = 2
        result = verify_package(source, b, expected_sha256=expected(size))
        self.assertEqual(result.reserved_range_bytes, 3*size)
        self.assertEqual(result.forwarded_requests, 4)

    def test_no_retry_headroom_blocks_before_second_dispatch(self):
        size = MAX_CHUNK
        b = make(size)
        source = Source(b)
        source.repeat = 1
        with self.assertRaises(ReadBudgetExceeded):
            verify_package(source, b, expected_sha256=expected(size))
        self.assertEqual(source.forwarded, ["HEAD", "GET"])
        self.assertEqual(b.reserved_range_bytes, size)
        self.assertEqual(b.blocked_requests, 1)

    def test_global_request_budget_and_per_range_attempt_budget(self):
        for requests, attempts in ((2, 3), (10, 1)):
            with self.subTest(requests=requests, attempts=attempts):
                size = MAX_CHUNK
                b = make(size, requests=requests, reserve=3*size, attempts=attempts)
                source = Source(b)
                source.repeat = 2
                with self.assertRaises(ReadBudgetExceeded):
                    verify_package(source, b, expected_sha256=expected(size))
                self.assertEqual(source.forwarded, ["HEAD", "GET"])

    def test_revision_short_and_hash_mismatch(self):
        for wrong in ("head", "short", "digest", "etag"):
            with self.subTest(wrong=wrong):
                b = make(MAX_CHUNK)
                s = Source(b)
                s.wrong = wrong
                with self.assertRaises(ReadBudgetExceeded):
                    verify_package(s, b, expected_sha256=expected(MAX_CHUNK))
                self.assertEqual(b.forwarded_requests, 1 if wrong == "head" else 2)

    def test_no_dispatch_unmetered_source_cannot_produce_receipt(self):
        b = make(1)
        class Unmetered:
            def head(self, name):
                return Head(1, ETAG)
        with self.assertRaises(ReadBudgetExceeded):
            verify_package(Unmetered(), b, expected_sha256=expected(1))

    def test_unexpected_scope_method_or_revision_latches_closed(self):
        for method, name, etag in (("PUT", NAME, ETAG), ("GET", NAME+"x", ETAG),
                                    ("GET", NAME, '"other"')):
            with self.subTest(method=method, name=name):
                b = make(10)
                b.start()
                b.reserve("HEAD", NAME)
                b.finish_phase()
                b.expect_range(0, 10)
                with self.assertRaises(ReadBudgetExceeded):
                    b.reserve(method, name, etag=etag, offset=0, length=10)
                with self.assertRaises(ReadBudgetExceeded):
                    b.reserve("GET", NAME, etag=ETAG, offset=0, length=10)
                self.assertEqual(b.forwarded_requests, 1)

    def test_successful_session_cannot_be_replayed(self):
        b = make(1)
        s = Source(b)
        verify_package(s, b, expected_sha256=expected(1))
        with self.assertRaises(ReadBudgetExceeded):
            verify_package(s, b, expected_sha256=expected(1))

    def test_invalid_budget_bool_or_package_over_cap(self):
        for size in (True, 0, MAX_PACKAGE+1):
            with self.subTest(size=size), self.assertRaises(ReadBudgetExceeded):
                make(size)
        with self.assertRaises(ReadBudgetExceeded):
            make(10, requests=True)


if __name__ == "__main__":
    unittest.main()
