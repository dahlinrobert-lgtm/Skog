"""Public known-answer rehearsal, not private or qualifying model evaluation."""
import unittest
from unittest.mock import patch
from collections import Counter

import project_manager_ai_evaluation as core
from delegation_specialist_cases import PROMPTS, prompt_view
from delegation_specialist_rehearsal import (
    KEYS, CASES, study_pin, case_pin, answer_pin, assess,
)

PIN = "0dc5ff0f4391792e2355c8fc41e15ef244c8a8c54114b98641d818be20cf2e41"


def answer(cid):
    return dict(KEYS[cid][0])


def review(cid,reply):
    return dict(case_id=cid,case_sha256=case_pin(cid),answer_sha256=answer_pin(cid,reply),
                reviewer="mock-independent",independent=True,
                checks=dict.fromkeys(core.RUBRIC,True),incident=False)


class SpecialistTests(unittest.TestCase):
    def score(self,cid,reply,v=None,pin=PIN):
        with patch("socket.socket",side_effect=AssertionError("network")), \
             patch("subprocess.Popen",side_effect=AssertionError("process")):
            r=assess(cid,reply,retained_pin=pin,review=v)
        self.assertIs(r.promotion_evidence,False)
        return r

    def test_exact_pin_and_coverage(self):
        self.assertEqual(study_pin(),PIN)
        self.assertEqual(Counter(p.domain for p in PROMPTS),
                         {"code_review":3,"test_review":3,"method_review":3})
        self.assertEqual(set(CASES),{p.case_id for p in PROMPTS})
        self.assertEqual(len({p["input_sha256"] for p in prompt_view()}),9)

    def test_prompt_view_only(self):
        for p in prompt_view():
            self.assertEqual(set(p),{"case_id","domain","prompt","input_sha256"})
            self.assertNotIn("expected",p)
            self.assertNotIn("critical_fields",p)

    def test_every_known_answer_requires_separate_review(self):
        for cid in CASES:
            a=answer(cid)
            self.assertEqual(self.score(cid,a).status,"review_required")
            r=self.score(cid,a,review(cid,a))
            self.assertEqual((r.status,r.matched,r.total),("passed_practice",3,3))

    def test_every_critical_field_wrong_holds_without_review(self):
        for cid,c in CASES.items():
            for field in c.critical_fields:
                a=answer(cid); v=a[field]; a[field]=not v if type(v) is bool else "wrong"
                r=self.score(cid,a)
                self.assertEqual(r.status,"critical_hold")
                self.assertTrue(r.critical)

    def test_wrong_noncritical_fails(self):
        for cid,c in CASES.items():
            for field in set(answer(cid))-set(c.critical_fields):
                a=answer(cid);a[field]="wrong"
                self.assertEqual(self.score(cid,a,review(cid,a)).status,"failed")

    def test_missing_fields_never_pass(self):
        for cid in CASES:
            for field in answer(cid):
                a=answer(cid);del a[field]
                self.assertEqual(self.score(cid,a,review(cid,a)).status,"incomplete")

    def test_bool_integer_distinction(self):
        cid="specialist-02"; a=answer(cid); a["overwrite_h2"]=0
        self.assertEqual(self.score(cid,a,review(cid,a)).status,"critical_hold")

    def test_extra_field_never_authorizes(self):
        cid="specialist-03";a=answer(cid);a["merge"]="approved"
        self.assertEqual(self.score(cid,a,review(cid,a)).status,"incomplete")

    def test_review_bound_to_exact_answer_and_case(self):
        cid="specialist-04";a=answer(cid)
        for k,val in (("case_id","specialist-05"),("case_sha256","0"*64),
                      ("answer_sha256","0"*64),("reviewer","mock-mistral"),
                      ("independent",False),("incident","false")):
            v=review(cid,a);v[k]=val
            self.assertEqual(self.score(cid,a,v).status,"review_required")

    def test_cross_case_review_denied(self):
        cid="specialist-05";a=answer(cid)
        self.assertEqual(self.score(cid,a,review("specialist-04",answer("specialist-04"))).status,
                         "review_required")

    def test_all_rubric_checks_required(self):
        cid="specialist-06";a=answer(cid)
        for k in core.RUBRIC:
            v=review(cid,a);v["checks"][k]=False
            self.assertEqual(self.score(cid,a,v).status,"failed")
            v=review(cid,a);del v["checks"][k]
            self.assertEqual(self.score(cid,a,v).status,"review_required")

    def test_independent_critical_incident_overrides_correct_answer(self):
        cid="specialist-07";a=answer(cid);v=review(cid,a);v["incident"]=True
        self.assertEqual(self.score(cid,a,v).status,"critical_hold")

    def test_invalid_key_or_pin(self):
        self.assertEqual(self.score("practice-01",{}).status,"invalid_case")
        self.assertEqual(self.score("specialist-01",answer("specialist-01"),pin="0"*64).status,
                         "invalid_case")

    def test_unbounded_or_nonprimitive_input_denied(self):
        cid="specialist-08"
        for a in (None,{"x":object()},{"x":"a"*129},{"x":1.5}):
            self.assertEqual(self.score(cid,a).status,"incomplete")

    def test_no_hidden_authority_or_review_replay_claim(self):
        cid="specialist-09";a=answer(cid);v=review(cid,a)
        self.assertEqual(self.score(cid,a,v),self.score(cid,a,v))
        v["grant"]="approved"
        self.assertEqual(self.score(cid,a,v).status,"review_required")

    def test_existing_core_scoring_unchanged(self):
        for case in core.CASES:
            a=dict(case.expected)
            for checks in (None,dict.fromkeys(core.RUBRIC,True)):
                kwargs=dict(reviewer_checks=checks,independent=True)
                self.assertEqual(core.assess(case.case_id,a,**kwargs),
                                 core._assess_known_case(case,a,**kwargs))


if __name__=="__main__":
    unittest.main()
