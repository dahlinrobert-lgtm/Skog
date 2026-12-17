"""Local Git fixture, no network/credential/source access."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_plan_only as plan
from scripts import rewetting_pilot_gate as gate


class PlanOnlyTests(unittest.TestCase):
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
        (self.root/"tracked").write_text("fixture", encoding="utf-8")
        self.git("add", "tracked")
        self.git("commit", "-qm", "fixture")
        self.rev = self.git("rev-parse", "HEAD")
        self.env = {
            "GITHUB_ACTIONS":"true", "GITHUB_REPOSITORY":plan.REPOSITORY,
            "GITHUB_EVENT_NAME":"workflow_dispatch", "GITHUB_REF":plan.REF,
            "GITHUB_WORKFLOW_REF":f"{plan.REPOSITORY}/{plan.WORKFLOW}@{plan.REF}",
            "GITHUB_SHA":self.rev, "GITHUB_WORKFLOW_SHA":self.rev,
            "GITHUB_RUN_ID":"123", "GITHUB_RUN_ATTEMPT":"1",
            "RUNNER_ENVIRONMENT":"github-hosted", "RUNNER_OS":"Linux", "RUNNER_ARCH":"X64",
            "GITHUB_WORKSPACE":str(self.root), "RUNNER_TEMP":str(self.temp),
        }
        for name in ("getaddrinfo", "socket", "create_connection"):
            guard = patch.object(socket, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def git(self, *args):
        return subprocess.check_output(["git","-C",str(self.root),*args], text=True,
                                       stderr=subprocess.DEVNULL).strip()

    def generate(self, **overrides):
        return plan.generate(self.root, {**self.env,**overrides})

    def test_exact_checkout_plan_and_manifest(self):
        digest = self.generate()
        out = self.temp/plan.OUTPUT
        self.assertEqual({x.name for x in out.iterdir()}, {"plan.json","evidence.json","SHA256SUMS"})
        raw = (out/"plan.json").read_bytes()
        gate.validate_plan(raw, expected_revision=self.rev, expected_sha256=digest)
        evidence = json.loads((out/"evidence.json").read_bytes())
        self.assertEqual(evidence["checkout_revision"], self.rev)
        self.assertEqual(evidence["plan_sha256"], digest)
        self.assertEqual(evidence["plan_bytes"], len(raw))
        self.assertEqual(evidence["run_id"], "123")
        for key in ("owner_approval_verified","runner_egress_verified","source_dns_checked",
                    "source_tls_checked","live_enabled","source_contact_performed","publication_performed"):
            self.assertIs(evidence[key], False)
        self.assertEqual(evidence["source_freshness"], "unknown")
        self.assertEqual(evidence["source_completeness"], "unknown")
        for line in (out/"SHA256SUMS").read_text().splitlines():
            checksum, name = line.split("  ")
            self.assertEqual(checksum, hashlib.sha256((out/name).read_bytes()).hexdigest())
        self.assertEqual(self.git("status","--porcelain"), "")

    def test_wrong_revision_rejected_before_output(self):
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"checkout_revision_mismatch"):
            self.generate(GITHUB_SHA="a"*40, GITHUB_WORKFLOW_SHA="a"*40)
        self.assertFalse((self.temp/plan.OUTPUT).exists())

    def test_wrong_workflow_revision(self):
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"workflow_revision_mismatch"):
            self.generate(GITHUB_WORKFLOW_SHA="a"*40)

    def test_wrong_contexts_rejected(self):
        for key,value in (("GITHUB_REF","refs/heads/other"),("GITHUB_EVENT_NAME","push"),
                          ("GITHUB_REPOSITORY","other/Skog"),("GITHUB_ACTIONS","false"),
                          ("RUNNER_ENVIRONMENT","self-hosted"),("RUNNER_OS","Windows"),
                          ("RUNNER_ARCH","ARM64"),("GITHUB_WORKFLOW_REF","other")):
            with self.subTest(key=key), self.assertRaises(plan.PlanOnlyRejected):
                self.generate(**{key:value})
        self.assertFalse((self.temp/plan.OUTPUT).exists())

    def test_invalid_run_identity(self):
        for field in ("GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT"):
            for value in ("0","", "-1","1\n2","a"):
                with self.subTest(field=field,value=value), self.assertRaises(plan.PlanOnlyRejected):
                    self.generate(**{field:value})

    def test_dirty_tracked_checkout_rejected(self):
        (self.root/"tracked").write_text("modified")
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"checkout_not_clean"):
            self.generate()

    def test_untracked_checkout_rejected(self):
        (self.root/"untracked").write_text("fixture")
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"checkout_not_clean"):
            self.generate()

    def test_wrong_workspace_rejected(self):
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"workspace_mismatch"):
            self.generate(GITHUB_WORKSPACE=str(self.temp))

    def test_output_inside_repo_rejected(self):
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"runner_temp_inside_checkout"):
            self.generate(RUNNER_TEMP=str(self.root))

    def test_existing_output_cannot_be_overwritten(self):
        self.generate()
        before = (self.temp/plan.OUTPUT/"plan.json").read_bytes()
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"output_already_exists"):
            self.generate()
        self.assertEqual((self.temp/plan.OUTPUT/"plan.json").read_bytes(), before)

    def test_symlink_output_rejected(self):
        (self.temp/plan.OUTPUT).symlink_to(self.temp/"absent")
        with self.assertRaisesRegex(plan.PlanOnlyRejected,"output_already_exists"):
            self.generate()

    def test_override_presence_only_no_values(self):
        self.generate(https_proxy="SECRET_PROXY_VALUE", SSL_CERT_FILE="SECRET_PATH")
        evidence = (self.temp/plan.OUTPUT/"evidence.json").read_bytes()
        obj = json.loads(evidence)
        self.assertTrue(obj["environment_override_present"]["HTTPS_PROXY"])
        self.assertTrue(obj["environment_override_present"]["SSL_CERT_FILE"])
        self.assertNotIn(b"SECRET",evidence)
        self.assertFalse(obj["runner_egress_verified"])

    def test_git_environment_override_ignored(self):
        with patch.dict(os.environ, {"GIT_DIR":"/nonexistent", "GIT_INDEX_FILE":"/invalid"}):
            self.generate()
        self.assertTrue((self.temp/plan.OUTPUT/"plan.json").exists())

    def test_local_git_failure_is_sanitized(self):
        with patch.object(subprocess,"run",side_effect=subprocess.CalledProcessError(
                1,["git"],output=b"secret",stderr=b"secret")):
            with self.assertRaisesRegex(plan.PlanOnlyRejected,"local_git_check_failed"):
                self.generate()

    def test_live_candidate_must_remain_disabled(self):
        with patch.object(plan.live, "LIVE_ENABLED", True):
            with self.assertRaisesRegex(plan.PlanOnlyRejected,"live_candidate_not_disabled"):
                self.generate()
        self.assertFalse((self.temp/plan.OUTPUT).exists())

    def test_cli_clean_checkout_end_to_end(self):
        source = Path(plan.__file__).parent
        target = self.root/"scripts"
        target.mkdir()
        for name in ("rewetting_pilot_plan_only.py", "rewetting_pilot_gate.py",
                     "rewetting_live_exchange_candidate.py", "rewetting_https_loopback.py",
                     "rewetting_bounded_transport.py", "rewetting_collection_candidate.py",
                     "rewetting_publication_contract.py", "collect_skogsstyrelsen_rewetting.py"):
            shutil.copyfile(source/name, target/name)
        self.git("add","scripts")
        self.git("commit","-qm","fixture CLI")
        revision = self.git("rev-parse","HEAD")
        env = {**os.environ, **self.env, "GITHUB_SHA":revision, "GITHUB_WORKFLOW_SHA":revision}
        result = subprocess.run([sys.executable,"-B","-E","-s","-m",
                                 "scripts.rewetting_pilot_plan_only"],
                                cwd=self.root,env=env,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn(b"Plan-only bundle verified",result.stdout)
        out = self.temp/plan.OUTPUT
        self.assertEqual(json.loads((out/"evidence.json").read_bytes())["checkout_revision"],revision)
        self.assertEqual(self.git("status","--porcelain"),"")

    def test_readback_tamper_fails(self):
        original = Path.read_bytes
        def tampered(path):
            result = original(path)
            return result+b"x" if path.name=="plan.json" else result
        with patch.object(Path,"read_bytes",tampered):
            with self.assertRaisesRegex(plan.PlanOnlyRejected,"bundle_readback_mismatch"):
                self.generate()


if __name__ == "__main__":
    unittest.main()
