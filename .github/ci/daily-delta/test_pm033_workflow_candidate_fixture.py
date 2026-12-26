"""Offline static contract and mutation tests; no workflow dispatch."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from pm033_workflow_candidate_fixture import validate, candidate_route, REVIEWED, expected_candidate
from pm033_activation_fixture import MAIN

ROOT=Path(__file__).resolve().parents[3]
BUNDLE=Path(__file__).with_name("pm033_workflow_candidates.json")


class WorkflowCandidateTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket","socket.getaddrinfo","socket.create_connection"):
            p=patch(name,side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.raw=BUNDLE.read_bytes()
        self.bundle=json.loads(self.raw)
        self.reviewed={p:(ROOT/p).read_bytes() for p in REVIEWED}

    def check(self, data=None, reviewed=None):
        raw=self.raw if data is None else json.dumps(data).encode()
        return validate(raw,self.reviewed if reviewed is None else reviewed)

    def workflow(self, data, kind="planned"):
        return data["candidates"][kind]["workflow_shape"]

    def reject(self, mutate):
        data=copy.deepcopy(self.bundle)
        mutate(data)
        with self.assertRaises(ValueError):
            self.check(data)

    def test_exact_candidates_and_live_inputs(self):
        r=self.check()
        self.assertEqual(r["status"],"VERIFIED_INERT_FIXTURE")
        self.assertEqual(r["candidate_count"],3)
        self.assertEqual(r["reviewed_workflow_count"],13)
        self.assertEqual(r["actual_source_requests"],0)
        for k in ("deployable","dispatch_allowed","archive_changed","production_authority"):
            self.assertIs(r[k],False)

    def test_no_collection_or_schedule_exists(self):
        for kind in self.bundle["candidates"]:
            w=self.workflow(self.bundle,kind)
            self.assertEqual(set(w["jobs"]),{"test"})
            self.assertNotIn("schedule",w["on"])
            self.assertEqual(w["permissions"],{"contents":"read"})
            self.assertFalse(w["jobs"]["test"]["steps"][0]["with"]["persist-credentials"])

    def test_route_code_events_and_manual_only_tests(self):
        for kind in self.bundle["candidates"]:
            path=self.workflow(self.bundle,kind)["on"]["pull_request"]["paths"][0]
            for event in ("pull_request","push","workflow_dispatch"):
                r=candidate_route(self.raw,self.reviewed,kind=kind,event=event,
                                  ref=MAIN,changed_paths=[path])
                self.assertEqual(r["status"],"TEST_ONLY")
                self.assertFalse(r["collection_job_exists"])
                self.assertFalse(r["dispatch_allowed"])
                self.assertEqual(r["actual_source_requests"],0)

    def test_schedule_unknown_nonmatching_push_and_pr(self):
        for kind in self.bundle["candidates"]:
            for event,ref,paths,status in (("schedule",MAIN,[],"NOT_TRIGGERED"),
                    ("workflow_run",MAIN,[],"HOLD_UNKNOWN_EVENT"),
                    ("push","refs/heads/feature",["scripts/monitor_national.py"],"NOT_TRIGGERED"),
                    ("pull_request",MAIN,["unrelated.txt"],"NOT_TRIGGERED")):
                self.assertEqual(candidate_route(self.raw,self.reviewed,kind=kind,event=event,
                    ref=ref,changed_paths=paths)["status"],status)

    def test_unrelated_current_producer_bytes_drift(self):
        for p in REVIEWED:
            changed=dict(self.reviewed)
            changed[p]+=b"\n# drift"
            with self.subTest(p=p),self.assertRaises(ValueError):
                self.check(reviewed=changed)

    def test_reviewed_roster_missing_or_extra(self):
        for changed in ({p:b for p,b in self.reviewed.items() if not p.endswith("monitor.yml")},
                        dict(self.reviewed,unknown=b"x")):
            with self.assertRaises(ValueError):
                self.check(reviewed=changed)

    def test_no_live_step_or_job_can_be_added(self):
        self.reject(lambda b:self.workflow(b)["jobs"].update(archive={"steps":[{"run":"python scripts/monitor_national.py"}]}))
        self.reject(lambda b:self.workflow(b,"samrad")["jobs"]["test"]["steps"].append({"run":"python scripts/collect_samrad.py"}))

    def test_schedule_and_trigger_changes_rejected(self):
        self.reject(lambda b:self.workflow(b)["on"].update(schedule=[{"cron":"47 5 * * *"}]))
        self.reject(lambda b:self.workflow(b)["on"]["push"]["paths"].append("**"))
        self.reject(lambda b:self.workflow(b)["on"]["push"]["branches"].append("feature"))

    def test_privilege_and_secret_injection_rejected(self):
        self.reject(lambda b:self.workflow(b)["permissions"].update(contents="write"))
        self.reject(lambda b:self.workflow(b)["permissions"].update({"id-token":"write"}))
        self.reject(lambda b:self.workflow(b)["jobs"]["test"].update(environment="live"))
        self.reject(lambda b:self.workflow(b)["jobs"]["test"].update(env={"TOKEN":"${{ secrets.TOKEN }}"}))

    def test_checkout_credentials_and_ref_drift(self):
        self.reject(lambda b:self.workflow(b)["jobs"]["test"]["steps"][0]["with"].update({"persist-credentials":True}))
        self.reject(lambda b:self.workflow(b)["jobs"]["test"]["steps"][0]["with"].update(ref="main"))

    def test_actions_and_test_commands_exact(self):
        self.reject(lambda b:self.workflow(b)["jobs"]["test"]["steps"][0].update(uses="other/checkout@v1"))
        self.reject(lambda b:self.workflow(b)["jobs"]["test"]["steps"][-1].update(run="python scripts/monitor_national.py"))
        self.reject(lambda b:self.workflow(b)["jobs"]["test"]["steps"].pop())

    def test_future_collection_cannot_be_enabled(self):
        self.reject(lambda b:b["candidates"]["planned"]["future_collection"].update(activation="READY"))
        self.reject(lambda b:b.update(deployable=True))
        self.reject(lambda b:b.update(dispatch_allowed=True))

    def test_archive_gate_and_artifact_preserved_as_metadata(self):
        self.reject(lambda b:b["candidates"]["planned"]["future_collection"]["archive_requires"].remove("complete_stable_inventory"))
        self.reject(lambda b:b["candidates"]["planned"]["future_collection"]["failure_artifact"].update(retention_days=1))
        self.reject(lambda b:b["candidates"]["samrad"]["future_collection"]["archive_paths"].append("data/national/snapshots"))

    def test_source_scope_never_swapped(self):
        self.reject(lambda b:b["candidates"]["samrad"].update(source_scope="national-planned-notifications"))
        self.reject(lambda b:b["candidates"]["planned"].update(reviewed_live_blob="0"*40))

    def test_diagnostic_no_actual_workflow_or_archive_target(self):
        d=self.bundle["candidates"]["diagnostic"]
        self.assertIsNone(d["reviewed_live_path"])
        self.assertEqual(d["future_collection"]["archive_paths"],[])
        self.reject(lambda b:b["candidates"]["diagnostic"]["future_collection"].update(collector="scripts/monitor_national.py"))
        self.reject(lambda b:b["candidates"]["diagnostic"]["future_collection"]["archive_paths"].append("data/national"))

    def test_duplicate_json_key_and_oversize_rejected(self):
        for raw in (b'{"schema":"x","schema":"y"}',b"x"*32769,b'{"a":NaN}'):
            with self.assertRaises(ValueError):
                validate(raw,self.reviewed)

    def test_bools_not_accepted_as_numeric_substitutes(self):
        self.reject(lambda b:b.update(deployable=0))
        self.reject(lambda b:self.workflow(b)["concurrency"].update({"cancel-in-progress":0}))

    def test_removed_test_condition_rejected(self):
        self.reject(lambda b:self.workflow(b)["jobs"]["test"].pop("if"))

    def test_expected_candidate_mutation_does_not_change_allowlist(self):
        x=expected_candidate("planned")
        x["workflow_shape"]["jobs"]["test"]["steps"][0]["with"]["persist-credentials"]=True
        self.check()

    def test_candidate_route_revalidates_before_returning(self):
        data=copy.deepcopy(self.bundle)
        self.workflow(data)["permissions"]["contents"]="write"
        with self.assertRaises(ValueError):
            candidate_route(json.dumps(data).encode(),self.reviewed,kind="planned",
                            event="push",ref=MAIN,changed_paths=["scripts/monitor_national.py"])

    def test_no_actual_workflow_file_created_by_validation(self):
        before=BUNDLE.read_bytes()
        self.check()
        self.assertEqual(BUNDLE.read_bytes(),before)
