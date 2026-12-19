"""Real Linux /proc observations of fixed synthetic spawned cohorts."""
import multiprocessing as mp
import sys
import unittest

from scripts.lantmateriet_pinned_cohort_resource import (
    SIZE, RANGES, Sample, rehearse_cohort, sample_cohort, summarize,
)
from scripts.private_property_synchronized_resource_sampler import (
    IncompleteSampling, MAX_PAIR_SPAN_NS, MAX_SAMPLE_GAP_NS,
)

IDS = ((101, 1), (102, 2), (103, 3))


class CohortSamplingTests(unittest.TestCase):
    def test_peak_at_same_observation_not_sum_of_separate_maxima(self):
        points = [Sample(IDS, 1, 2, (10, 90, 10), True),
                  Sample(IDS, 3, 4, (10, 10, 90), True),
                  Sample(IDS, 5, 6, (20, 20, 20), False)]
        result = summarize(points, IDS)
        self.assertEqual(result.observed_combined_rss_bytes, 110)
        self.assertEqual(result.observed_worker_rss_bytes, (90, 90))
        self.assertEqual(result.observed_parent_rss_bytes, 20)

    def test_missing_duplicate_reused_or_invalid_pid_rejected(self):
        for ids in (IDS[:1], (IDS[0], IDS[0]), (IDS[0], (101, 999))):
            with self.subTest(ids=ids), self.assertRaises(IncompleteSampling):
                sample_cohort(ids, active=True)
        with self.assertRaises(IncompleteSampling):
            sample_cohort(IDS, active=True, identity_reader=lambda pid:(pid, 999))

    def test_identity_change_mid_observation_rejected(self):
        calls = {}
        def reader(pid):
            calls[pid] = calls.get(pid, 0) + 1
            return pid, dict(IDS)[pid] if calls[pid] == 1 else 999
        with self.assertRaises(IncompleteSampling):
            sample_cohort(IDS, active=True, identity_reader=reader, rss_reader=lambda _:10)

    def test_long_span_or_invalid_rss_rejected(self):
        for end, rss in ((MAX_PAIR_SPAN_NS+1, 10), (1, 0), (1, True)):
            times=iter((0,end))
            with self.subTest(end=end,rss=rss), self.assertRaises(IncompleteSampling):
                sample_cohort(IDS, active=True, clock=lambda:next(times),
                              identity_reader=lambda p:(p,dict(IDS)[p]), rss_reader=lambda _:rss)

    def test_sample_gaps_missing_activity_and_partial_rows_rejected(self):
        first = Sample(IDS, 1, 2, (10,20,30), False)
        middle = Sample(IDS, 3, 4, (10,20,30), False)
        for last in (Sample(IDS,5,6,(10,20,30),False),
                     Sample(IDS,5,6,(10,20),True),
                     Sample(IDS,MAX_SAMPLE_GAP_NS+4,MAX_SAMPLE_GAP_NS+5,(10,20,30),True),
                     Sample(IDS,2,6,(10,20,30),True)):
            with self.subTest(last=last), self.assertRaises(IncompleteSampling):
                summarize([first,middle,last],IDS)

    def test_invalid_cohort_parameters(self):
        for n,b in ((3,False),(True,False),(1,True),(2,1)):
            with self.subTest(n=n,b=b), self.assertRaises(ValueError):
                rehearse_cohort(n,blocked=b)


@unittest.skipUnless(sys.platform == "linux", "Linux procfs only")
class ActualCohortTests(unittest.TestCase):
    def run_trial(self, n, blocked=False):
        before = {p.pid for p in mp.active_children()}
        result = rehearse_cohort(n, blocked=blocked, deadline_ms=4000 if blocked else 8000)
        self.assertEqual({p.pid for p in mp.active_children()}, before)
        self.assertEqual(result.status, "OBSERVED")
        self.assertEqual(result.measurements.workers,n)
        self.assertGreaterEqual(result.measurements.samples,3)
        self.assertGreater(result.measurements.observed_combined_rss_bytes,0)
        self.assertTrue(all(c is not None for c in result.exit_codes))
        good = result.receipts[1:] if blocked else result.receipts
        self.assertEqual(len({r.sha256 for r in good}),len(good))
        for receipt in good:
            self.assertEqual(receipt.bytes_verified,SIZE)
            self.assertEqual(receipt.forwarded_requests,RANGES+1)
            self.assertFalse(receipt.live_readiness_verified)
        print(f"cohort n={n} blocked={blocked} samples={result.measurements.samples} "
              f"combined_rss={result.measurements.observed_combined_rss_bytes} "
              f"parent_rss={result.measurements.observed_parent_rss_bytes} "
              f"worker_peaks={result.measurements.observed_worker_rss_bytes} "
              f"span_ns={result.measurements.max_span_ns} gap_ns={result.measurements.max_gap_ns} "
              f"outcomes={result.outcomes} exit={result.exit_codes}")
        return result

    def test_one_two_four_distinct_package_cohorts(self):
        for n in (1,2,4):
            with self.subTest(n=n):
                result = self.run_trial(n)
                self.assertEqual(result.outcomes, ("VERIFIED",)*n)

    def test_one_blocked_worker_does_not_invalidate_healthy_peer(self):
        result = self.run_trial(2,blocked=True)
        self.assertEqual(result.outcomes,("DEADLINE","VERIFIED"))
        self.assertIsNone(result.receipts[0])
        self.assertNotEqual(result.exit_codes[0],0)
        self.assertEqual(result.exit_codes[1],0)

    def test_invalid_observation_aborts_actual_cohort(self):
        from unittest.mock import patch
        before = {p.pid for p in mp.active_children()}
        with patch("scripts.lantmateriet_pinned_cohort_resource.sample_cohort",
                   side_effect=IncompleteSampling("synthetic missing sample")):
            result = rehearse_cohort(2)
        self.assertEqual(result.status,"REJECTED")
        self.assertIsNone(result.measurements)
        self.assertEqual(result.receipts,(None,None))
        self.assertTrue(all(code is not None for code in result.exit_codes))
        self.assertEqual({p.pid for p in mp.active_children()},before)


if __name__ == "__main__":
    unittest.main()
