import unittest
from dataclasses import replace
from scripts.sentinel_ortho_fusion_reference_quality import (
    Input, Case, DEV_SEEDS, EVAL_SEEDS, allocate, calibrate, discrepancy,
    estimate, mse, predict, summarize, synthetic_case
)


class ReferenceQualityTests(unittest.TestCase):
    def example(self,seed=701,**overrides):
        args=dict(side=10,shape="edge",loss=20,pattern="cluster",age=0,
                  contrast=.1,noise=0.,bias=0.,masked=False,seed=seed)
        args.update(overrides)
        return synthetic_case(**args)

    def test_exact_area_and_corruption(self):
        for size in (10,20):
            for shape in ("edge","diagonal","islands","dense"):
                fresh=self.example(side=size,shape=shape)
                for age in (0,1,3):
                    old=self.example(side=size,shape=shape,age=age)
                    self.assertEqual(sum(old.truth),size*size//5)
                    self.assertEqual(old.truth,fresh.truth)
                    self.assertEqual(sum(a!=b for a,b in zip(old.features.prior,
                        fresh.features.prior)),size*size*age//10)

    def test_allocation_conserves_area_and_is_bounded(self):
        for prior in ((0,)*100,(1,)*100,(1,)*20+(0,)*80):
            for f in (0.,.05,.2,.4,1.):
                out=allocate(f,prior)
                self.assertAlmostEqual(sum(out),f*len(prior))
                self.assertTrue(all(0<=v<=1 for v in out))

    def test_clean_signal_fresh_reference(self):
        c=self.example()
        self.assertAlmostEqual(estimate(c.features),.2)
        self.assertAlmostEqual(discrepancy(c.features),0)
        u,g,p,r=predict(c.features,(0,.05))
        self.assertEqual(r,"prior_used")
        self.assertEqual(p,g)
        self.assertLess(mse(g,c.truth),mse(u,c.truth))

    def test_reject_stale_prior(self):
        c=self.example(age=3)
        u,g,p,r=predict(c.features,(0,.05))
        self.assertEqual((p,r),(u,"prior_rejected"))

    def test_discrepancy_rejects_even_fresh_age(self):
        inp=Input(10,0,(1,)*100,.35,.30,.2)
        self.assertAlmostEqual(discrepancy(inp),.5)
        u,g,p,r=predict(inp,(1,.15))
        self.assertEqual((p,r),(u,"prior_rejected"))

    def test_reference_does_not_change_total_estimated_area(self):
        c=self.example(age=3)
        u,g,p,r=predict(c.features,(3,.3))
        self.assertAlmostEqual(sum(u),sum(g))
        self.assertAlmostEqual(sum(u),sum(p))

    def test_mask_is_not_zero_and_weak_is_no_detail(self):
        self.assertEqual(predict(self.example(masked=True).features,(3,.3)),
                         (None,None,None,"masked"))
        u,g,p,r=predict(self.example(loss=0).features,(3,.3))
        self.assertEqual((p,r),(u,"weak_signal"))

    def test_ambiguity_even_with_same_exact_prior(self):
        inp=Input(10,0,(1,)*100,.45,.43,.20)
        a=(1,)*10+(0,)*90
        b=(0,)*90+(1,)*10
        self.assertNotEqual(a,b)
        u,g,p,r=predict(inp,(0,.05))
        self.assertEqual(u,g)
        self.assertAlmostEqual(mse(p,a),mse(p,b))
        self.assertEqual(len(set(p)),1) # no fabricated unique location

    def test_coarse_agreement_does_not_prove_reference_geometry(self):
        prior=(1,)*50+(0,)*50
        opposite=(0,)*50+(1,)*50
        f=Input(10,0,prior,.35,.33,.2)
        self.assertAlmostEqual(discrepancy(f),discrepancy(replace(f,prior=opposite)))
        _,g,_,_=predict(f,(0,.05))
        truth=(0,)*90+(1,)*10
        u,_,_,_=predict(f,(0,.05))
        self.assertGreater(mse(g,truth),mse(u,truth))

    def test_seed_split_and_no_gain_fallback(self):
        self.assertFalse(set(DEV_SEEDS)&set(EVAL_SEEDS))
        with self.assertRaises(ValueError):
            calibrate([self.example(seed=901)])
        with self.assertRaises(ValueError):
            summarize([self.example()],None)
        self.assertIsNone(calibrate([self.example(shape="dense")])[0])

    def test_eval_counts_and_common_area(self):
        cases=[self.example(seed=901),self.example(seed=902,masked=True),
               self.example(seed=902,age=3)]
        d=summarize(cases,(0,.05))["all"]
        self.assertEqual((d["n"],d["valid"],d["masked"],d["prior_used"],
                          d["prior_rejected"]),(3,2,1,1,1))
        self.assertAlmostEqual(d["area_error"],0)
        self.assertEqual(d["n"],sum(d[k] for k in
            ("masked","weak_signal","prior_rejected","prior_used")))


if __name__=="__main__":
    unittest.main()
