"""Linux spawned complete-byte active read/resource rehearsal."""
import multiprocessing as mp
import sys
import unittest
from unittest.mock import patch

from scripts.lantmateriet_full_byte_cohort_resource import (
    SIZE, MAX_RSS, rehearse_full_byte_cohort, _fixture, _Transport,
)
from scripts.lantmateriet_pinned_cohort_resource import _expected
from scripts.private_property_synchronized_resource_sampler import IncompleteSampling


@unittest.skipUnless(sys.platform == "linux", "Linux procfs only")
class FullByteCohortTests(unittest.TestCase):
    def trial(self, n, **kwargs):
        before = {p.pid for p in mp.active_children()}
        result = rehearse_full_byte_cohort(n, **kwargs)
        self.assertEqual({p.pid for p in mp.active_children()}, before)
        return result

    def test_one_two_four_full_byte_cohorts(self):
        for n in (1,2,4):
            with self.subTest(n=n):
                r = self.trial(n)
                self.assertEqual(r.status,"OBSERVED")
                self.assertEqual(r.outcomes, ("VERIFIED",)*n)
                self.assertEqual(r.exit_codes, (0,)*n)
                self.assertEqual(r.receipts, tuple(_expected(i) for i in range(n)))
                self.assertTrue(all(v >= SIZE for v in r.measurements.observed_worker_rss_bytes))
                self.assertLessEqual(r.measurements.observed_combined_rss_bytes, MAX_RSS)
                print(f"full-byte n={n}: {r.measurements}")

    def test_blocked_exact_package_worker_is_reaped_healthy_peer_verified(self):
        r = self.trial(2,blocked=True,deadline_ms=4000)
        self.assertEqual(r.status,"OBSERVED")
        self.assertEqual(r.outcomes,("DEADLINE","VERIFIED"))
        self.assertEqual(r.receipts,(None,_expected(1)))
        self.assertIn(r.exit_codes[0],(-15,-9))
        self.assertEqual(r.exit_codes[1],0)
        print(f"full-byte blocked: {r.measurements} exit={r.exit_codes}")

    def test_rss_budget_rejects_all_receipts_and_reaps(self):
        r = self.trial(2,rss_limit=1)
        self.assertEqual(r.status,"REJECTED")
        self.assertIsNone(r.measurements)
        self.assertEqual(r.receipts,(None,None))
        self.assertTrue(all(c is not None for c in r.exit_codes))

    def test_tight_sampled_cap_rejects_full_capture(self):
        r = self.trial(1,rss_limit=100*1024*1024)
        self.assertEqual(r.status,"REJECTED")
        self.assertIsNone(r.measurements)
        self.assertEqual(r.receipts,(None,))
        self.assertIsNotNone(r.exit_codes[0])

    def test_incomplete_measurement_fails_closed(self):
        with patch("scripts.lantmateriet_pinned_cohort_resource.sample_cohort",
                   side_effect=IncompleteSampling("missing")):
            r = self.trial(2)
        self.assertEqual(r.status,"REJECTED")
        self.assertEqual(r.receipts,(None,None))

    def test_invalid_cohorts_and_limits(self):
        for n, kwargs in ((3,{}),(True,{}),(1,{"blocked":True}),
                          (2,{"rss_limit":True}),(2,{"rss_limit":MAX_RSS+1}),
                          (2,{"deadline_ms":1})):
            with self.subTest(n=n,kwargs=kwargs), self.assertRaises(ValueError):
                rehearse_full_byte_cohort(n,**kwargs)

    def test_exact_fixture_pins_distinct_and_no_byte_buffer_in_parent(self):
        p0, ptr0, m0 = _fixture(0,_expected(0))
        p1, ptr1, m1 = _fixture(1,_expected(1))
        self.assertNotEqual(p0.approval.package,p1.approval.package)
        self.assertNotEqual(ptr0,ptr1)
        self.assertNotEqual(m0,m1)
        self.assertLess(len(m0),16*1024)
        t = _Transport(0,_expected(0),False,None)
        p = t.pin.approval.package
        with self.assertRaises(ValueError):
            t.read_version(p.scope,p.name,"latest",p.size)


if __name__ == "__main__":
    unittest.main()
