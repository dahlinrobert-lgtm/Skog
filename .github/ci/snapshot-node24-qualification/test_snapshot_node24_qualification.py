import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import yaml
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from scripts import ci_snapshot_node24_qualification as q
SHA="1"*40
CONTEXT={"repository":q.REPO,"revision":SHA,"run_id":"123456789","run_attempt":1}

def env(job="worker"):
    return {"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":q.REPO,"GITHUB_REPOSITORY_OWNER":q.OWNER,
            "GITHUB_ACTOR":q.OWNER,"GITHUB_TRIGGERING_ACTOR":q.OWNER,"GITHUB_REF":"refs/heads/main",
            "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ATTEMPT":"1","GITHUB_WORKFLOW_REF":q.WORKFLOW_REF,
            "CONFIRMATION":q.CONFIRMATION,"GITHUB_JOB":job,"GITHUB_SHA":SHA,"APPROVED_REVISION":SHA,
            "GITHUB_RUN_ID":"123456789"}

class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.bench=q.load_benchmark()
    def cohort(self,root):
        for i in range(4):q.worker(self.bench,CONTEXT,i,root/f"snapshot-worker-{i}")
    def test_exact_context(self):
        for job in ("worker","gate"):
            self.assertEqual(q.validated_context(env(job),SHA,job),CONTEXT)
    def test_context_denials(self):
        for k in env():
            with self.subTest(key=k):
                e=env();del e[k]
                with self.assertRaises(ValueError):q.validated_context(e,SHA,"worker")
        for k,v in (("GITHUB_RUN_ATTEMPT","2"),("GITHUB_ACTOR","other"),("APPROVED_REVISION","2"*40),
                    ("GITHUB_RUN_ID","0"),("GITHUB_REF","refs/heads/other"),("GITHUB_JOB","gate")):
            e=env();e[k]=v
            with self.assertRaises(ValueError):q.validated_context(e,SHA,"worker")
        with self.assertRaises(ValueError):q.validated_context(env(),"2"*40,"worker")
    def test_four_cross_job_payloads_and_existing_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.cohort(root);r=q.gate(self.bench,CONTEXT,root)
            self.assertEqual(r["status"],"HOLD_NODE24_SYNTHETIC_ARTIFACT_PASS")
            self.assertEqual(r["synthetic_artifacts"],4)
            self.assertEqual(r["synthetic_test_occurrences"],5)
            self.assertEqual(r["actual_tests_executed"],0)
            for k in q.DENIALS:self.assertIs(r[k],False)
            for name,digest in r["payload_sha256"].items():
                self.assertEqual(digest,hashlib.sha256((root/name/"shard.json").read_bytes()).hexdigest())
    def test_missing_extra_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.cohort(root);p=root/"snapshot-worker-3"
            p.rename(root/"snapshot-worker-4")
            with self.assertRaises(ValueError):q.gate(self.bench,CONTEXT,root)
            p=(root/"snapshot-worker-4");p.rename(root/"snapshot-worker-3")
            (root/"extra").mkdir()
            with self.assertRaises(ValueError):q.gate(self.bench,CONTEXT,root)
    def test_tamper_swapped_revision_and_oversize_payload(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.cohort(root);p=root/"snapshot-worker-0/shard.json";old=p.read_bytes()
            for bad in (old+b" ",(root/"snapshot-worker-1/shard.json").read_bytes(),b"x"*(q.MAX_PAYLOAD+1)):
                p.write_bytes(bad)
                with self.assertRaises(ValueError):q.gate(self.bench,CONTEXT,root)
            p.write_bytes(old)
            with self.assertRaises(ValueError):q.gate(self.bench,{**CONTEXT,"run_id":"123456788"},root)
            with self.assertRaises(ValueError):q.gate(self.bench,{**CONTEXT,"revision":"2"*40},root)
    def test_extra_member_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.cohort(root);p=root/"snapshot-worker-0";(p/"unexpected").write_text("extra")
            with self.assertRaises(ValueError):q.gate(self.bench,CONTEXT,root)
            (p/"unexpected").unlink()
            (p/"shard.json").unlink();(p/"shard.json").symlink_to(root/"snapshot-worker-1/shard.json")
            with self.assertRaises(ValueError):q.gate(self.bench,CONTEXT,root)
    def test_invalid_index_and_existing_destination(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i in (-1,4,True):
                with self.assertRaises(ValueError):q.fixture(self.bench,CONTEXT,i)
            q.worker(self.bench,CONTEXT,0,root/"existing")
            with self.assertRaises(ValueError):q.worker(self.bench,CONTEXT,0,root/"existing")
    def test_benchmark_source_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"scripts").mkdir();p=root/"scripts/ci_snapshot_benchmark.py";p.write_text("raise RuntimeError('not executed')")
            with self.assertRaises(ValueError):q.load_benchmark(root)
    def test_retired_yaml_actions_pins_no_provider_calls(self):
        path=ROOT/".github/ci/snapshot-node24-synthetic-qualification-retired.yml"
        self.assertFalse((ROOT/".github/workflows/snapshot-node24-synthetic-qualification.yml").exists())
        self.assertFalse((ROOT/".github/ci/snapshot-node24-synthetic-qualification.yml").exists())
        self.assertEqual(q.WORKFLOW_REF,q.REPO+"/.github/workflows/snapshot-node24-synthetic-qualification.yml@refs/heads/main")
        s=path.read_text();y=yaml.load(s,Loader=yaml.BaseLoader)
        self.assertEqual(set(y["on"]),{"workflow_dispatch"});self.assertEqual(y["permissions"],{"contents":"read"})
        self.assertEqual(set(y["jobs"]),{"worker","gate"})
        self.assertEqual(y["jobs"]["worker"]["strategy"]["matrix"]["index"],["0","1","2","3"])
        self.assertEqual(y["jobs"]["gate"]["needs"],"worker")
        self.assertEqual({j["timeout-minutes"] for j in y["jobs"].values()},{"5"})
        uses={s["uses"] for j in y["jobs"].values() for s in j["steps"] if "uses" in s}
        source=(ROOT/".github/ci/snapshot-node24-parity/candidate.yml").read_text()
        self.assertEqual(uses,set(re.findall(r"^\s*- uses: (\S+)$",source,re.M)))
        self.assertNotIn("pip install",s);self.assertNotIn("curl ",s)
        expected={rel:hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() for rel in
                  ("scripts/ci_snapshot_benchmark.py","scripts/ci_snapshot_node24_qualification.py",".github/ci/snapshot-node24-parity/candidate.yml")}
        for j in y["jobs"].values():
            self.assertIn("github.run_attempt == 1",j["if"])
            step=next(k for k in j["steps"] if k.get("name")=="Verify reviewed input bytes before execution")
            self.assertEqual(dict((p,h) for h,p in re.findall(r"^([a-f0-9]{64})  (\S+)$",step["run"],re.M)),expected)
            co=next(k for k in j["steps"] if k.get("uses","").startswith("actions/checkout@"))
            self.assertEqual(co["with"]["persist-credentials"],"false")
            self.assertEqual(set(co["with"]["sparse-checkout"].splitlines()),{"/"+k for k in expected})
            for k in j["steps"]:
                if "run" in k:subprocess.run(["bash","-n"],input=k["run"],text=True,check=True)
        dl=next(k for k in y["jobs"]["gate"]["steps"] if k.get("uses","").startswith("actions/download-artifact@"))
        self.assertEqual(dl["with"]["pattern"],"snapshot-worker-*")
        self.assertNotIn("merge-multiple",dl["with"])

    def test_retirement_preserves_executed_workflow_bytes(self):
        path=ROOT/".github/ci/snapshot-node24-synthetic-qualification-retired.yml"
        b=path.read_bytes()
        self.assertEqual(hashlib.sha256(b).hexdigest(),"85847050a3a225b825570db81f1970a07d679fcafef44bccb8309d4c84c8fb2e")
        active='# MANUAL SYNTHETIC QUALIFICATION ONLY — separate owner approval for one dispatch.'.encode()
        self.assertTrue(b.startswith(active+b"\n"))
        restored=b.replace(active,'# INERT CANDIDATE. Move to .github/workflows only by separate owner approval.'.encode(),1)
        self.assertEqual(hashlib.sha256(restored).hexdigest(),"788a0bd517dff19b7f25219dcedc07ba603218bd8017b11a5c81c50e7f595008")

    def test_recorded_hosted_receipt_replays_exact_synthetic_cohort(self):
        evidence=json.loads((ROOT/".github/ci/snapshot-node24-qualification/hosted-evidence-51818274592.json").read_text())
        context={"repository":q.REPO,"revision":"379a1e39110fafece4aed03d0b206e2237f78aa5","run_id":"51818274592","run_attempt":1}
        self.assertEqual(evidence["run"]["id"],51818274592)
        self.assertEqual(evidence["run"]["revision"],context["revision"])
        self.assertEqual(evidence["run"]["conclusion"],"success")
        self.assertEqual({j["name"] for j in evidence["jobs"]},{"worker (0)","worker (1)","worker (2)","worker (3)","gate"})
        self.assertTrue(all(j["conclusion"]=="success" for j in evidence["jobs"]))
        self.assertEqual(len(evidence["artifacts"]),5)
        self.assertEqual({a["name"] for a in evidence["artifacts"]},{f"snapshot-worker-{i}" for i in range(4)}|{"snapshot-node24-qualification-HOLD-51818274592"})
        self.assertTrue(all(re.fullmatch(r"[a-f0-9]{64}",a["zip_sha256"]) for a in evidence["artifacts"]))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for i in range(4):q.worker(self.bench,context,i,root/f"snapshot-worker-{i}")
            self.assertEqual(q.gate(self.bench,context,root),evidence["receipt"])
