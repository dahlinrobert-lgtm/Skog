"""Local offline comparison only; never execute GitHub Actions or install."""
import copy
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
import unittest
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
sys.path[:0]=[str(REPO),str(REPO/"tests")]
TAGS={"checkout":"v4","setup-python":"v5","upload-artifact":"v4","download-artifact":"v4"}
COUNTS={"checkout":4,"setup-python":4,"upload-artifact":2,"download-artifact":1}

class StrictLoader(yaml.BaseLoader):
    pass
def mapping(loader,node):
    result={}
    for k,v in node.value:
        key=loader.construct_object(k)
        if key in result: raise ValueError("duplicate YAML key")
        result[key]=loader.construct_object(v)
    return result
StrictLoader.add_constructor("tag:yaml.org,2002:map",mapping)
def parsed(text):
    return yaml.load(text,Loader=StrictLoader)
def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
def pins():
    return {n:json.loads((ROOT/"manifests"/(n+"-pins.json")).read_text()) for n in TAGS}
def expected_text(baseline,values):
    result=baseline
    for name,p in values.items():
        pattern=r"(?m)^([ \t]*- uses: )"+re.escape(p["repo"]+"@"+TAGS[name])+r"$"
        result,n=re.subn(pattern,lambda m:m.group(1)+p["repo"]+"@"+p["next"],result)
        if n!=COUNTS[name]:raise ValueError("action occurrence count mismatch")
    return result
def validate(baseline,candidate,values):
    if candidate!=expected_text(baseline,values):raise ValueError("non-action text drift or pin mismatch")
    old,new=parsed(baseline),parsed(candidate)
    normalized=copy.deepcopy(new)
    for job in normalized["jobs"].values():
        for step in job["steps"]:
            if "uses" in step:
                name,sha=step["uses"].rsplit("@",1)
                item=next((k for k,p in values.items() if p["repo"]==name and p["next"]==sha),None)
                if item is None:raise ValueError("unapproved action")
                step["uses"]=name+"@"+TAGS[item]
    if old!=normalized:raise ValueError("semantic workflow drift")
    return new

class Node24ParityTests(unittest.TestCase):
    def setUp(self):
        self.old=(ROOT/"baseline.yml").read_text()
        self.new=(ROOT/"candidate.yml").read_text()
        self.values=pins()
    def test_reviewed_baseline_and_exact_promoted_candidate(self):
        self.assertEqual(blob(self.old.encode()),"91b7e85572fd036599acdad845add5e696461191")
        validate(self.old,self.new,self.values)
        self.assertEqual(blob(self.new.encode()),"0f19ccacf1db627df7ad634a69946dce7ab3dbe2")
        self.assertEqual((REPO/".github/workflows/snapshot-store-tests.yml").read_bytes(),(ROOT/"candidate.yml").read_bytes())
    def test_fixed_job_graph_routes_permissions_and_count(self):
        job=validate(self.old,self.new,self.values)
        self.assertEqual(set(job["on"]),{"pull_request","push"})
        self.assertEqual(job["permissions"],{"contents":"read"})
        self.assertEqual(set(job["jobs"]),{"snapshot_route","snapshot_serial","snapshot_workers","test"})
        self.assertEqual(job["jobs"]["snapshot_workers"]["strategy"]["matrix"]["index"],["0","1","2","3"])
        self.assertEqual(job["jobs"]["test"]["needs"],["snapshot_route","snapshot_serial","snapshot_workers"])
        for j in job["jobs"].values():
            for s in j["steps"]:
                if s.get("uses","").startswith("actions/checkout@"):
                    self.assertEqual(s["with"]["persist-credentials"],"false")
    def test_refuse_mutations(self):
        for old,new in (("contents: read","contents: write"),("index: [0, 1, 2, 3]","index: [0, 1]"),
                        ("persist-credentials: false","persist-credentials: true"),("retention-days: 7","retention-days: 30"),
                        ("snapshot-worker-*","snapshot-*"),("if-no-files-found: error","if-no-files-found: warn"),
                        ("python-version: \"3.12\"","python-version: \"3.13\""),("if: always()","if: success()"),
                        ("--count 4","--count 2"),("timeout-minutes: 15","timeout-minutes: 60"),
                        ("promotion-reports/snapshot-worker-*/shard.json","promotion-reports/shard.json"),
                        (self.values["checkout"]["next"],self.values["checkout"]["rejected"]),
                        ("  pull_request:","  pull_request_target:"),("pattern: snapshot-worker-*","pattern: snapshot-worker-*\n          merge-multiple: true")):
            with self.subTest(old=old):
                changed=self.new.replace(old,new,1);self.assertNotEqual(changed,self.new)
                with self.assertRaises(ValueError):validate(self.old,changed,self.values)
    def test_manifests_pin_runtime_and_inputs(self):
        workflow=validate(self.old,self.new,self.values)
        for name,p in self.values.items():
            a=(ROOT/"manifests"/(name+"-old.yml")).read_bytes();b=(ROOT/"manifests"/(name+"-candidate.yml")).read_bytes()
            self.assertEqual(blob(a),p["old_blob"]);self.assertEqual(blob(b),p["candidate_blob"])
            old,new=parsed(a),parsed(b)
            self.assertEqual(old["runs"]["using"],"node20");self.assertEqual(new["runs"]["using"],"node24")
            self.assertEqual(set(old.get("outputs",{})),set(new.get("outputs",{})))
            oi,ni=old["inputs"],new["inputs"]
            self.assertFalse(set(oi)-set(ni))
            for key in oi:
                self.assertEqual({k:oi[key].get(k) for k in ("required","default")},{k:ni[key].get(k) for k in ("required","default")},(name,key))
            for j in workflow["jobs"].values():
                for step in j["steps"]:
                    if step.get("uses","").startswith(p["repo"]+"@"):
                        given=set(step.get("with",{}))
                        self.assertTrue(given<=set(ni))
                        # Required inputs without defaults must be explicitly present.
                        self.assertFalse({k for k,v in ni.items() if v.get("required")=="true" and v.get("default") is None}-given)
    def test_preserve_checkout_guard_and_reject_initial_candidate(self):
        old=parsed((ROOT/"manifests/checkout-old.yml").read_text())
        good=parsed((ROOT/"manifests/checkout-candidate.yml").read_text())
        bad=parsed((ROOT/"manifests/checkout-v5.0.0-rejected.yml").read_text())
        self.assertEqual(blob((ROOT/"manifests/checkout-v5.0.0-rejected.yml").read_bytes()),self.values["checkout"]["rejected_blob"])
        self.assertNotIn("allow-unsafe-pr-checkout",bad["inputs"])
        self.assertEqual(old["inputs"]["allow-unsafe-pr-checkout"]["default"],"false")
        self.assertEqual(good["inputs"]["allow-unsafe-pr-checkout"]["default"],"false")
    def test_artifact_layout_contract(self):
        down=parsed((ROOT/"manifests/download-artifact-candidate.yml").read_text())
        up=parsed((ROOT/"manifests/upload-artifact-candidate.yml").read_text())
        self.assertEqual(down["inputs"]["merge-multiple"]["default"],"false")
        self.assertEqual(up["inputs"]["overwrite"]["default"],"false")
        self.assertEqual(up["inputs"]["include-hidden-files"]["default"],"false")
        job=validate(self.old,self.new,self.values)["jobs"]["test"]
        fetch=next(s for s in job["steps"] if s.get("uses","").startswith("actions/download-artifact@"))
        self.assertEqual(fetch["with"]["pattern"],"snapshot-worker-*")
        self.assertEqual(fetch["with"]["path"],"${{ runner.temp }}/promotion-reports")
        self.assertNotIn("artifact-ids",fetch["with"])
        self.assertNotIn("merge-multiple",fetch["with"])
        self.assertIn("promotion-reports/snapshot-worker-*/shard.json",self.new)
    def test_all_shell_blocks_parse_without_execution(self):
        for job in validate(self.old,self.new,self.values)["jobs"].values():
            for step in job["steps"]:
                if "run" in step:subprocess.run(["bash","-n"],input=step["run"],text=True,check=True)
    def test_duplicate_keys_denied(self):
        with self.assertRaises(ValueError):parsed("a: b\na: c\n")


    def test_both_route_prerequisites_fail_closed(self):
        from scripts.ci_snapshot_candidate_mode import read_route,verify_mode
        self.assertEqual(read_route(REPO/".github/ci/snapshot-route.json"),"parallel")
        for mode,allowed in (("parallel",("skipped","success")),("serial",("success","skipped"))):
            for serial in ("success","skipped","failure","cancelled"):
                for workers in ("success","skipped","failure","cancelled"):
                    if (serial,workers)==allowed:
                        verify_mode(mode,serial,workers)
                    else:
                        with self.assertRaises(ValueError):verify_mode(mode,serial,workers)

    def test_simulated_zip_layout_complete_and_missing_worker(self):
        # This emulates the documented per-name archive extraction only.
        # It does NOT run the candidate upload/download JavaScript actions.
        from test_ci_snapshot_benchmark import BenchmarkTests
        f=BenchmarkTests();f.setUp()
        profile,reports=f.qualification_fixture(4)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            profile_path=root/"profile.json"
            profile_path.write_text(json.dumps(profile))
            promotion=root/"promotion-reports"
            promotion.mkdir()
            for report in reports:
                name=f"snapshot-worker-{report['index']}"
                archive=root/(name+".zip")
                with zipfile.ZipFile(archive,"w") as z:
                    z.writestr("shard.json",json.dumps(report))
                dest=promotion/name
                dest.mkdir()
                with zipfile.ZipFile(archive) as z:
                    self.assertEqual(z.namelist(),["shard.json"])
                    (dest/"shard.json").write_bytes(z.read("shard.json"))
            paths=sorted(promotion.glob("snapshot-worker-*/shard.json"))
            self.assertEqual(len(paths),4)
            out=root/"qualification.json"
            prefix=[sys.executable,"-I",str(REPO/"scripts/ci_snapshot_benchmark.py"),"qualify",
                    "--profile",str(profile_path),"--revision","fixture","--count","4","--reports"]
            command=prefix+[str(x) for x in paths]+["--output",str(out)]
            subprocess.run(command,check=True,capture_output=True,text=True)
            self.assertTrue(json.loads(out.read_text())["complete"])
            out.unlink()
            paths[-1].unlink()
            bad=prefix+[str(x) for x in paths[:-1]]+["--output",str(out)]
            self.assertNotEqual(subprocess.run(bad,capture_output=True,text=True).returncode,0)
            self.assertFalse(out.exists())
