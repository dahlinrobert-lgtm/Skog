"""Rehearse summary semantics against the unmerged, pinned batch fixture."""
from dataclasses import replace
from itertools import permutations
import unittest
from test_project_manager_ai_message_batch import make, run
from project_manager_ai_message_inbox_projection import project

class ProjectionTests(unittest.TestCase):
    def safe(self, summary):
        self.assertEqual(summary.status, "HOLD")
        self.assertIs(summary.execution_allowed, False)
    def test_complete_order_independent(self):
        a = make("a")
        b = make("b", a[0])
        summaries = [project(run(order)[0]) for order in permutations((a,b))]
        self.assertEqual(summaries[0], summaries[1])
        s = summaries[0]
        self.assertEqual((s.coverage,s.retained_evidence,s.observed_evidence,s.distinct_message_ids,s.unresolved_evidence),("complete_evidence_only",2,2,2,0))
        self.safe(s)
    def test_replay_does_not_inflate_retained(self):
        a = make("a")
        first,_ = run([a])
        r,_ = run([a,a],first.registry)
        s=project(r)
        self.assertEqual((s.retained_evidence,s.observed_evidence),(1,1))
        self.safe(s)
    def test_conflict_counts_evidence_not_messages(self):
        a = make("a")
        b = make("b",a[0])
        first,_=run([a,b])
        r,_=run([make("a",body="Changed.\n")],first.registry)
        s=project(r)
        self.assertEqual((s.retained_evidence,s.distinct_message_ids,s.unresolved_evidence),(3,2,3))
        self.safe(s)
    def test_partial_does_not_report_complete_counts(self):
        a=make("a")
        b,obj=make("b")
        r,_=run([a,(b,replace(obj,raw=b"invalid"))])
        s=project(r)
        self.assertEqual((s.coverage,s.retained_evidence,s.observed_evidence),("partial",0,1))
        self.assertIsNone(s.distinct_message_ids)
        self.assertIsNone(s.unresolved_evidence)
        self.safe(s)
    def test_stale_not_zero(self):
        a=make("a")
        first,_=run([a])
        r,_=run([a],first.registry,rev="e"*40)
        s=project(r)
        self.assertEqual(s.coverage,"stale_or_unknown")
        self.assertIsNone(s.retained_evidence)
        self.safe(s)
    def test_unknown_not_zero(self):
        s=project(None)
        self.assertEqual(s.coverage,"unavailable")
        self.assertIsNone(s.retained_evidence)
        self.safe(s)
    def test_authority_injection(self):
        r,_=run([make("a")])
        for bad in (replace(r,execution_allowed=True),replace(r,status="ACCEPT"),replace(r,complete=1)):
            self.assertEqual(project(bad).coverage,"unavailable")
            self.safe(project(bad))
    def test_fake_entry(self):
        r,_=run([make("a")])
        self.assertEqual(project(replace(r,entries=())).coverage,"unavailable")
    def test_complete_without_current_observations(self):
        r,_=run([make("a")])
        self.assertEqual(project(replace(r,observed=())).coverage,"unavailable")
    def test_missing_parent(self):
        a=make("a")
        s=project(run([make("b",a[0])])[0])
        self.assertEqual(s.unresolved_evidence,1)
        self.safe(s)

    def test_bad_entry_authority_type(self):
        r,_=run([make("a")])
        bad=replace(r,entries=(replace(r.entries[0],execution_allowed=0),))
        self.assertEqual(project(bad).coverage,"unavailable")
    def test_missing_observation_receipt(self):
        r,_=run([make("a")])
        self.assertEqual(project(replace(r,observations=())).coverage,"unavailable")
    def test_false_partial(self):
        r,_=run([make("a")])
        self.assertEqual(project(replace(r,complete=False,reason="partial_census")).coverage,"unavailable")
