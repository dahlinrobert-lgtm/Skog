import unittest
from scripts.sentinel_ortho_laser_forced_photometry import (
    CELLS,PIXELS,DEV,EVAL,make_case,templates,bounded_fit,baseline,candidate,
    choose,errors,calibrate,summarize
)


class ForcedPhotometryTests(unittest.TestCase):
    def example(self,seed=1301,**kw):
        args=dict(shape="split",event=(.4,0),oe=0,le=0,bias=0,
                  noise=0,masked=0,seed=seed)
        args.update(kw)
        return make_case(**args)

    def test_exact_two_source_deblend(self):
        fit,rank,res=bounded_fit(((.7,.3),(.2,.8),(.5,.5)),(.02,.01,.016))
        self.assertAlmostEqual(fit[0],.026)
        self.assertAlmostEqual(fit[1],.006)
        self.assertAlmostEqual(res,0)
        self.assertGreater(rank,.02)

    def test_degenerate_columns_rejected(self):
        self.assertIsNone(bounded_fit(((.4,.4),(.4,.4),(.4,.4)),(.1,.2,.3))[0])
        self.assertIsNone(bounded_fit(((0,.4),(.0,.4)),(.1,.2))[0])

    def test_bounded_boundary_solution(self):
        fit,_,_=bounded_fit(((1,0),(0,1)),(2,-1))
        self.assertEqual(fit,(1,0))

    def test_clean_split_template_recovers_object_rate(self):
        c=self.example()
        pred,reason,stats=candidate(c.inp,"ortho")
        self.assertEqual(reason,"candidate")
        self.assertLess(errors(pred,c.truth)[0],errors(baseline(c.inp),c.truth)[0])
        self.assertAlmostEqual(errors(pred,c.truth)[1],0)

    def test_mixed_clean_is_degenerate(self):
        c=self.example(shape="mixed")
        self.assertEqual(candidate(c.inp,"ortho")[1],"rank")

    def test_masks_retained_and_insufficient_abstains(self):
        c=self.example(masked=2)
        u=baseline(c.inp)
        self.assertEqual(sum(v is None for v in u),200)
        for mode in ("ortho","laser","fusion"):
            self.assertEqual(choose(u,candidate(c.inp,mode),(.02,.25,.5),mode),
                             (u,"insufficient"))

    def test_change_absent_stays_weak(self):
        c=self.example(event=(0,0))
        self.assertEqual(candidate(c.inp,"fusion")[1],"weak")

    def test_fusion_template_bounded_and_no_after_truth(self):
        c=self.example(oe=20,le=20,bias=6)
        t=templates(c.inp,"fusion")
        self.assertEqual(len(t),400)
        self.assertTrue(all(0<=a<=1 and 0<=b<=1 and a+b<=1 for a,b in t))

    def test_conflict_gate(self):
        u=(0.,)*400
        fake=((.1,)*400,"candidate",(.5,.01,.8,.01))
        self.assertEqual(choose(u,fake,(.02,.25,.5),"fusion"),(u,"conflict"))
        self.assertEqual(choose(u,fake,(.02,.25,.5),"ortho")[1],"used")

    def test_seed_split(self):
        self.assertFalse(set(DEV)&set(EVAL))
        with self.assertRaises(ValueError): calibrate([self.example()])
        with self.assertRaises(ValueError): summarize([self.example(seed=1101)],dict.fromkeys(("ortho","laser","fusion")))

    def test_counts_common_support(self):
        c=self.example(masked=1)
        d=summarize([c],dict.fromkeys(("ortho","laser","fusion"),(.02,.25,.5)))["all"]
        self.assertEqual(d["valid_cells"],300)
        for m in d["modes"].values():
            self.assertEqual(sum(m["disposition"].values()),1)


if __name__=="__main__":
    unittest.main()
