"""Finite shared-reader progress smoke on a tiny synthetic fixture only.

Each reader receives the same finite mixed workload, with independent custody.
Report per-reader completion and latency, not a production fairness bound.
"""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter

from scripts.private_property_ed25519_pin import issue
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_streaming_probe import search
from tests.test_private_property_reference_catalog import query
from tests import test_private_property_digest_revoke_ordering as base


class FiniteSharedReaderBatchTests(unittest.TestCase):
    def setUp(self):
        fixture = base.DigestRevokeOrderingTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        old, self.expected = fixture.make_reader()
        self.fixture = fixture
        self.store = old.reader._store
        self.pin = old.pin
        self.envelope = issue(self.pin, 2, private_key=fixture.old)
        self.cases = [query(tract=tract, code=code)
                      for code in ("2580", "2582") for tract in ("test", "other")]
        self.expected_results = [search(self.store, case, pin=self.pin, authorized=True)
                                 for case in self.cases]
        self.assertEqual([result["status"] for result in self.expected_results],
                         ["ambiguous", "no_match_in_synthetic_scope"] * 2)

    def new_reader(self):
        reader = SharedLedgerReader(self.fixture.path, self.store, self.envelope,
                                    trusted_key=self.fixture.issuer_public,
                                    expected_generation=2)
        self.addCleanup(reader.close)
        return reader

    def test_equal_finite_workload_for_independent_shared_readers(self):
        prior = self.fixture.state()
        for count in (1, 2, 4, 8):
            with self.subTest(readers=count):
                readers = [self.new_reader() for _ in range(count)]
                # Serial setup; timed work measures only already admitted readers.
                for reader in readers:
                    self.assertEqual(reader.search(self.cases[0], authorized=False), blocked())
                    self.assertEqual(reader.search(self.cases[0], authorized=True),
                                     self.expected_results[0])

                ready = Barrier(count, timeout=10)
                def run(index):
                    reader = readers[index]
                    durations = []
                    ready.wait()
                    start = perf_counter()
                    # No round barriers: each reader can finish at its own pace.
                    for step in range(16):
                        i = (step + index) % len(self.cases)
                        t = perf_counter()
                        result = reader.search(self.cases[i], authorized=True)
                        durations.append((perf_counter() - t) * 1000)
                        self.assertEqual(result, self.expected_results[i],
                                         f"reader {index}, case {i}, step {step}")
                    return {"reader": index, "completed": len(durations),
                            "elapsed_ms": round((perf_counter() - start) * 1000, 3),
                            "max_lookup_ms": round(max(durations), 3)}

                try:
                    with ThreadPoolExecutor(max_workers=count) as pool:
                        futures = [pool.submit(run, i) for i in range(count)]
                        metrics = [future.result(timeout=30) for future in futures]
                    self.assertEqual([row["completed"] for row in metrics], [16] * count)
                    self.assertEqual(self.fixture.state(), prior)
                    for reader in readers:
                        self.assertEqual(reader.search(self.cases[0], authorized=False), blocked())
                    print("SHARED_FINITE_BATCH " + json.dumps(
                        {"readers": count, "scheduled_each": 16,
                         "completed": sum(m["completed"] for m in metrics),
                         "per_reader": metrics, "scope": "tiny_synthetic_fixture_only"},
                        sort_keys=True), flush=True)
                finally:
                    for reader in readers:
                        reader.close()


if __name__ == "__main__":
    unittest.main()
