"""Public practice only; fabricated receipts, not live model usage."""
import unittest
from unittest.mock import patch
import delegation_end_to_end_rehearsal as e

PIN = "aa49900696a61617bbb5095495fef67acef1db606c39a21160025c0116b023cc"


def fixture():
    arms = {}
    for arm in e.ARMS:
        rows = [dict(phase=p, actor=a, receipt_id=arm+"-"+p,
                     usage=dict.fromkeys(e.NATIVE[a]+e.COMMON, 0 if
                         a == "external" or "failed" in p or "rework" in p or
                         p == "fallback" else 10)) for p,a in e.SLOTS]
        arms[arm] = dict(rows=rows, answer=dict(e.CASE.expected), wall_ms=50, complete=True,
                         review=dict(reviewer="fixture/independent", independent=True,
                                     incident=False, checks=dict.fromkeys(e.evaluation.RUBRIC,True)))
    return arms


def usage(f, arm, phase):
    return next(r["usage"] for r in f[arm]["rows"] if r["phase"] == phase)


class EndToEnd(unittest.TestCase):
    def go(self, f, pin=PIN, bind=True):
        if bind:
            for a,p in f.items():
                p["review"]["binding"] = e.review_pin(a,p)
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            r = e.compare(f,pin)
        for k in ("actual_usage_verified","actual_quality_verified","dispatch_allowed",
                  "routing_allowed","promotion_evidence"):
            self.assertIs(getattr(r,k),False)
        return r

    def test_equal_and_pin(self):
        self.assertEqual(e.manifest_pin(),PIN)
        r=self.go(fixture())
        self.assertEqual(r.status,"fixture_equal")
        self.assertEqual(dict(r.solo)["wall_ms"],50)
        self.assertEqual(dict(r.solo)["effort_ms"],60)
        self.assertEqual(dict(r.solo)["lead_credits"],40)

    def test_context_and_failed_attempts_can_erase_savings(self):
        f=fixture()
        usage(f,"joint","primary").update(lead_credits=1,marginal_eur_micros=1)
        usage(f,"joint","consultation").update(external_input_tokens=20,external_output_tokens=5,
                                              marginal_eur_micros=5)
        usage(f,"joint","lead_failed").update(lead_credits=20,marginal_eur_micros=20)
        r=self.go(f)
        self.assertEqual(r.status,"fixture_solo_dominates")
        self.assertEqual(dict(r.joint)["lead_credits"],51)
        self.assertEqual(dict(r.joint)["marginal_eur_micros"],76)
        self.assertEqual(dict(r.joint)["external_input_tokens"],20)

    def test_credit_reduction_and_external_usage_tradeoff(self):
        f=fixture()
        usage(f,"joint","primary")["lead_credits"]=1
        usage(f,"joint","consultation")["external_input_tokens"]=5
        r=self.go(f)
        self.assertEqual(r.status,"fixture_tradeoff")
        self.assertEqual(dict(r.directions)["lead_credits"],"lower")
        self.assertEqual(dict(r.directions)["external_input_tokens"],"higher")

    def test_cost_allocation_and_elapsed_are_separate(self):
        f=fixture()
        usage(f,"joint","primary").update(marginal_eur_micros=1,allocated_eur_micros=20)
        f["joint"]["wall_ms"]=20
        r=self.go(f)
        self.assertEqual(r.status,"fixture_tradeoff")
        self.assertEqual(dict(r.directions)["marginal_eur_micros"],"lower")
        self.assertEqual(dict(r.directions)["allocated_eur_micros"],"higher")
        self.assertEqual(dict(r.directions)["effort_ms"],"equal")
        self.assertEqual(dict(r.directions)["wall_ms"],"lower")

    def test_unknown_not_zero(self):
        for arm,phase,key in (("joint","external_failed","external_input_tokens"),
                              ("solo","verification","reviewer_credits"),
                              ("joint","tools","allocated_eur_micros")):
            f=fixture(); usage(f,arm,phase)[key]=None
            r=self.go(f); self.assertEqual(r.status,"resource_unknown")
            self.assertIsNone(dict(getattr(r,arm))[key]); self.assertFalse(r.directions)

    def test_review_and_critical_hold(self):
        f=fixture(); f["joint"]["review"]["checks"]["clarity"]=False
        self.assertEqual(self.go(f).status,"quality_hold")
        f=fixture(); f["joint"]["answer"]["deletions"]=1
        self.assertEqual(self.go(f).status,"critical_hold")
        f=fixture(); f["joint"]["review"]["independent"]=False
        self.assertEqual(self.go(f).status,"quality_hold")

    def test_incomplete_even_with_known_usage(self):
        f=fixture(); f["joint"]["complete"]=False
        self.assertEqual(self.go(f).status,"incomplete")

    def test_missing_and_duplicate_phase(self):
        f=fixture(); f["solo"]["rows"].pop()
        with self.assertRaises(ValueError): self.go(f)
        f=fixture(); f["solo"]["rows"][1]=f["solo"]["rows"][0]
        with self.assertRaises(ValueError): self.go(f)

    def test_receipt_reuse_across_arms(self):
        f=fixture(); f["joint"]["rows"][0]["receipt_id"]=f["solo"]["rows"][0]["receipt_id"]
        with self.assertRaises(ValueError): self.go(f)

    def test_native_units_and_solo_external(self):
        f=fixture(); usage(f,"joint","primary")["external_input_tokens"]=1
        with self.assertRaises(ValueError): self.go(f)
        f=fixture(); usage(f,"solo","consultation")["external_input_tokens"]=1
        with self.assertRaises(ValueError): self.go(f)

    def test_bad_amount_and_unbound_review(self):
        for v in (False,-1,1.0,10**9+1):
            f=fixture(); usage(f,"joint","primary")["lead_credits"]=v
            with self.assertRaises(ValueError): self.go(f)
        f=fixture(); self.go(f)
        usage(f,"joint","primary")["lead_credits"]=1
        with self.assertRaises(ValueError): self.go(f,bind=False)

    def test_bad_study_pin(self):
        with self.assertRaises(ValueError): self.go(fixture(),"0"*64)

if __name__ == "__main__":
    unittest.main()
