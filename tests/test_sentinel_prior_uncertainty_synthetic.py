import unittest
from scripts.sentinel_prior_uncertainty_synthetic import (
    Case, MAPS, SUPPORTS, MODELS, area, dot, rotate, posterior, infer,
    make_case, metrics, likelihood, describe
)


def case(truth, *, values=None, ortho=None, laser=None, stable=True, temporal=True):
    p=tuple(.9 if b else .1 for b in truth)
    return Case(tuple(dot(a,truth) for a in SUPPORTS) if values is None else values,
                p if ortho is None else ortho,p if laser is None else laser,
                stable,temporal)


class PriorUncertaintyTests(unittest.TestCase):
    def test_exact_posterior_normalizes(self):
        for m in MODELS:
            p=posterior(case((1,0,1,0)),m)
            self.assertEqual(len(p),16)
            self.assertAlmostEqual(sum(p),1)
            self.assertTrue(all(0<=v<=1 for v in p))

    def test_uniform_anchor_does_not_localize(self):
        c=case((1,0,0,1),values=(.5,None,None,None))
        p=posterior(c,"uniform")
        self.assertAlmostEqual(p[MAPS.index((1,0,0,1))],p[MAPS.index((0,1,1,0))])
        r=infer(c)
        self.assertEqual(r["plausible_count"],6)
        self.assertEqual(r["decision"],"likelihood_ambiguous")
        self.assertIsNone(r["detail"])

    def test_shared_wrong_priors_can_create_false_certainty(self):
        c=case((1,0,0,1),values=(.5,None,None,None),
               ortho=(.1,.9,.9,.1),laser=(.1,.9,.9,.1))
        r=infer(c)
        self.assertEqual(r["models"]["naive"]["map"],(0,1,1,0))
        self.assertGreater(r["models"]["naive"]["confidence"],.8)
        self.assertIsNone(r["detail"])
        self.assertEqual(r["models"]["naive"]["interval"],(.5,.5))

    def test_clean_full_support(self):
        truth=(1,0,1,0)
        r=infer(case(truth))
        self.assertEqual(r["detail"],truth)
        self.assertIsNone(r["orientation_detail"])
        self.assertEqual(r["anchor"],.5)

    def test_orientation_likelihood_ambiguity(self):
        x=(1,0,0,0)
        rx=rotate(x)
        vals=tuple(dot(a,x) for a in SUPPORTS)
        self.assertNotEqual(x,rx)
        self.assertEqual(area(x),area(rx))
        # Permuting BOTH map and support preserves all observations.
        for a,v in zip(SUPPORTS,vals):
            self.assertAlmostEqual(dot(rotate(a),rx),v)
        r=infer(case(x))
        self.assertEqual(r["detail"],x)
        self.assertIsNone(r["orientation_detail"])

    def test_uniform_positive_map_invariant(self):
        r=infer(case((1,1,1,1)))
        self.assertEqual(r["orientation_detail"],(1,1,1,1))

    def test_no_positive_map_not_event(self):
        r=infer(case((0,0,0,0)))
        self.assertEqual(r["decision"],"no_positive_map")
        self.assertIsNone(r["detail"])

    def test_missing_anchor_not_zero(self):
        r=infer(case((1,1,0,0),values=(None,.5,.5,.5)))
        self.assertEqual(r,{"decision":"missing_anchor","anchor":None})

    def test_declared_temporal_flags_abstain(self):
        for kwargs,reason in (({"stable":False},"unstable"),({"temporal":False},"weak_temporal")):
            r=infer(case((1,0,0,1),**kwargs))
            self.assertEqual(r["decision"],reason)
            self.assertIsNone(r["detail"])

    def test_inconsistent_observation_residual_gate(self):
        r=infer(case((1,0,0,0),values=(.25,.5,.5,1.3)))
        self.assertIsNone(r["detail"])
        self.assertEqual(r["decision"],"residual")

    def test_interval_envelope_contains_each_model_interval(self):
        r=infer(make_case(1901,"shared_wrong",(0,1,0,1),3))
        lo,hi=r["area_envelope"]
        for v in r["models"].values():
            self.assertLessEqual(lo,v["interval"][0])
            self.assertGreaterEqual(hi,v["interval"][1])

    def test_invalid_prior_and_observation(self):
        for c in (case((0,0,0,0),ortho=(0.,.1,.1,.1)),
                  case((0,0,0,0),values=(float("nan"),None,None,None))):
            with self.assertRaises(ValueError):
                infer(c)

    def test_accounting_includes_abstention(self):
        rows=[("clean",x,infer(make_case(1901,"clean",x,0))) for x in MAPS]
        rows.append(("missing_anchor",MAPS[0],infer(make_case(1901,"missing_anchor",MAPS[0],0))))
        m=metrics(rows)
        self.assertEqual(sum(m["decisions"].values()),m["n"])
        self.assertEqual(m["observed"],16)
        self.assertEqual(m["n"],17)
        self.assertLessEqual(m["orientation_accepted"],m["accepted"])


if __name__=="__main__":
    unittest.main()
