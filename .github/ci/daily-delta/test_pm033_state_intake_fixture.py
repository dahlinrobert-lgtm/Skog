"""Offline state and paginated-run intake tests; no API or provider traffic."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

from pm033_pause_drain_fixture import ROSTER, LIVE_STATES
from pm033_workflow_candidate_fixture import REVIEWED
from pm033_state_intake_fixture import reconcile, WORKFLOW_IDS

ROOT=Path(__file__).resolve().parents[3]
NOW=1000
REV="a"*40
HEAD="b"*40


class StateIntakeTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket","socket.getaddrinfo","socket.create_connection"):
            p=patch(name,side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.bytes={p:(ROOT/p).read_bytes() for p in REVIEWED}
        self.meta={n:{"id": WORKFLOW_IDS[n], "path": ".github/workflows/"+n+".yml",
                      "state": "active", "observed_at": 990} for n in ROSTER}
        self.pages={s:[self.page(s)] for s in LIVE_STATES}

    def page(self, status, rows=None, total=0, page=1, per=10):
        return {"status":status,"page":page,"per_page":per,"total_count":total,
                "runs":rows or [],"observed_at":990}

    def runrow(self, status="queued", ident=1, name="national-monitor"):
        return {"id":ident,"attempt":1,"workflow_id":WORKFLOW_IDS[name],
                "path":".github/workflows/"+name+".yml","status":status,
                "head_sha":HEAD,"conclusion":None}

    def check(self, **kw):
        args=dict(revision=REV,now=NOW,metadata_rows=self.meta,
                  pages_by_status=self.pages,workflow_bytes=self.bytes)
        args.update(kw)
        r=reconcile(**args)
        self.assertEqual(r["status"],"HOLD")
        for k in ("queue_empty_verified","actual_permissions_verified",
                  "dependency_closure_verified","actual_state_verified",
                  "pause_allowed","restore_allowed","dispatch_allowed","archive_changed"):
            self.assertIs(r[k],False)
        self.assertEqual(r["source_requests"],0)
        return r

    def incomplete(self, **kw):
        r=self.check(**kw)
        self.assertFalse(r["supplied_pages_consistent"])
        self.assertIsNone(r["listed_nonterminal_counts"])
        return r

    def test_zero_page_is_only_supplied_consistency(self):
        r=self.check()
        self.assertTrue(r["supplied_pages_consistent"])
        self.assertEqual(r["listed_nonterminal_counts"],dict.fromkeys(ROSTER,0))

    def test_active_status_preserved_despite_missing_runs(self):
        self.pages["in_progress"]=[self.page("in_progress",total=174)]
        r=self.incomplete()
        self.assertEqual(r["reported_workflow_states"],dict.fromkeys(ROSTER,"active"))
        self.assertEqual(r["page_consistency"]["in_progress"],"COUNT_ROW_MISMATCH")

    def test_pending_count_row_mismatch(self):
        self.pages["pending"]=[self.page("pending",total=6)]
        self.incomplete()

    def test_two_pages_total_drift(self):
        a=[self.runrow("in_progress",1)]
        b=[self.runrow("in_progress",2)]
        self.pages["in_progress"]=[self.page("in_progress",a,2,1,1),
                                   self.page("in_progress",b,1,2,1)]
        self.assertEqual(self.incomplete()["page_consistency"]["in_progress"],
                         "COUNT_OR_PAGE_DRIFT")

    def test_complete_two_page_list_and_other_revision(self):
        self.pages["queued"]=[self.page("queued",[self.runrow(ident=1)],2,1,1),
                              self.page("queued",[self.runrow(ident=2)],2,2,1)]
        r=self.check()
        self.assertTrue(r["supplied_pages_consistent"])
        self.assertEqual(r["listed_nonterminal_counts"]["national-monitor"],2)
        self.assertNotEqual(HEAD,REV)

    def test_pagination_truncated(self):
        self.pages["queued"]=[self.page("queued",[self.runrow()],2,1,1)]
        self.assertEqual(self.incomplete()["page_consistency"]["queued"],
                         "INCOMPLETE_PAGINATION")

    def test_page_missing_or_out_of_order(self):
        for pages in ([],[self.page("queued",page=2)]):
            with self.subTest(pages=pages):
                self.pages["queued"]=pages
                self.incomplete()

    def test_missing_status_filter(self):
        del self.pages["requested"]
        self.incomplete()

    def test_unrelated_pages_run_not_misclassified(self):
        row=self.runrow()
        row.update(workflow_id=999,path="dynamic/pages/pages-build-deployment")
        self.pages["queued"]=[self.page("queued",[row],1)]
        r=self.check()
        self.assertTrue(r["supplied_pages_consistent"])
        self.assertEqual(r["listed_nonterminal_counts"]["national-monitor"],0)

    def test_run_path_or_id_collision(self):
        for key,value in (("path",".github/workflows/monitor.yml"),("workflow_id",999)):
            with self.subTest(key=key):
                row=self.runrow()
                row[key]=value
                self.pages["queued"]=[self.page("queued",[row],1)]
                self.incomplete()

    def test_metadata_wrong_workflow_id(self):
        self.meta["national-monitor"]["id"]=1
        self.assertEqual(self.incomplete()["reported_workflow_states"]["national-monitor"],
                         "UNKNOWN")

    def test_disabled_report_not_effective_pause_attestation(self):
        self.meta["national-monitor"]["state"]="disabled_manually"
        r=self.check()
        self.assertEqual(r["reported_workflow_states"]["national-monitor"],"disabled_manually")

    def test_missing_independent_producer(self):
        del self.meta["skogskoll-source-probe"]
        self.assertEqual(self.incomplete()["reported_workflow_states"]["skogskoll-source-probe"],
                         "UNKNOWN")

    def test_stale_or_future_metadata(self):
        for time in (879,1001,True):
            with self.subTest(time=time):
                self.meta["monitor"]["observed_at"]=time
                self.incomplete()

    def test_stale_page(self):
        self.pages["waiting"][0]["observed_at"]=879
        self.incomplete()

    def test_duplicate_run_within_filter(self):
        r=self.runrow()
        self.pages["queued"]=[self.page("queued",[r,copy.deepcopy(r)],2)]
        self.assertEqual(self.incomplete()["page_consistency"]["queued"],"DUPLICATE_RUN")

    def test_duplicate_run_across_statuses(self):
        self.pages["queued"]=[self.page("queued",[self.runrow()],1)]
        self.pages["waiting"]=[self.page("waiting",[self.runrow("waiting")],1)]
        self.assertTrue(self.incomplete()["cross_status_duplicate"])

    def test_wrong_filter_or_terminal_conclusion(self):
        for key,val in (("status","completed"),("conclusion","success"),("attempt",True)):
            with self.subTest(key=key):
                row=self.runrow()
                row[key]=val
                self.pages["queued"]=[self.page("queued",[row],1)]
                self.incomplete()

    def test_unknown_state(self):
        self.meta["monitor"]["state"]="mystery"
        self.incomplete()

    def test_definition_drift_and_invalid_revision(self):
        bad=dict(self.bytes)
        bad[next(iter(bad))]=b"changed"
        self.assertFalse(self.incomplete(workflow_bytes=bad)["source_definition_pins_match"])
        self.incomplete(revision="unknown")

    def test_bounds_and_malformed_types(self):
        for p in (self.page("queued",total=True),self.page("queued",per=11),
                  self.page("queued",total=101),{"extraneous":"field"}):
            with self.subTest(p=p):
                self.pages["queued"]=[p]
                self.incomplete()


if __name__=="__main__":
    unittest.main()
