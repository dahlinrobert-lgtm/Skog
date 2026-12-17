"""Inert activation workflow fixture, with DNS/socket and transport denied."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import socket

from scripts import rewetting_pilot_activation_candidate as candidate
from scripts import rewetting_pilot_plan_only as base

SOURCE = Path(__file__).resolve().parents[1]


class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"repo"
        self.root.mkdir()
        self.temp = Path(tmp.name)/"runner"
        self.temp.mkdir()
        self.git("init", "--quiet")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        for path in (candidate.WORKFLOW, candidate.ENTRYPOINT):
            (self.root/path).parent.mkdir(parents=True, exist_ok=True)
            (self.root/path).write_bytes((SOURCE/path).read_bytes())
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        self.rev = self.git("rev-parse", "HEAD")
        self.env = {
            "GITHUB_ACTIONS":"true", "GITHUB_REPOSITORY":base.REPOSITORY,
            "GITHUB_EVENT_NAME":"workflow_dispatch", "GITHUB_REF":base.REF,
            "GITHUB_WORKFLOW_REF":f"{base.REPOSITORY}/{candidate.WORKFLOW}@{base.REF}",
            "GITHUB_SHA":self.rev,"GITHUB_WORKFLOW_SHA":self.rev,
            "GITHUB_RUN_ID":"123","GITHUB_RUN_ATTEMPT":"1",
            "RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux","RUNNER_ARCH":"X64",
            "GITHUB_WORKSPACE":str(self.root),"RUNNER_TEMP":str(self.temp),
        }
        for name in ("getaddrinfo", "socket", "create_connection"):
            guard = patch.object(socket, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def git(self, *args):
        return subprocess.check_output(["git","-C",str(self.root),*args], text=True,
                                       stderr=subprocess.DEVNULL).strip()

    def generate(self, **overrides):
        return candidate.generate(self.root, {**self.env,**overrides})

    def test_exact_identity_with_no_authority(self):
        digest = self.generate()
        out = self.temp/candidate.OUTPUT
        self.assertEqual({p.name for p in out.iterdir()}, {"candidate.json","SHA256SUMS"})
        raw = (out/"candidate.json").read_bytes()
        self.assertEqual(digest, hashlib.sha256(raw).hexdigest())
        self.assertEqual((out/"SHA256SUMS").read_text(), f"{digest}  candidate.json\n")
        obj = json.loads(raw)
        self.assertEqual(obj["revision"],self.rev)
        self.assertEqual(obj["run_id"],"123")
        for key,path in (("workflow",candidate.WORKFLOW),("entrypoint",candidate.ENTRYPOINT)):
            self.assertEqual(obj[key]["sha256"],hashlib.sha256((self.root/path).read_bytes()).hexdigest())
            self.assertEqual(obj[key]["git_blob_sha"],self.git("rev-parse",f"HEAD:{path}"))
        for key in ("actual_activation_run","run_provenance_authenticated","activation_review_verified",
                    "approval_request_issued","trusted_owner_approval_verified","trusted_clock_verified",
                    "authoritative_ledger_verified","runner_egress_verified","source_contact_authorized",
                    "source_contact_performed","execution_allowed","publication_allowed","live_enabled"):
            self.assertIs(obj[key],False)

    def test_context_mismatch(self):
        for key,value in (("GITHUB_RUN_ATTEMPT","2"),("GITHUB_REF","refs/heads/other"),
                          ("GITHUB_WORKFLOW_REF","other"),("GITHUB_WORKFLOW_SHA","a"*40),
                          ("GITHUB_EVENT_NAME","push"),("GITHUB_RUN_ID","0"),
                          ("RUNNER_ENVIRONMENT","self-hosted"),("GITHUB_REPOSITORY","other/Skog")):
            with self.subTest(key=key),self.assertRaises(base.PlanOnlyRejected):
                self.generate(**{key:value})
        self.assertFalse((self.temp/candidate.OUTPUT).exists())

    def test_wrong_checkout(self):
        with self.assertRaises(base.PlanOnlyRejected):
            self.generate(GITHUB_SHA="a"*40,GITHUB_WORKFLOW_SHA="a"*40)

    def test_dirty_workflow(self):
        (self.root/candidate.WORKFLOW).write_text("modified")
        with self.assertRaises(base.PlanOnlyRejected):
            self.generate()

    def test_blob_check_independent_of_status(self):
        (self.root/candidate.ENTRYPOINT).write_text("modified")
        with patch.object(base,"verify_checkout"),self.assertRaisesRegex(base.PlanOnlyRejected,"candidate_blob_mismatch"):
            self.generate()

    def test_symlink_workflow(self):
        target = self.temp/"workflow"
        target.write_bytes((self.root/candidate.WORKFLOW).read_bytes())
        (self.root/candidate.WORKFLOW).unlink()
        (self.root/candidate.WORKFLOW).symlink_to(target)
        with patch.object(base,"verify_checkout"),self.assertRaises(base.PlanOnlyRejected):
            self.generate()

    def test_wrong_size(self):
        (self.root/candidate.ENTRYPOINT).write_bytes(b"x"*(candidate.MAX_FILE_BYTES+1))
        with patch.object(base,"verify_checkout"),self.assertRaisesRegex(base.PlanOnlyRejected,"invalid_candidate_file_size"):
            self.generate()

    def test_disabled_gate_required(self):
        with patch.object(base.live,"LIVE_ENABLED",True),self.assertRaises(base.PlanOnlyRejected):
            self.generate()

    def test_reuse_denied(self):
        digest = self.generate()
        with self.assertRaises(base.PlanOnlyRejected):
            self.generate()
        self.assertEqual(base.sha256((self.temp/candidate.OUTPUT/"candidate.json").read_bytes()),digest)

    def test_temp_inside_checkout_denied(self):
        with self.assertRaises(base.PlanOnlyRejected):
            self.generate(RUNNER_TEMP=str(self.root))

    def test_override_presence_only(self):
        self.generate(https_proxy="SECRET")
        raw = (self.temp/candidate.OUTPUT/"candidate.json").read_bytes()
        self.assertNotIn(b"SECRET",raw)
        self.assertTrue(json.loads(raw)["environment_override_present"]["HTTPS_PROXY"])

    def test_workflow_no_authority_or_live_step(self):
        raw = (SOURCE/candidate.WORKFLOW).read_text()
        self.assertEqual(raw.count("workflow_dispatch:"),1)
        self.assertIn("github.run_attempt == 1",raw)
        self.assertIn("persist-credentials: false",raw)
        self.assertIn("contents: read",raw)
        self.assertEqual(raw.count("run: "),1)
        self.assertIn("run: python -B -E -s -m scripts.rewetting_pilot_activation_candidate",raw)
        for forbidden in ("id-token:", "secrets.", "environment:", "workflow_call:", "schedule:", "push:", "inputs:", "write", "curl ", "continue-on-error"):
            self.assertNotIn(forbidden,raw)


if __name__ == "__main__":
    unittest.main()
