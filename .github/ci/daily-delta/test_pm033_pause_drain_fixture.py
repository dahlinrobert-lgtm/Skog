"""Synthetic pause/drain/restore decision tests; no Actions or provider calls."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

from pm033_pause_drain_fixture import evaluate, PRODUCERS, PROTECTED, ROSTER
from pm033_workflow_candidate_fixture import REVIEWED

ROOT = Path(__file__).resolve().parents[3]
REV = "a"*40
HEAD = "b"*40
NOW = 1000


class PauseDrainTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection"):
            p=patch(name, side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.pre = self.frame(900)
        self.pre["workflow_states"]["national-monitor"]["runs"] = [
            {"id": 1, "attempt": 1, "head_sha": HEAD, "status": "in_progress", "conclusion": None}]
        self.post = copy.deepcopy(self.pre)
        self.post["observed_at"] = 940
        for n in PRODUCERS:
            self.post["workflow_states"][n]["state"] = "disabled_manually"
        self.post["workflow_states"]["national-monitor"]["runs"][0].update(
            status="completed", conclusion="failure")
        self.last = copy.deepcopy(self.post)
        self.last["observed_at"] = 975
        self.pause = self.approval("pause", 890, "fixture-pause")
        self.restore = self.approval("restore_test_only", 960, "fixture-restore")
        self.raw = Path(__file__).with_name("pm033_workflow_candidates.json").read_bytes()
        self.bytes = {p: (ROOT/p).read_bytes() for p in REVIEWED}
        self.review = {"target": "national-monitor", "candidate_revision": REV,
                       "ordinary_checks": True, "independent_protected_review": True,
                       "rollback_review": True, "test_only_install_review": True}

    def frame(self, t):
        return {"revision": REV, "observed_at": t, "all_pages": True,
                "dependency_census": True,
                "workflow_states": {n: {"blob": REVIEWED[".github/workflows/"+n+".yml"],
                    "state": "active", "permission_reviewed": True,
                    "custody_preserved": True, "scope_reviewed": True, "runs": []}
                    for n in ROSTER}}

    def approval(self, phase, t, ident):
        return {"id": ident, "phase": phase, "target": "planned", "revision": REV,
                "issued_at": t, "expires_at": 1050, "scope": list(PRODUCERS),
                "preserve_only": True, "synthetic": True}

    def check(self, phase="drain_review", **kw):
        args = dict(phase=phase, target="planned", revision=REV, now=NOW, pre=self.pre)
        if phase != "pause_review":
            args.update(post=self.post, confirm=self.last, pause_approval=self.pause)
        if phase == "restore_review":
            args.update(restore_approval=self.restore, restore_review=self.review,
                        candidate=self.raw, workflow_bytes=self.bytes)
        args.update(kw)
        result = evaluate(**args)
        for k in ("actual_state_verified", "pause_allowed", "cancel_allowed", "restore_allowed",
                  "dispatch_allowed", "archive_changed", "production_authority"):
            self.assertIs(result[k], False)
        self.assertEqual(result["source_requests"], 0)
        self.assertIs(result["synthetic_only"], True)
        return result

    def hold(self, phase="drain_review", reason=None, **kw):
        r=self.check(phase, **kw)
        self.assertEqual(r["status"], "HOLD")
        if reason:
            self.assertEqual(r["reason"], reason)

    def test_inventory_only(self):
        self.assertEqual(self.check("pause_review")["status"], "PAUSE_REVIEW_READY")

    def test_drain_failed_terminal_is_not_data_success(self):
        self.assertEqual(self.check()["status"], "DRAIN_REVIEW_READY")

    def test_restore_review_only(self):
        self.assertEqual(self.check("restore_review")["status"], "TEST_ONLY_RESTORE_REVIEW_READY")

    def test_samrad_independent_target(self):
        self.pause["target"]=self.restore["target"]="samrad"
        self.review["target"]="collect-samrad"
        self.assertEqual(self.check("restore_review",target="samrad")["status"],
                         "TEST_ONLY_RESTORE_REVIEW_READY")

    def test_no_completed_target(self):
        self.hold("pause_review",target="completed")

    def test_incomplete_pagination_or_dependency(self):
        for key in ("all_pages","dependency_census"):
            with self.subTest(key=key):
                pre=copy.deepcopy(self.pre)
                pre[key]=False
                self.hold("pause_review",pre=pre)

    def test_missing_independent_producer(self):
        for name in ("skogskoll-source-probe","skogsstyrelsen-monthly-source-audit"):
            with self.subTest(name=name):
                pre=copy.deepcopy(self.pre)
                del pre["workflow_states"][name]
                self.hold("pause_review",pre=pre)

    def test_unknown_state_and_revision(self):
        self.pre["workflow_states"]["monitor"]["state"]="unknown"
        self.hold("pause_review")
        self.pre["workflow_states"]["monitor"]["state"]="active"
        self.hold("pause_review", revision="c"*40)

    def test_unknown_custody_and_permissions(self):
        for field in ("custody_preserved","permission_reviewed","scope_reviewed"):
            with self.subTest(field=field):
                pre=copy.deepcopy(self.pre)
                pre["workflow_states"]["monitor"][field]=None
                self.hold("pause_review",pre=pre)

    def test_stale_or_future_observation(self):
        for t in (879,1001,True):
            with self.subTest(t=t):
                pre=copy.deepcopy(self.pre)
                pre["observed_at"]=t
                self.hold("pause_review",pre=pre)

    def test_blob_drift(self):
        self.last["workflow_states"]["monitor"]["blob"]="d"*40
        self.hold()

    def test_independent_producer_not_disabled(self):
        for n in PRODUCERS:
            with self.subTest(workflow=n):
                last=copy.deepcopy(self.last)
                last["workflow_states"][n]["state"]="active"
                self.hold(confirm=last,reason="source_route_not_paused")

    def test_protected_workflows_never_implicitly_disabled(self):
        for n in PROTECTED:
            with self.subTest(workflow=n):
                last=copy.deepcopy(self.last)
                last["workflow_states"][n]["state"]="disabled_manually"
                self.hold(confirm=last,reason="protected_workflow_state_changed")

    def test_queued_or_running_after_pause(self):
        for status in ("queued","pending","waiting","requested","in_progress"):
            with self.subTest(status=status):
                post=copy.deepcopy(self.post)
                post["workflow_states"]["national-monitor"]["runs"][0].update(
                    status=status, conclusion=None)
                self.hold(post=post,reason="run_not_terminal")

    def test_unknown_conclusion(self):
        self.last["workflow_states"]["national-monitor"]["runs"][0]["conclusion"]="unknown"
        self.hold()

    def test_missing_earlier_run(self):
        self.last["workflow_states"]["national-monitor"]["runs"]=[]
        self.hold(reason="run_identity_or_history_drift")

    def test_late_run_and_retry(self):
        for change in ({"id":2},{"attempt":2}):
            with self.subTest(change=change):
                last=copy.deepcopy(self.last)
                run=last["workflow_states"]["national-monitor"]["runs"][0]
                run.update(change)
                self.hold(confirm=last,reason="run_identity_or_history_drift")

    def test_terminal_history_rewritten(self):
        self.last["workflow_states"]["national-monitor"]["runs"][0]["conclusion"]="success"
        self.hold(reason="run_identity_or_history_drift")

    def test_run_duplicate_between_workflows(self):
        self.last["workflow_states"]["monitor"]["runs"]=copy.deepcopy(
            self.last["workflow_states"]["national-monitor"]["runs"])
        self.hold()

    def test_quiet_window(self):
        self.last["observed_at"]=969
        self.hold(reason="quiet_window_missing")

    def test_missing_or_expired_pause_approval(self):
        self.hold(pause_approval=None)
        self.pause["expires_at"]=NOW
        self.hold(reason="pause_disposition_missing_or_expired")

    def test_wrong_approval_target_revision_scope(self):
        for field,val in (("target","samrad"),("revision","c"*40),("scope",list(PRODUCERS[:-1])),
                          ("synthetic",False),("preserve_only",False),("issued_at",901)):
            with self.subTest(field=field):
                approval=copy.deepcopy(self.pause)
                approval[field]=val
                self.hold(pause_approval=approval)

    def test_restore_disposition_distinct_and_fresh(self):
        self.hold("restore_review",restore_approval=None)
        self.restore["id"]=self.pause["id"]
        self.hold("restore_review",reason="disposition_reused")
        self.restore["id"]="different"
        self.restore["issued_at"]=940
        self.hold("restore_review",reason="restore_review_incomplete")

    def test_restore_requires_every_review(self):
        for key in ("ordinary_checks","independent_protected_review","rollback_review",
                    "test_only_install_review"):
            with self.subTest(key=key):
                review=copy.deepcopy(self.review)
                review[key]=False
                self.hold("restore_review",restore_review=review)

    def test_candidate_bytes_and_workflow_drift(self):
        self.hold("restore_review",candidate=b"{}")
        bad=dict(self.bytes)
        bad[next(iter(bad))]=b"changed"
        self.hold("restore_review",workflow_bytes=bad)

    def test_unexpected_phase_evidence(self):
        self.hold("pause_review",pause_approval=self.pause)
        self.hold(restore_approval=self.restore)

    def test_run_on_other_commit_is_not_ignored(self):
        run=self.pre["workflow_states"]["national-monitor"]["runs"][0]
        self.assertNotEqual(run["head_sha"],REV)
        self.post["workflow_states"]["national-monitor"]["runs"][0]["head_sha"]=REV
        self.hold(reason="run_identity_or_history_drift")


if __name__ == "__main__":
    unittest.main()
