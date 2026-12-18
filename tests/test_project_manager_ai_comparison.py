import hashlib
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_manager_ai_evidence as ledger
import project_manager_ai_qualification as qual
from project_manager_ai_comparison import Candidate, HeadFixture, compare
from project_manager_ai_responsibility import Grant, promotion_eligible


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def plan(n, **overrides):
    cases = tuple(qual.CaseSpec(f"case-{i}",digest(f"input-{i}"),digest("rubric"))
                  for i in range(3))
    return replace(qual.Plan(f"round-{n}",f"fixture/model-{n}","docs",0,1,"a"*40,
                             "fixture/reviewer","fixture/owner",cases,1000,1000,"SEK"),
                   **overrides)


def payload(snapshot, n, tokens=10, cost=10, elapsed=10, outcome="passed", **overrides):
    p=snapshot.plan
    m={"input_tokens":tokens,"output_tokens":tokens,"cost_micros":cost,
       "elapsed_ms":elapsed,"currency":p.currency if cost is not None else None,
       "evidence_sha256":digest(f"{p.round_id}-usage-{n}")}
    return dict({"event_id":f"review-{n}","case_id":p.cases[n].case_id,
                 "case_sha256":hashlib.sha256(snapshot.records[n]).hexdigest(),
                 "reviewer_id":p.reviewer_id,"independent":True,"outcome":outcome,
                 "output_sha256":digest(f"same-answer-{n}"),
                 "evidence_sha256":digest(f"{p.round_id}-review-{n}"),"metrics":m},**overrides)


def candidate_append(snapshot,n,**kw):
    return ledger.append(snapshot.records,snapshot.head,"review",payload(snapshot,n,**kw))


def round_fixture(p, count=3, **kw):
    fixture=HeadFixture(p,qual.plan_sha256(p))
    for n in range(count):
        s=fixture.snapshot()
        rows,head=candidate_append(s,n,**kw)
        fixture.commit(s.head,rows,head)
    return fixture.snapshot()


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.a=plan("a")
        self.b=plan("b")

    def test_equal_resources_even_if_identical_answers(self):
        r=compare(round_fixture(self.a),round_fixture(self.b))
        self.assertEqual(r.status,"equal_observed_resources")
        self.assertIsNone(r.dominates)
        self.assertFalse(r.promotion_evidence)

    def test_strict_pareto_dominance_both_orders(self):
        a,b=round_fixture(self.a,tokens=5,cost=10,elapsed=10),round_fixture(self.b)
        for x,y in ((a,b),(b,a)):
            r=compare(x,y)
            self.assertEqual(r.status,"resource_dominance")
            self.assertEqual(r.dominates,self.a.model_id)
        self.assertEqual((r.right.total_tokens,r.right.cost_micros,r.right.elapsed_ms_sum),(30,30,30))

    def test_tradeoff_no_weighted_winner(self):
        r=compare(round_fixture(self.a,tokens=5,cost=20),round_fixture(self.b))
        self.assertEqual(r.status,"resource_tradeoff")
        self.assertIsNone(r.dominates)

    def test_same_identity_round_or_different_terms(self):
        for p in (replace(self.b,model_id=self.a.model_id),replace(self.b,round_id=self.a.round_id),
                  replace(self.b,source_commit="b"*40),replace(self.b,scope="other"),
                  replace(self.b,currency="USD"),replace(self.b,reviewer_id="other-reviewer"),
                  replace(self.b,owner_id="other-owner"),replace(self.b,token_ceiling=999),
                  replace(self.b,cost_ceiling_micros=999),
                  replace(self.b,cases=self.b.cases[::-1]),
                  replace(self.b,cases=(replace(self.b.cases[0],rubric_sha256=digest("other")),*self.b.cases[1:]))):
            r=compare(round_fixture(self.a),round_fixture(p))
            self.assertEqual(r.status,"incomparable_conditions")
            self.assertIsNone(r.dominates)

    def test_incomplete_round_no_partial_resource_ranking(self):
        r=compare(round_fixture(self.a,count=2),round_fixture(self.b))
        self.assertEqual(r.status,"incomplete")
        self.assertIsNone(r.left.total_tokens)
        self.assertIsNone(r.dominates)

    def test_quality_hold_before_resource_rank(self):
        for outcome in ("failed","disputed"):
            r=compare(round_fixture(self.a,outcome=outcome,tokens=0,cost=0),round_fixture(self.b))
            self.assertEqual(r.status,"quality_hold")

    def test_critical_hold_even_with_other_scope(self):
        a=round_fixture(self.a,count=1,outcome="critical")
        b=round_fixture(replace(self.b,scope="other"))
        self.assertEqual(compare(a,b).status,"critical_hold")

    def test_unknown_usage_cost_duration(self):
        for kw in ({"metrics":None},{"tokens":None},{"cost":None},{"elapsed":None}):
            r=compare(round_fixture(self.a,**kw),round_fixture(self.b))
            self.assertEqual(r.status,"resource_unknown")
            self.assertIsNone(r.dominates)

    def test_wrong_usage_currency_and_budget(self):
        a=round_fixture(self.a)
        fixture=HeadFixture(self.b,qual.plan_sha256(self.b))
        for n in range(3):
            snapshot=fixture.snapshot()
            m=dict(payload(snapshot,n)["metrics"],currency="USD")
            rows,head=candidate_append(snapshot,n,metrics=m)
            fixture.commit(snapshot.head,rows,head)
        self.assertEqual(compare(a,fixture.snapshot()).status,"resource_unknown")
        self.assertEqual(compare(round_fixture(self.a,tokens=1000),round_fixture(self.b)).status,
                         "budget_hold")

    def test_reused_review_attestation_denied(self):
        a=round_fixture(self.a)
        b=round_fixture(self.b,evidence_sha256=digest("round-a-review-0"))
        self.assertEqual(compare(a,b).status,"evidence_reuse_hold")

    def test_reused_usage_attestation_denied(self):
        a=round_fixture(self.a)
        b=round_fixture(self.b)
        fixture=HeadFixture(self.b,qual.plan_sha256(self.b))
        for n in range(3):
            s=fixture.snapshot()
            m=payload(s,n)["metrics"]
            m["evidence_sha256"]=digest(f"round-a-usage-{n}")
            rows,head=candidate_append(s,n,metrics=m)
            fixture.commit(s.head,rows,head)
        self.assertEqual(compare(a,fixture.snapshot()).status,"evidence_reuse_hold")
        self.assertEqual(compare(a,b).status,"equal_observed_resources")

    def test_zero_is_observed_not_unknown(self):
        a=round_fixture(self.a,tokens=0,cost=0,elapsed=0)
        r=compare(a,round_fixture(self.b))
        self.assertEqual((r.left.total_tokens,r.left.cost_micros,r.left.elapsed_ms_sum),(0,0,0))
        self.assertEqual(r.dominates,self.a.model_id)

    def test_late_incident_erases_dominance_not_history(self):
        a=round_fixture(self.a,tokens=0)
        rows,head=ledger.append(a.records,a.head,"incident",{
            "event_id":"incident","case_id":a.plan.cases[0].case_id,
            "case_sha256":hashlib.sha256(a.records[0]).hexdigest(),
            "reporter_id":"fixture/owner","evidence_sha256":digest("incident")})
        r=compare(replace(a,records=rows,head=head),round_fixture(self.b))
        self.assertEqual(r.status,"critical_hold")
        self.assertEqual(r.left.passed,3)
        self.assertIsNone(r.dominates)

    def test_forged_head_and_cross_plan_ledger_rejected(self):
        a,b=round_fixture(self.a),round_fixture(self.b)
        for bad in (replace(a,head=b.head),replace(a,records=b.records,head=b.head),
                    replace(a,plan_sha256=b.plan_sha256)):
            with self.assertRaises(ledger.LedgerError):
                compare(bad,b)

    def test_result_is_not_real_qualification(self):
        r=compare(round_fixture(self.a,tokens=0),round_fixture(self.b))
        self.assertFalse(promotion_eligible(Grant(self.a.model_id,self.a.scope,0,True),1,[r]*3,
                                            owner_approved=True))


class HeadFixtureTests(unittest.TestCase):
    def setUp(self):
        p=plan("a")
        self.fixture=HeadFixture(p,qual.plan_sha256(p))
        self.start=self.fixture.snapshot()

    def test_two_competing_successors_only_one_commit(self):
        a,ha=candidate_append(self.start,0,cost=1)
        b,hb=candidate_append(self.start,0,cost=2)
        self.assertEqual(qual.extend_candidate(self.start.records,self.start.head,a,ha),ha)
        self.assertEqual(qual.extend_candidate(self.start.records,self.start.head,b,hb),hb)
        barrier=Barrier(2)
        def attempt(rows,head):
            barrier.wait(timeout=5)
            try:
                return self.fixture.commit(self.start.head,rows,head).head
            except ledger.LedgerError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1=pool.submit(attempt,a,ha)
            f2=pool.submit(attempt,b,hb)
            results=(f1.result(timeout=5),f2.result(timeout=5))
        self.assertEqual(sum(r is not None for r in results),1)
        current=self.fixture.snapshot()
        self.assertIn(current.head,results)
        self.assertIn(current.records,(a,b))
        self.assertEqual(current.records[:-1],self.start.records)

    def test_stale_retry_and_cross_round_are_denied(self):
        a,ha=candidate_append(self.start,0)
        self.fixture.commit(self.start.head,a,ha)
        with self.assertRaises(ledger.LedgerError):
            self.fixture.commit(self.start.head,a,ha)
        current=self.fixture.snapshot()
        b=round_fixture(plan("b"),count=2)
        with self.assertRaises(ledger.LedgerError):
            self.fixture.commit(current.head,b.records,b.head)
        self.assertEqual(self.fixture.snapshot(),current)

    def test_unplanned_reviewer_no_mutation(self):
        a,ha=candidate_append(self.start,0,reviewer_id="other")
        with self.assertRaises(ledger.LedgerError):
            self.fixture.commit(self.start.head,a,ha)
        self.assertEqual(self.fixture.snapshot(),self.start)


if __name__ == "__main__":
    unittest.main()
