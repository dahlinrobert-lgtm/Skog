"""Offline fixture tests against exact pinned workflow text and synthetic events."""
import copy
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from pm033_activation_fixture import (
    MAIN, SOURCES, GATES, current_route, candidate_gate, initialize_reservations, reserve,
)

ROOT=Path(__file__).resolve().parents[3]
PATHS={"fixture-planned":".github/workflows/national-monitor.yml",
       "fixture-samrad":".github/workflows/collect-samrad.yml"}


class ActivationTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket","socket.getaddrinfo","socket.create_connection"):
            p=patch(name,side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.context=dict(source="fixture-planned",scope="fixture-national-planned",
                          event="workflow_dispatch",ref=MAIN,commit="a"*40,
                          candidate_sha256="b"*64,run_id="FXRUN0001",run_attempt=1,
                          now="2026-01-03T12:00:00Z",ordinary_checks=True,safety_stop=False)
        self.approval={k:self.context[k] for k in (
            "source","scope","event","ref","commit","candidate_sha256","run_id","run_attempt")}
        self.approval.update(approval_id="FXAPP0001",purpose="fixture-collection",
                             not_before="2026-01-03T11:59:30Z",expires_at="2026-01-03T12:02:00Z",
                             gates={g:True for g in GATES},
                             budget=dict(requests=4,bytes=1000,seconds=60))

    def current(self,source,event,paths=None,**kw):
        args=dict(source=source,workflow_bytes=(ROOT/PATHS[source]).read_bytes(),
                  event=event,ref=MAIN,changed_paths=paths or [],tests_pass=True)
        args.update(kw)
        return current_route(**args)

    def evaluate(self, context=None, approval="default"):
        ctx=self.context if context is None else context
        app=self.approval if approval=="default" else approval
        before=copy.deepcopy((ctx,app))
        result=candidate_gate(ctx,app)
        self.assertEqual((ctx,app),before)
        self.assert_safe(result)
        return result

    def assert_safe(self,r):
        self.assertEqual(r["actual_source_requests"],0)
        for k in ("dispatch_allowed","production_authority","archive_changed",
                  "customer_publication_allowed","alerts_allowed"):
            self.assertIs(r[k],False)

    def test_pinned_current_push_paths_both_producers(self):
        for src,(_,_,paths) in SOURCES.items():
            for path in paths:
                with self.subTest(src=src,path=path):
                    self.assertEqual(self.current(src,"push",[path]),"source_steps_possible")
                    self.assertEqual(self.current(src,"pull_request",[path]),"test_only")

    def test_current_doc_and_standalone_paths_not_triggered(self):
        for src in SOURCES:
            self.assertEqual(self.current(src,"push",[
                "docs/SKOGSSTYRELSEN_APPROVED_ACQUISITION_OPTIONS_20261226.md",
                ".github/ci/daily-delta/pm033_activation_fixture.py"]),"not_triggered")

    def test_current_nonmain_push_not_triggered(self):
        self.assertEqual(self.current("fixture-planned","push",["scripts/monitor_national.py"],
                                      ref="refs/heads/feature"),"not_triggered")

    def test_current_manual_and_schedule_can_collect_independently(self):
        for src in SOURCES:
            self.assertEqual(self.current(src,"workflow_dispatch"),"source_steps_possible")
            self.assertEqual(self.current(src,"schedule"),"source_steps_possible")
            self.assertEqual(self.current(src,"schedule",tests_pass=False),"tests_failed")

    def test_changed_workflow_not_assumed_safe(self):
        self.assertEqual(self.current("fixture-planned","push",["scripts/monitor_national.py"],
                                      workflow_bytes=b"changed"),"unknown_changed_workflow")

    def test_unreviewed_workflow_and_event_not_inferred(self):
        self.assertEqual(current_route(source="other",workflow_bytes=b"",event="push",
                                       ref=MAIN,changed_paths=[],tests_pass=True),
                         "unknown_unreviewed_workflow")
        self.assertEqual(self.current("fixture-samrad","workflow_run"),"unknown_event")

    def test_candidate_code_events_always_test_only(self):
        for event in ("push","pull_request"):
            ctx=dict(self.context,event=event)
            app=dict(self.approval,event=event)
            self.assertEqual(self.evaluate(ctx,app)["status"],"TEST_ONLY")
            self.assertIsNone(self.evaluate(ctx,None)["reservation_plan"])

    def test_candidate_schedule_always_hold(self):
        ctx=dict(self.context,event="schedule")
        app=dict(self.approval,event="schedule")
        self.assertEqual(self.evaluate(ctx,app)["reason"],"scheduled_activation_not_qualified")

    def test_candidate_unknown_event_or_ref_hold(self):
        for ctx in (dict(self.context,event="workflow_run"),dict(self.context,ref="refs/heads/other"),
                    dict(self.context,ref="refs/tags/v1")):
            self.assertEqual(self.evaluate(ctx)["status"],"HOLD")

    def test_symbolic_exact_manual_eligible_not_authorized(self):
        result=self.evaluate()
        self.assertEqual(result["status"],"ELIGIBLE_FIXTURE_ONLY")
        self.assertEqual(result["reservation_plan"]["source"],"fixture-planned")
        self.assertEqual(result["reservation_plan"]["budget"],self.approval["budget"])
        self.assertFalse(result["dispatch_allowed"])

    def test_sources_separate_dispositions(self):
        ctx=dict(self.context,source="fixture-samrad",scope="fixture-regional-samrad")
        self.assertEqual(self.evaluate(ctx)["status"],"HOLD")
        app=dict(self.approval,source=ctx["source"],scope=ctx["scope"],approval_id="FXAPP0002")
        self.assertEqual(self.evaluate(ctx,app)["status"],"ELIGIBLE_FIXTURE_ONLY")
        bad=dict(ctx,scope="fixture-national-planned")
        self.assertEqual(self.evaluate(bad,dict(app,scope=bad["scope"]))["status"],"HOLD")

    def test_priority_access_probe_not_collection_approval(self):
        app=dict(self.approval,purpose="metadata-only-priority")
        self.assertEqual(self.evaluate(approval=app)["reason"],"wrong_disposition_purpose")
        self.assertEqual(self.evaluate(approval=None)["status"],"HOLD")

    def test_revision_and_candidate_digest_exact_match(self):
        for key,value in (("commit","c"*40),("candidate_sha256","d"*64),
                          ("run_id","FXRUN0002")):
            with self.subTest(key=key):
                self.assertEqual(self.evaluate(dict(self.context,**{key:value}))["reason"],
                                 "disposition_binding_mismatch")

    def test_rerun_or_boolean_attempt_blocked(self):
        for n in (2,True,0):
            ctx=dict(self.context,run_attempt=n)
            self.assertEqual(self.evaluate(ctx,dict(self.approval,run_attempt=n))["status"],"HOLD")

    def test_each_gate_independently_required(self):
        for k in GATES:
            for v in (False,None,1):
                app=dict(self.approval,gates=dict(self.approval["gates"],**{k:v}))
                self.assertEqual(self.evaluate(approval=app)["reason"],"qualification_missing")
        app=dict(self.approval,gates={k:True for k in GATES[:-1]})
        self.assertEqual(self.evaluate(approval=app)["status"],"HOLD")

    def test_failed_checks_and_stop(self):
        for ctx in (dict(self.context,ordinary_checks=False),dict(self.context,safety_stop=True),
                    dict(self.context,ordinary_checks=1),dict(self.context,safety_stop=0)):
            self.assertEqual(self.evaluate(ctx)["status"],"HOLD")

    def test_time_bounds_and_malformed_timestamp(self):
        for at in ("2026-01-03T11:59:29Z","2026-01-03T12:02:00Z","not-time"):
            self.assertEqual(self.evaluate(dict(self.context,now=at))["status"],"HOLD")
        app=dict(self.approval,expires_at="2026-01-03T12:10:00Z")
        self.assertEqual(self.evaluate(approval=app)["status"],"HOLD")

    def test_budget_bounds_and_insufficient_remaining_window(self):
        for budget in (dict(requests=0,bytes=100,seconds=60),
                       dict(requests=17,bytes=100,seconds=60),
                       dict(requests=1,bytes=1048577,seconds=60),
                       dict(requests=1,bytes=100,seconds=True),
                       dict(requests=1,bytes=100)):
            self.assertEqual(self.evaluate(approval=dict(self.approval,budget=budget))["status"],"HOLD")
        self.assertEqual(self.evaluate(dict(self.context,now="2026-01-03T12:01:01Z"))["status"],"HOLD")

    def test_plan_copies_budget_no_alias(self):
        result=self.evaluate()
        result["reservation_plan"]["budget"]["requests"]=999
        self.assertEqual(self.approval["budget"]["requests"],4)

    def test_reservation_reopened_file_consumed(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"fixture-reservations.sqlite"
            c=sqlite3.connect(path)
            initialize_reservations(c)
            first=reserve(c,context=self.context,approval=self.approval)
            self.assert_safe(first)
            self.assertEqual(first["status"],"RESERVED_FIXTURE_ONLY")
            c.close()
            c=sqlite3.connect(path)
            try:
                self.assertEqual(reserve(c,context=self.context,approval=self.approval)["reason"],
                                 "disposition_or_run_already_consumed")
                self.assertEqual(c.execute("SELECT COUNT(*) FROM reservations").fetchone()[0],1)
            finally:
                c.close()

    def test_reservation_id_and_run_id_independent_replay_stops(self):
        c=sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        initialize_reservations(c)
        reserve(c,context=self.context,approval=self.approval)
        # New disposition for same run, or same approval for another run.
        self.assertEqual(reserve(c,context=self.context,
                         approval=dict(self.approval,approval_id="FXAPP0002"))["status"],"HOLD")
        ctx=dict(self.context,run_id="FXRUN0002")
        self.assertEqual(reserve(c,context=ctx,approval=dict(self.approval,run_id=ctx["run_id"]))["status"],"HOLD")
        self.assertEqual(reserve(c,context=ctx,approval=dict(self.approval,run_id=ctx["run_id"],
                        approval_id="FXAPP0002"))["status"],"RESERVED_FIXTURE_ONLY")

    def test_test_only_and_hold_no_reservation(self):
        c=sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        initialize_reservations(c)
        self.assertEqual(reserve(c,context=dict(self.context,event="push"),
                                 approval=self.approval)["status"],"TEST_ONLY")
        self.assertEqual(reserve(c,context=self.context,approval=None)["status"],"HOLD")
        self.assertEqual(c.execute("SELECT COUNT(*) FROM reservations").fetchone()[0],0)

    def test_no_reinitialize_consumed_database(self):
        c=sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        initialize_reservations(c)
        reserve(c,context=self.context,approval=self.approval)
        with self.assertRaises(ValueError):
            initialize_reservations(c)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM reservations").fetchone()[0],1)
