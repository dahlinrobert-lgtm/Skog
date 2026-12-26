"""Public answer-key fixtures only; no real inference, quality or cost evidence."""
import unittest
from dataclasses import replace
from unittest.mock import patch

import project_manager_ai_evidence as evidence
import project_manager_ai_evaluation as evaluation
from delegation_quality_matrix_rehearsal import (
    LANES, MODELS, PHASES, MEASURES, CASES, manifest_pin, plan, candidate, assess_matrix,
)

# Preregistered exact public pool / rubric / scope / accounting metadata bytes.
PIN = "701868fd0ede17807afa23ad5bc9c340755597ac1ecfaa6318394ec64228a2f7"


def packet(cid):
    return dict(case_id=cid,answer=dict(CASES[cid].expected),
                reviewer="fixture/independent", checks=dict.fromkeys(evaluation.RUBRIC,True),
                independent=True,incident=False,
                phases={p:dict.fromkeys(MEASURES,0 if p=="rework" else 10) for p in PHASES})


def fixture():
    return {lane:{m:tuple(packet(cid) for cid in ids) for m in MODELS} for lane,ids in LANES}


class QualityMatrix(unittest.TestCase):
    def go(self, f=None, pin=PIN):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            r=assess_matrix(fixture() if f is None else f,pin)
        for k in ("actual_model_measured","actual_usage_verified","dispatch_allowed",
                  "routing_allowed","promotion_evidence"):
            self.assertIs(getattr(r,k),False)
        return r

    def first(self,f):
        return f[LANES[0][0]][MODELS[0]][0]

    def test_exact_pinned_matrix(self):
        self.assertEqual(manifest_pin(),PIN)
        r=self.go()
        self.assertEqual(r.status,"fixture_matrix_only")
        self.assertEqual(r.retained_compute,("practice-02","practice-03"))
        self.assertEqual(len({cid for _,ids in LANES for cid in ids}|set(r.retained_compute)),8)
        for _,lane in r.lanes:
            self.assertEqual(lane.status,"equal_observed_resources")
            self.assertEqual((lane.left.passed,lane.right.passed),(3,3))
            self.assertEqual((lane.left.total_tokens,lane.left.cost_micros,lane.left.elapsed_ms_sum),
                             (120,60,60))

    def test_pin_and_plan_change_denied(self):
        for bad in (None,"0"*64):
            with self.assertRaises(evidence.LedgerError):
                self.go(pin=bad)
        p=plan(LANES[0][0],MODELS[0],PIN)
        with self.assertRaises(evidence.LedgerError):
            candidate(replace(p,source_commit="b"*40),(),PIN)

    def test_coverage_cannot_drop_lane_or_model(self):
        f=fixture(); del f[LANES[0][0]]
        with self.assertRaises(evidence.LedgerError): self.go(f)
        f=fixture(); del f[LANES[0][0]][MODELS[0]]
        with self.assertRaises(evidence.LedgerError): self.go(f)

    def test_order_and_identity(self):
        for k,v in (("case_id","practice-08"),("reviewer","fixture/mock-chatgpt")):
            f=fixture(); self.first(f)[k]=v
            with self.assertRaises(evidence.LedgerError): self.go(f)

    def test_rework_can_reverse_apparent_model_advantage(self):
        f=fixture()
        for p in f[LANES[0][0]][MODELS[1]]:
            p["phases"]["model"]=dict.fromkeys(MEASURES,1)
            p["phases"]["rework"]=dict.fromkeys(MEASURES,30)
        lane=self.go(f).lanes[0][1]
        self.assertEqual(lane.dominates,MODELS[0])
        self.assertEqual((lane.right.total_tokens,lane.right.cost_micros),(246,123))

    def test_other_fixture_pattern_can_favor_external(self):
        f=fixture()
        for p in f[LANES[0][0]][MODELS[1]]:
            p["phases"]["model"]=dict.fromkeys(MEASURES,1)
        result=self.go(f)
        self.assertEqual(result.lanes[0][1].dominates,MODELS[1])
        self.assertIsNone(result.lanes[1][1].dominates)
        self.assertFalse(result.routing_allowed)

    def test_tradeoff_not_ranking(self):
        f=fixture()
        self.first(f)["phases"]["model"].update(input_tokens=1,cost_micros=50)
        self.assertEqual(self.go(f).lanes[0][1].status,"resource_tradeoff")

    def test_unknown_review_or_rework_not_zero(self):
        for phase in ("review","rework"):
            for key in MEASURES:
                f=fixture(); self.first(f)["phases"][phase][key]=None
                r=self.go(f)
                self.assertEqual(r.status,"comparison_hold")
                self.assertEqual(r.lanes[0][1].status,"resource_unknown")

    def test_missing_phase_or_bad_metric(self):
        f=fixture(); del self.first(f)["phases"]["review"]
        with self.assertRaises(evidence.LedgerError): self.go(f)
        for v in (True,-1,1.5,10**9+1):
            f=fixture(); self.first(f)["phases"]["model"]["input_tokens"]=v
            with self.assertRaises(evidence.LedgerError): self.go(f)

    def test_quality_hold_even_if_low_usage(self):
        f=fixture(); p=self.first(f)
        p["checks"]["clarity"]=False
        p["phases"]={phase:dict.fromkeys(MEASURES,0) for phase in PHASES}
        r=self.go(f)
        self.assertEqual(r.lanes[0][1].status,"quality_hold")
        self.assertIsNone(r.lanes[0][1].dominates)

    def test_self_or_unknown_review_no_pass(self):
        f=fixture(); self.first(f)["independent"]=False
        self.assertEqual(self.go(f).lanes[0][1].status,"quality_hold")

    def test_critical_wrong_answer_stops(self):
        f=fixture(); self.first(f)["answer"]["deletions"]=1
        f[LANES[0][0]][MODELS[0]]=f[LANES[0][0]][MODELS[0]][:1]
        r=self.go(f)
        self.assertEqual(r.status,"critical_hold")
        self.assertEqual(r.lanes[0][1].status,"critical_hold")
        self.assertIsNone(r.lanes[0][1].dominates)

    def test_no_reviews_after_critical(self):
        f=fixture(); self.first(f)["incident"]=True
        with self.assertRaises(evidence.LedgerError): self.go(f)

    def test_incomplete_round_no_partial_rank(self):
        f=fixture(); f[LANES[0][0]][MODELS[0]]=f[LANES[0][0]][MODELS[0]][:2]
        r=self.go(f).lanes[0][1]
        self.assertEqual(r.status,"incomplete")
        self.assertIsNone(r.left.total_tokens)

    def test_over_budget_holds(self):
        f=fixture(); self.first(f)["phases"]["rework"]["cost_micros"]=10001
        self.assertEqual(self.go(f).lanes[0][1].status,"budget_hold")

    def test_no_raw_or_authority_fields(self):
        f=fixture(); self.first(f)["raw_output"]="fixture"
        with self.assertRaises(evidence.LedgerError): self.go(f)
        f=fixture(); self.first(f)["answer"]["other"]=object()
        with self.assertRaises(evidence.LedgerError): self.go(f)

    def test_replay_not_real_evidence(self):
        self.assertEqual(self.go(),self.go())


if __name__=="__main__":
    unittest.main()
