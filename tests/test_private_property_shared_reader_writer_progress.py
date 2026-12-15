"""Ordinary signed administrative progress with a finite synthetic read workload.

No forced process interruption, no altered locking or timing policies. A
common start barrier schedules normal work concurrently; exact lock ordering
or sustained writer fairness is not inferred from that scheduling.
"""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from time import perf_counter

from scripts.private_property_reusable_snapshot_probe import blocked
from tests.test_private_property_reference_catalog import query
from tests import test_private_property_shared_ledger_rotation_transaction as rotation


class SharedReaderWriterProgressTests(unittest.TestCase):
    def test_normal_signed_rotation_with_finite_shared_workload(self):
        for count in (1, 2, 4, 8):
            with self.subTest(readers=count):
                self.run_batch(count)

    def run_batch(self, count):
        fixture = rotation.RotationTransactionTests()
        fixture.setUp()
        try:
            readers = [fixture.old_reader() for _ in range(count)]
            for reader in readers:
                self.assertEqual(reader.search(query(), authorized=True), fixture.expected)
            ready = Barrier(count, timeout=10)
            start = Barrier(count+1, timeout=10)
            committed = Event()

            def read(index):
                reader = readers[index]
                matched = denied = before_return = after_return = 0
                intervals = []
                ready.wait()
                for _ in range(4):
                    self.assertEqual(reader.search(query(), authorized=True), fixture.expected)
                start.wait()
                for _ in range(8):
                    # Only a request begun after observed successful return
                    # can be classified from this external observation.
                    after = committed.is_set()
                    if after:
                        after_return += 1
                    else:
                        before_return += 1
                    begin = perf_counter()
                    result = reader.search(query(), authorized=True)
                    intervals.append((begin, perf_counter()))
                    if after:
                        self.assertEqual(result, blocked(),
                                         "old generation after observed rotation")
                    if result == fixture.expected:
                        matched += 1
                    elif result == blocked():
                        denied += 1
                        break
                    else:
                        self.fail("unexpected synthetic lookup result")
                return dict(reader=index, matched=matched, denied=denied,
                            unattempted=8-matched-denied,
                            started_before_observed_return=before_return,
                            started_after_observed_return=after_return,
                            intervals=intervals, pre_wave_matched=4)

            def write():
                start.wait()
                t = perf_counter()
                self.assertEqual(fixture.rotate(), 1)
                end = perf_counter()
                committed.set()
                return t, end

            with ThreadPoolExecutor(max_workers=count+1) as pool:
                work = [pool.submit(read, i) for i in range(count)]
                writing = pool.submit(write)
                write_start, write_end = writing.result(timeout=15)
                writer_ms = (write_end-write_start)*1000
                results = [job.result(timeout=15) for job in work]
            self.assertTrue(committed.is_set())
            self.assertEqual([r["reader"] for r in results], list(range(count)))
            for record in results:
                intervals = record.pop("intervals")
                # External call windows only; this does not assert lock ownership.
                record["call_windows_overlap_writer"] = sum(
                    begin < write_end and end > write_start for begin, end in intervals)
                self.assertEqual(record["pre_wave_matched"], 4)
                self.assertEqual(record["matched"]+record["denied"]+record["unattempted"], 8)
                self.assertEqual(record["started_before_observed_return"]+
                                 record["started_after_observed_return"],
                                 record["matched"]+record["denied"])
                self.assertIn(record["denied"], (0, 1))
            for reader in readers:
                self.assertEqual(reader.search(query(), authorized=True), blocked())
            # Reuse the existing ordinary full ledger and next-generation
            # assertions: committed state, old denial, new admitted lookup.
            fixture.assert_committed()
            print("SHARED_WRITER_PROGRESS " + json.dumps(dict(
                readers=count, scheduled=count*8, pre_wave_matched=count*4,
                writer_return_ms=round(writer_ms, 3),
                call_windows_overlap_writer=sum(r["call_windows_overlap_writer"] for r in results),
                matched=sum(r["matched"] for r in results),
                denied=sum(r["denied"] for r in results),
                unattempted=sum(r["unattempted"] for r in results),
                post_commit_old_denied=count, next_generation_matched=True,
                per_reader=results, scope="tiny_synthetic_fixture_only"
            ), sort_keys=True), flush=True)
        finally:
            fixture.doCleanups()


if __name__ == "__main__":
    unittest.main()
