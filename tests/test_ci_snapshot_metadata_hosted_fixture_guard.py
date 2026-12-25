import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import ci_snapshot_metadata_hosted_fixture_guard as g

ROOT=Path(__file__).resolve().parents[1]
SHA="1"*40

def env():
    return {"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":g.REPO,"GITHUB_REPOSITORY_OWNER":g.OWNER,
            "GITHUB_ACTOR":g.OWNER,"GITHUB_TRIGGERING_ACTOR":g.OWNER,"GITHUB_REF":"refs/heads/main",
            "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ATTEMPT":"1","GITHUB_WORKFLOW_REF":g.WORKFLOW_REF,
            "CONFIRMATION":g.CONFIRMATION,"GITHUB_SHA":SHA,"GITHUB_RUN_ID":"123456789",
            "APPROVED_REVISION":SHA}

class HostedGuardTests(unittest.TestCase):
    def test_exact_context(self):
        r=g.validated_context(env(),SHA)
        self.assertEqual(r,{"repository":g.REPO,"revision":SHA,"run_id":"123456789","run_attempt":1,"context_matched":True})
    def test_wrong_owner_ref_event_attempt_workflow(self):
        for key,value in (("GITHUB_ACTIONS","false"),("GITHUB_REPOSITORY","other/Skog"),
                          ("GITHUB_REPOSITORY_OWNER","other"),("GITHUB_ACTOR","other"),
                          ("GITHUB_TRIGGERING_ACTOR","other"),("GITHUB_REF","refs/heads/feature"),
                          ("GITHUB_EVENT_NAME","push"),("GITHUB_RUN_ATTEMPT","2"),
                          ("GITHUB_WORKFLOW_REF","other"),("CONFIRMATION","I_APPROVE_METADATA_ONLY")):
            with self.subTest(key=key):
                e=env();e[key]=value
                with self.assertRaises(ValueError):g.validated_context(e,SHA)
    def test_wrong_revision_run_and_missing_claim(self):
        for key,value in (("GITHUB_SHA","short"),("APPROVED_REVISION","2"*40),("GITHUB_RUN_ID","0"),
                          ("GITHUB_RUN_ID","1x"),("GITHUB_RUN_ID","1"*21)):
            e=env();e[key]=value
            with self.assertRaises(ValueError):g.validated_context(e,SHA)
        with self.assertRaises(ValueError):g.validated_context(env(),"2"*40)
        e=env();del e["GITHUB_ACTOR"]
        with self.assertRaises(ValueError):g.validated_context(e,SHA)
    def test_pin_scope_and_tamper(self):
        g.verify_pins(ROOT)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for rel in g.PINS:
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/rel).read_bytes())
            g.verify_pins(root)
            path=root/next(iter(g.PINS));path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaises(ValueError):g.verify_pins(root)
    def test_pin_symlink_denied(self):
        if os.name!="posix":self.skipTest("POSIX fixture")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);rel=next(iter(g.PINS));p=root/rel;p.parent.mkdir(parents=True)
            p.symlink_to(ROOT/rel)
            with self.assertRaises(ValueError):g.verify_pins(root)
    def test_default_no_execution(self):
        result=subprocess.run([sys.executable,"-I","-B",str(ROOT/"scripts/ci_snapshot_metadata_hosted_fixture_guard.py")],
                              capture_output=True,text=True,timeout=5)
        self.assertEqual(result.returncode,2)
        r=json.loads(result.stdout);self.assertEqual(r["status"],"HOLD_NOT_EXECUTED")
        for key in g.DENIALS:self.assertIs(r[key],False)
    def test_invalid_claim_never_runs_suite(self):
        with patch.object(g.subprocess,"run",return_value=subprocess.CompletedProcess([],0,SHA+"\n","")),patch.dict(os.environ,{},clear=True),patch.object(g,"run_suite") as run,patch("sys.stdout",new_callable=io.StringIO) as stream:
            self.assertEqual(g.main(["--execute-reviewed-synthetic"]),2)
            run.assert_not_called()
            self.assertEqual(json.loads(stream.getvalue())["status"],"HOLD_SYNTHETIC_GUARD_REFUSED")
    def test_mock_hosted_pass_is_hold_not_authority(self):
        counts={"tests_run":71,"failures":0,"errors":0,"skipped":0,"expected_failures":0,"unexpected_successes":0,"synthetic_tests_passed":True}
        with patch.object(g.subprocess,"run",return_value=subprocess.CompletedProcess([],0,SHA+"\n","")),patch.dict(os.environ,env(),clear=True),patch.object(g,"run_suite",return_value=counts),patch("sys.stdout",new_callable=io.StringIO) as stream:
            self.assertEqual(g.main(["--execute-reviewed-synthetic"]),0)
            r=json.loads(stream.getvalue())
            self.assertEqual(r["status"],"HOLD_SYNTHETIC_HOSTED_PASS")
            for key in g.DENIALS:self.assertIs(r[key],False)
    def test_retired_yaml_exact_pins_and_no_active_route(self):
        path=ROOT/".github/ci/snapshot-metadata-synthetic-qualification-retired.yml"
        self.assertFalse((ROOT/".github/ci/snapshot-metadata-synthetic-qualification.yml").exists())
        self.assertFalse((ROOT/".github/workflows/snapshot-metadata-synthetic-qualification.yml").exists())
        self.assertEqual(g.WORKFLOW_REF,g.REPO+"/.github/workflows/snapshot-metadata-synthetic-qualification.yml@refs/heads/main")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),"c72d982f28335819a7dea9f1b4d3b17e5815c064fc44c53bcaf98d8674555754")
        s=path.read_text()
        self.assertIn("on:\n  workflow_dispatch:",s)
        self.assertNotIn("pull_request:",s)
        self.assertNotIn("schedule:",s)
        self.assertNotIn("push:",s)
        self.assertIn("timeout-minutes: 5",s)
        self.assertIn("timeout --signal=TERM --kill-after=5s 150s",s)
        self.assertIn("persist-credentials: false",s)
        self.assertIn("github.run_attempt == 1",s)
        self.assertIn("--execute-reviewed-synthetic",s)
        self.assertNotIn("--execute-reviewed >",s)
        self.assertNotIn("pip install",s)
        self.assertNotIn("snapshot-public-metadata-HOLD-",s)
        pins=dict((p,h) for h,p in re.findall(r"^          ([0-9a-f]{64})  (\S+)$",s,re.M))
        expected={**g.PINS,"scripts/ci_snapshot_metadata_hosted_fixture_guard.py":hashlib.sha256((ROOT/"scripts/ci_snapshot_metadata_hosted_fixture_guard.py").read_bytes()).hexdigest()}
        self.assertEqual(pins,expected)
        sparse=re.search(r"          sparse-checkout: \|\n((?:            /[^\n]+\n)+)",s).group(1)
        paths=[line.strip()[1:] for line in sparse.splitlines()]
        self.assertEqual(len(paths),13)
        self.assertEqual(len(paths),len(set(paths)))
        self.assertEqual(set(paths),set(expected))
        self.assertEqual(s.split("permissions:",1)[0].split("on:",1)[1].splitlines()[1].strip(),"workflow_dispatch:")
        self.assertIn("  contents: read\n",s)

    def test_exact_sparse_projection_runs_full_fixed_cohort(self):
        # Exercise only the actual workflow-declared inputs, never the full tree.
        workflow=(ROOT/".github/ci/snapshot-metadata-synthetic-qualification-retired.yml").read_text()
        sparse=re.search(r"          sparse-checkout: \|\n((?:            /[^\n]+\n)+)",workflow).group(1)
        paths=[line.strip()[1:] for line in sparse.splitlines()]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for rel in paths:
                target=root/rel
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/rel,target)
            self.assertEqual({str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()},set(paths))
            code=("import sys,pathlib,json; root=pathlib.Path.cwd(); sys.path.insert(0,str(root)); "
                  "from scripts.ci_snapshot_metadata_hosted_fixture_guard import run_suite; "
                  "print(json.dumps(run_suite(root)))")
            result=subprocess.run([sys.executable,"-I","-B","-c",code],cwd=root,capture_output=True,text=True,timeout=30,check=True)
            self.assertEqual(json.loads(result.stdout),{"tests_run":71,"failures":0,"errors":0,"skipped":0,
                "expected_failures":0,"unexpected_successes":0,"synthetic_tests_passed":True})
            # Old sparse projection omitted this needed test dependency.
            observation=root/".github/workflows/snapshot-metadata-observation.yml"
            raw=observation.read_bytes()
            observation.unlink()
            with self.assertRaises(ValueError):g.verify_pins(root)
            observation.write_bytes(raw+b" ")
            with self.assertRaises(ValueError):g.verify_pins(root)
