import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import ci_snapshot_metadata_observation as obs

ROOT=Path(__file__).resolve().parents[1]
ROWS=obs.load_ledger(ROOT/".github/ci/snapshot-metadata-observation-ledger.json")
def fixtures(row):
    md=(f"Metadata-Version: 2.4\nName: {row['distribution']}\nVersion: {row['version']}\n"
        'Requires-Python: >=3.12\nRequires-Dist: fixture-dep>=1; python_version >= "3.12"\nProvides-Extra: test\n\n').encode()
    file={"filename":row["observed_wheel_filename"],"url":"https://files.pythonhosted.org/packages/aa/bb/"+("c"*60)+"/"+row["observed_wheel_filename"],
          "hashes":{"sha256":row["pypi_published_sha256"] or "a"*64},"core-metadata":{"sha256":obs.sha(md)},"yanked":False}
    return {"name":row["distribution"],"files":[file]},md
def encode(x):return json.dumps(x).encode()
class MetadataObservationTests(unittest.TestCase):
    def test_pinned_input_and_modified_denial(self):
        self.assertEqual(len(ROWS),40)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger";p.write_bytes((ROOT/".github/ci/snapshot-metadata-observation-ledger.json").read_bytes()+b" ")
            with self.assertRaises(ValueError):obs.load_ledger(p)
    def test_exact_package_metadata_no_wheel_fetch(self):
        row=ROWS[0];index,md=fixtures(row);calls=[]
        def fetch(method,url,body,limit):
            calls.append(url);return encode(index) if "pypi.org/simple/" in url else md
        r=obs.package_observation(row,fetch)
        self.assertEqual(len(calls),2);self.assertTrue(calls[1].endswith(".whl.metadata"))
        self.assertFalse(r["artifact_bytes_verified"])
        self.assertEqual(len(r["metadata"]["requires_dist"]),1)
    def test_rpds_distinct_source_no_assumed_equivalence(self):
        row=next(r for r in ROWS if r["pypi_published_sha256"] is None);index,md=fixtures(row)
        r=obs.package_observation(row,lambda m,u,b,l:encode(index) if "pypi.org/simple/" in u else md)
        self.assertFalse(r["upstream_published_sha256_matches"])
    def test_yanked_hash_mismatch_duplicate_no_metadata(self):
        row=ROWS[0]
        for kind in ("yanked","hash","duplicate","no_hash","alias_conflict"):
            i,md=fixtures(row);f=i["files"][0]
            if kind=="yanked":f["yanked"]="reason"
            if kind=="hash":f["hashes"]["sha256"]="f"*64
            if kind=="duplicate":i["files"].append(dict(f))
            if kind=="no_hash":f["core-metadata"]=True
            if kind=="alias_conflict":f["dist-info-metadata"]=False
            with self.assertRaises(ValueError):obs.package_observation(row,lambda *a:encode(i))
    def test_metadata_bytes_and_identity(self):
        row=ROWS[0];idx,md=fixtures(row)
        with self.assertRaises(ValueError):obs.core_fields(md+b"x",row,obs.sha(md))
        wrong=md.replace(b"Name: affine",b"Name: other")
        with self.assertRaises(ValueError):obs.core_fields(wrong,row,obs.sha(wrong))
    def test_network_allowlist(self):
        row=ROWS[0];i,_=fixtures(row);wheel=i["files"][0]["url"]
        self.assertTrue(obs.request_allowed("GET",wheel+".metadata",ROWS))
        self.assertFalse(obs.request_allowed("GET",wheel,ROWS))
        for url in (wheel.replace("files.pythonhosted.org","evil.example"),
                    wheel.replace("https://","http://"),wheel+"?token=x",wheel.replace("aa/bb","../bb"),
                    wheel.replace("files.pythonhosted.org","user@files.pythonhosted.org")):
            with self.assertRaises(ValueError):obs.metadata_url(url,row["observed_wheel_filename"])
        self.assertFalse(obs.request_allowed("POST","https://api.osv.dev/v1/query",ROWS))
        self.assertTrue(obs.request_allowed("POST",obs.OSV,ROWS))
    def test_redirect_refusal(self):
        with self.assertRaises(ValueError):obs.NoRedirect().redirect_request(None,None,None,None,None)
    def test_cursor_order_and_bound(self):
        calls=[]
        def fetch(method,url,body,limit):
            q=json.loads(body)["queries"];calls.append(q)
            if len(calls)==1:return encode({"results":[{"next_page_token":"next"},{}]})
            return encode({"results":[{"vulns":[{"id":"PYSEC-2026-1","modified":"2026-01-01"}]}]})
        r=obs.osv_observation(ROWS[:2],fetch)
        self.assertEqual(len(calls[1]),1);self.assertEqual(calls[1][0]["page_token"],"next")
        self.assertEqual(r["results"][0]["advisory_ids"],{"PYSEC-2026-1":"2026-01-01"})
        self.assertTrue(all(x["complete"] for x in r["results"]))
        calls.clear()
        def endless(m,u,b,l):
            calls.append(1);return encode({"results":[{"next_page_token":str(len(calls))}]})
        r=obs.osv_observation(ROWS[:1],endless)
        self.assertEqual(len(calls),5);self.assertFalse(r["results"][0]["complete"])
    def test_osv_missing_results_duplicate_cursor(self):
        for result in ({"results":[]},{"results":[{"next_page_token":"same"}]}):
            with self.assertRaises(ValueError):obs.osv_observation(ROWS[:1],lambda *a:encode(result))
    def test_full_fixture_40_metadata_plus_osv_no_promotion(self):
        by_url={}
        for r in ROWS:
            i,m=fixtures(r);by_url[f"https://pypi.org/simple/{r['distribution']}/"]=encode(i)
            by_url[i["files"][0]["url"]+".metadata"]=m
        calls=[]
        def fetch(method,url,body,limit):
            calls.append(url)
            self.assertTrue(obs.request_allowed(method,url,ROWS))
            return encode({"results":[{} for _ in ROWS]}) if method=="POST" else by_url[url]
        result=obs.observe(ROWS,fetch)
        self.assertEqual(len(calls),81);self.assertEqual(len(result["packages"]),40)
        self.assertFalse(result["security_review_complete"]);self.assertFalse(result["installation_authorized"])
    def test_request_budget_fail_before_network(self):
        t=obs.Transport(ROWS);t.requests=obs.MAX_REQUESTS
        with patch.object(t.opener,"open") as opener:
            with self.assertRaises(ValueError):t("GET","https://pypi.org/simple/affine/",None,obs.MAX_INDEX)
            opener.assert_not_called()
    def test_cli_default_does_not_execute(self):
        r=subprocess.run([sys.executable,"-I",str(ROOT/"scripts/ci_snapshot_metadata_observation.py"),"--ledger","not-read"],capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)["status"],"HOLD_NOT_EXECUTED")
    def test_partial_receipt_stops_after_first_failed_package(self):
        i,m=fixtures(ROWS[0]);calls=[]
        def fetch(method,url,body,limit):
            calls.append(url)
            if method=="POST":return encode({"results":[{} for _ in ROWS]})
            if len(calls)==2:return encode(i)
            if len(calls)==3:return m
            raise ValueError("synthetic transport failure")
        r=obs.observe(ROWS,fetch)
        self.assertEqual(len(calls),4);self.assertEqual(len(r["packages"]),1)
        self.assertEqual(r["status"],"HOLD_PARTIAL_OR_FAILED")
        self.assertEqual(r["failure_at"]["source"],ROWS[1]["distribution"])
        self.assertTrue(all(x["complete"] for x in r["osv"]["results"]))
        self.assertFalse(r["security_review_complete"])
