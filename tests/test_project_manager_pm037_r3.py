"""Owner-approved synthetic PM-037 R3 and independent regression checks.

Pin exact received bytes. Forecast helpers explicitly bind original evidence.
No production, authentication or cost-approval claims.
"""
import hashlib
import json
from pathlib import Path
import runpy
import unittest
from decimal import Decimal, localcontext

FIXTURE = Path(__file__).parent / "fixtures" / "project_manager_pm037_r3_prototype.py"
PIN = "3e91ad21fc6987e1f0e0fffefbc3e362bef570f76ab94412144588f65b492e68"
if hashlib.sha256(FIXTURE.read_bytes()).hexdigest() != PIN:
    raise RuntimeError("PM-037-R3 fixture differs from reviewed bytes")
ns = runpy.run_path(str(FIXTURE))
# Export the exact candidate's test classes and names needed by the independent suite.
for name in (
    "ResourceCompilerTests", "CostEvaluationTests", "R2RegressionTests",
    "R3RegressionTests", "GuardrailTests", "ResourceCompiler", "S", "O",
    "Metric", "Basis", "Phase", "Pricing", "OwnerApproval", "CostCap",
    "CostForecast", "evaluate_cost_caps", "spec", "leaf", "project_leaf",
    "total", "MIXED_UNITS", "ID_CONFLICT", "recommend_ai_model",
    "approve_cost", "activate_development_task", "UnsupportedOperationError",
):
    globals()[name] = ns[name]


class IndependentReviewerTests(unittest.TestCase):
    def setUp(self):
        self.c = ResourceCompiler()
        self.s = S(Metric.COST, phase=Phase.UNALLOCATED)
        self.ap = OwnerApproval("independent", "owner", 1, True)

    def caps(self, t="A", i="cap", amount=10, unit="SEK"):
        return CostCap(i, t, unit, Pricing.USAGE_API, amount, self.ap, 1, 1)

    def fc(self, r, t="A", i="forecast", amount=0, v=1, w=1, unit="SEK"):
        a = next((x for x in r.derived_totals if x.scope == "task" and x.scope_id == t
                  and x.metric == Metric.COST and x.basis == Basis.ACTUAL
                  and x.unit == unit and x.pricing == Pricing.USAGE_API), None)
        return CostForecast(i, t, unit, Pricing.USAGE_API, amount, self.ap, 1, 1,
                            based_on_observed_at=v, based_on_recorded_at=w,
                            based_on_evidence_fingerprint=a.evidence_fingerprint if a else None)

    def ev(self, r, c=None, f=None):
        return evaluate_cost_caps(r, [self.caps()] if c is None else c,
                                  [self.fc(r)] if f is None else f)

    def test_01_exact_cap_equality(self):
        r=self.c.compile([spec("A",self.s)],[O("o","A",self.s,10)])
        e=self.ev(r)
        self.assertEqual(e.evaluations[0].projected_cost,Decimal(10))
        self.assertTrue(e.all_within_cap)

    def test_02_unknown_latest_must_hold(self):
        r=self.c.compile([spec("A",self.s)],[O("o","A",self.s,1),O("n","A",self.s,None,observed_at=2)])
        self.assertIsNone(self.ev(r).all_within_cap)

    def test_03_no_caps_is_unknown(self):
        r=self.c.compile([spec("A",self.s)],[O("o","A",self.s,5)])
        self.assertIsNone(self.ev(r,[],[]).all_within_cap)

    def test_04_caps_and_forecasts_permutations(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,2),O("b","B",self.s,3)])
        caps=[self.caps(),self.caps("B","bc")]
        fc=[self.fc(r),self.fc(r,"B","bf")]
        self.assertEqual(self.ev(r,caps,fc),self.ev(r,caps[::-1],fc[::-1]))

    def test_05_ID_conflict_cannot_hide_newer_cost(self):
        r=self.c.compile([spec("A",self.s)],[O("old","A",self.s,1),O("dup","A",self.s,99,observed_at=2),O("dup","A",self.s,100,observed_at=2)])
        self.assertIsNot(self.ev(r).all_within_cap,True)

    def test_06_uncapped_task_prevents_global_all_within(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,2),O("b","B",self.s,100)])
        self.assertIsNot(self.ev(r).all_within_cap,True)

    def test_07_mixed_units_across_phases_flagged(self):
        h=S(phase=Phase.DEVELOPMENT,unit="hour")
        minute=S(phase=Phase.REVIEW,unit="minute")
        r=self.c.compile([spec("A",h,minute)],[O("h","A",h,1),O("m","A",minute,30)])
        self.assertIn(MIXED_UNITS,r.flags)

    def test_08_cross_scope_cap_id_reuse_flagged(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,2),O("b","B",self.s,3)])
        e=self.ev(r,[self.caps("A","shared"),self.caps("B","shared")],[self.fc(r),self.fc(r,"B","bf")])
        self.assertIn(ID_CONFLICT,e.flags)

    def test_09_empty_scope_not_complete(self):
        self.assertFalse(self.c.compile([],[]).complete)

    def test_10_decimal_context_not_change_result(self):
        inputs=[spec("A",self.s),spec("B",self.s)]
        obs=[O("a","A",self.s,"1.2345"),O("b","B",self.s,"2.3456")]
        with localcontext() as ctx:
            ctx.prec=3
            low=project_leaf(self.c.compile(inputs,obs),self.s).value
        with localcontext() as ctx:
            ctx.prec=28
            high=project_leaf(self.c.compile(inputs,obs),self.s).value
        self.assertEqual(low,high)

    def test_11_forecast_older_than_actual_not_green(self):
        r=self.c.compile([spec("A",self.s)],[O("o","A",self.s,3,observed_at=5)])
        self.assertIsNot(self.ev(r).all_within_cap,True)

    def test_12_noninteger_tokens_rejected(self):
        s=S(Metric.TOKENS,phase=Phase.UNALLOCATED)
        with self.assertRaises(ValueError):
            O("x","A",s,"0.5")

    def test_13_forecast_vector_changes_without_max_change(self):
        d=S(Metric.COST,phase=Phase.DEVELOPMENT)
        v=S(Metric.COST,phase=Phase.REVIEW)
        specs=[spec("A",d,v)]
        old=[O("d","A",d,1,observed_at=5),O("r","A",v,1,observed_at=1)]
        r=self.c.compile(specs,old)
        f=[self.fc(r,v=5)]
        a=self.ev(r,f=f)
        b=self.ev(self.c.compile(specs,old+[O("r2","A",v,2,observed_at=2)]),f=f)
        self.assertTrue(a.all_within_cap)
        self.assertIsNot(b.all_within_cap,True)

    def test_14_equal_revision_verification_conflict_no_green(self):
        r=self.c.compile([spec("A",self.s)],[O("z","A",self.s,2,True),O("a","A",self.s,2,False)])
        self.assertIsNot(self.ev(r).all_within_cap,True)

    def test_15_id_conflict_leaf_never_current(self):
        r=self.c.compile([spec("A",self.s)],[O("old","A",self.s,1),O("dup","A",self.s,99,observed_at=2),O("dup","A",self.s,100,observed_at=2)])
        self.assertFalse(leaf(r,"A",self.s).complete)

    def test_16_id_conflict_total_never_current(self):
        r=self.c.compile([spec("A",self.s)],[O("old","A",self.s,1),O("dup","A",self.s,99,observed_at=2),O("dup","A",self.s,100,observed_at=2)])
        t=total(r,"task","A",Metric.COST,Basis.ACTUAL,"SEK",Pricing.USAGE_API)
        self.assertFalse(t.complete)

    def test_17_forecast_replacement_same_version_changed_id(self):
        r1=self.c.compile([spec("A",self.s)],[O("a1","A",self.s,1)])
        r2=self.c.compile([spec("A",self.s)],[O("a2","A",self.s,2)])
        f=[self.fc(r1)]
        self.assertTrue(self.ev(r1,f=f).all_within_cap)
        self.assertIsNot(self.ev(r2,f=f).all_within_cap,True)

    def test_18_same_forecast_id_across_tasks(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,2),O("b","B",self.s,3)])
        e=self.ev(r,[self.caps(),self.caps("B","bc")],[self.fc(r,"A","same"),self.fc(r,"B","same")])
        self.assertIn(ID_CONFLICT,e.flags)
        self.assertIsNone(e.all_within_cap)

    def test_19_forecast_future_base_hold(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,2)])
        self.assertIsNone(self.ev(r,f=[self.fc(r,v=2)]).all_within_cap)

    def test_20_exact_over_cap_low_precision(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,"9.9999")])
        with localcontext() as ctx:
            ctx.prec=2
            e=self.ev(r,f=[self.fc(r,amount="0.0002")])
            self.assertEqual(e.evaluations[0].projected_cost,Decimal("10.0001"))
            self.assertFalse(e.all_within_cap)

    def test_21_scope_label_and_missing_cap(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,2),O("b","B",self.s,3)])
        e=evaluate_cost_caps(r,[self.caps()],[self.fc(r)],task_ids=["A"])
        self.assertTrue(e.all_within_cap)
        self.assertFalse(e.global_scope)
        self.assertEqual(e.scope_task_ids,("A",))

    def test_22_synthetic_undecided_guardrails(self):
        for op in (recommend_ai_model,approve_cost,activate_development_task):
            with self.assertRaises(UnsupportedOperationError):
                op()

    def test_23_independent_canonical_hash(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,"12.30",source="audit")])
        t=total(r,"task","A",Metric.COST,Basis.ACTUAL,"SEK",Pricing.USAGE_API)
        ser={"metric":"cost","basis":"actual","phase":"unallocated","unit":"SEK","pricing":"usage_api"}
        payload={"algorithm":"sha256-canonical-json-v1","scope":"task","scope_id":"A","series":dict(ser,phase=None),"observations":[{"scope":"task","scope_id":"A","observation_id":"a","task_id":"A","source":"audit","series":ser,"value":"123e-1","verified":True,"observed_at":1,"recorded_at":1}]}
        self.assertEqual(t.evidence_fingerprint,hashlib.sha256(json.dumps(payload,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()).hexdigest())

    def test_24_source_mutation_changes_fingerprint(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,2,source="one")])
        r2=self.c.compile([spec("A",self.s)],[O("a","A",self.s,2,source="two")])
        self.assertIsNone(self.ev(r2,f=[self.fc(r)]).all_within_cap)

    def test_25_canonical_equivalent_and_exact_duplicates(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,"2.0")])
        r2=self.c.compile([spec("A",self.s)],[O("a","A",self.s,"2.000"),O("a","A",self.s,"2.000")])
        self.assertTrue(self.ev(r2,f=[self.fc(r)]).all_within_cap)

    def test_26_cross_task_fingerprint_replay(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,2),O("b","B",self.s,2)])
        f=self.fc(r)
        bad=CostForecast("bf","B","SEK",Pricing.USAGE_API,0,self.ap,1,1,1,1,f.based_on_evidence_fingerprint)
        e=evaluate_cost_caps(r,[self.caps("B","bc")],[bad],task_ids=["B"])
        self.assertIsNone(e.all_within_cap)

    def test_27_reallocation_equal_sum_requires_review(self):
        d=S(Metric.COST,phase=Phase.DEVELOPMENT)
        v=S(Metric.COST,phase=Phase.REVIEW)
        sp=[spec("A",d,v)]
        r=self.c.compile(sp,[O("d","A",d,2),O("v","A",v,3)])
        r2=self.c.compile(sp,[O("d2","A",d,3),O("v2","A",v,2)])
        self.assertIsNone(self.ev(r2,f=[self.fc(r)]).all_within_cap)

    def test_28_historical_verification_conflict_blocks_budget(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,2,True),O("b","A",self.s,2,False),O("c","A",self.s,2,True,2)])
        self.assertIsNone(self.ev(r,f=[self.fc(r,v=2)]).all_within_cap)

    def test_29_cross_scope_id_invalidates_both(self):
        r=self.c.compile([spec("A",self.s),spec("B",self.s)],[O("a","A",self.s,1),O("b","B",self.s,1),O("shared","A",self.s,2,observed_at=2),O("shared","B",self.s,2,observed_at=2)])
        self.assertFalse(leaf(r,"A",self.s).complete)
        self.assertFalse(leaf(r,"B",self.s).complete)
        self.assertFalse(project_leaf(r,self.s).complete)

    def test_30_unbound_no_implicit_fingerprint(self):
        r=self.c.compile([spec("A",self.s)],[O("a","A",self.s,1)])
        f=CostForecast("f","A","SEK",Pricing.USAGE_API,0,self.ap,1,1,1,1)
        self.assertIsNone(self.ev(r,f=[f]).all_within_cap)
