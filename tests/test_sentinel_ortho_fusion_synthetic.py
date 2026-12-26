import unittest
from random import Random
from scripts.sentinel_ortho_fusion_synthetic import (
    TILE, ambiguous_pair, estimate, field, mean, observation, support, summarize, sweep
)


class FusionSyntheticTests(unittest.TestCase):
    def test_support_is_normalized_and_bounded(self):
        for size in (10,20):
            for shift in (0,1):
                for blur in (False,True):
                    self.assertAlmostEqual(sum(support(10,10,size,shift,blur).values()),1)
        with self.assertRaises(ValueError):
            support(0,0,10,blur=True)

    def test_exact_loss_area(self):
        for percent in (0,5,10,20,40):
            for pattern in ("cluster","diffuse"):
                pre,post,_=field(percent,pattern,"mixed",101)
                self.assertEqual(sum(pre[p]-post[p] for p in TILE),4*percent)
                self.assertEqual(sum(pre[p]-post[p] for p in pre),4*percent)

    def test_ideal_uniform_recovers_fraction(self):
        pre,post,s=field(20,"cluster","uniform",101)
        truth,a,b=observation(pre,post,s,10,10,20,0,False,0,Random(1),False,False)
        self.assertAlmostEqual(truth,0.2)
        self.assertAlmostEqual(a,truth)
        self.assertAlmostEqual(b,truth)

    def test_stable_misalignment_false_signal(self):
        pre,post,s=field(0,"cluster","uniform",101)
        # Shift right increases crown fraction, so negative drop is clamped.
        self.assertAlmostEqual(mean(pre,support(10,10,10,shift=1))-
                               mean(pre,support(10,10,10)),0.1)
        # Reverse edge gives a loss-like signal under identical shift.
        pre={p:1-v for p,v in pre.items()}
        truth,a,b=observation(pre,pre,s,10,10,10,1,False,0,Random(1),False,False)
        self.assertAlmostEqual(truth,0)
        self.assertAlmostEqual(a,0.1)
        self.assertAlmostEqual(b,0.1)

    def test_cloud_is_not_zero(self):
        pre,post,s=field(40,"diffuse","mixed",101)
        truth,a,b=observation(pre,post,s,10,10,20,0,False,0,Random(1),True,False)
        self.assertAlmostEqual(truth,0.4)
        self.assertIsNone(a)
        self.assertIsNone(b)
        self.assertIsNone(estimate(0.1,0))

    def test_nonidentifiability(self):
        different,pairs=ambiguous_pair()
        self.assertTrue(different)
        for a,b in pairs:
            self.assertAlmostEqual(a,b)

    def test_summary_retains_missing(self):
        rows=[(10,False,"uniform",0,False,0,False,10,.1,.1,.2),
              (10,False,"uniform",0,False,0,True,10,.1,None,None)]
        d=summarize(rows)["10m_all"]
        self.assertEqual((d["n"],d["paired"],d["abstain_a"],d["abstain_b"]),(2,1,1,1))
        self.assertEqual((d["mae_a"],d["mae_b"]),(0,.1))

    def test_sweep_reproducibility_partial(self):
        import itertools
        self.assertEqual(list(itertools.islice(sweep(),100)),
                         list(itertools.islice(sweep(),100)))


if __name__ == "__main__":
    unittest.main()
