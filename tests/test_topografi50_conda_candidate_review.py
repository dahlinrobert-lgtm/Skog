import copy
import hashlib
import json
from pathlib import Path
import unittest
from scripts import topografi50_conda_candidate_review as m

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.rows=m.load_candidate()
        self.row=self.rows[0]
        self.record={"basename":self.row["subdir"]+"/"+self.row["url"].rsplit("/",1)[-1],
                     "sha256":self.row["sha256"],"size":self.row["size"],"labels":["main"],
                     "attrs":{"depends":self.row["depends"],"license":"BSD-3-Clause"}}
    def test_exact_frozen_manifest(self):
        self.assertEqual(len(self.rows),28)
        self.assertEqual(sum(r["size"] for r in self.rows),49737312)
        self.assertEqual(len(m.osv_queries(self.rows)),6)
    def test_identity(self):
        r=m.registry_record(self.row,{"distributions":[self.record]})
        self.assertTrue(r["registry_identity_match"])
        self.assertTrue(r["main_label_observed"])
        self.assertEqual(r["dependency_metadata"],"equal")
    def test_hash_size_and_duplicate_denied(self):
        for key,v in (("sha256","0"*64),("size",1)):
            d=copy.deepcopy(self.record);d[key]=v
            with self.assertRaises(ValueError): m.registry_record(self.row,{"distributions":[d]})
        with self.assertRaises(ValueError): m.registry_record(self.row,{"distributions":[self.record,self.record]})
    def test_metadata_difference_not_clearance(self):
        d=copy.deepcopy(self.record);d["attrs"]["depends"]=["unrelated"]
        d["attrs"]["license"]="https://example.org/secret?token=abc"
        d.pop("labels")
        r=m.registry_record(self.row,{"distributions":[d]})
        self.assertEqual(r["dependency_metadata"],"different")
        self.assertIsNone(r["registry_license_declared"])
        self.assertFalse(r["main_label_observed"])
    def test_osv_empty_and_findings(self):
        queries=m.osv_queries(self.rows)
        results=[{} for q in queries]
        results[0]={"vulns":[{"id":"GHSA-aaaa-bbbb-cccc"}]}
        r=m.osv_results(queries,{"results":results})
        self.assertEqual(r[0]["ids"],["GHSA-aaaa-bbbb-cccc"])
        self.assertEqual(r[1]["ids"],[])
    def test_osv_incomplete(self):
        q=m.osv_queries(self.rows)
        for response in ({"results":[{}]}, {"results":[{"next_page_token":"x"}]+[{}]*5}):
            with self.assertRaises(ValueError): m.osv_results(q,response)
    def test_failures_preserved_no_clearance(self):
        def fail(*args): raise OSError("private detail")
        r=m.review(self.rows,fail)
        self.assertEqual(r["registry_identity_matches"],0)
        self.assertFalse(r["pypi_osv_complete"])
        self.assertFalse(r["security_cleared"])
        self.assertNotIn("private detail",str(r))

    def test_observed_run_2_metadata_is_not_clearance(self):
        path=Path(__file__).resolve().parents[1]/"docs/evidence/topografi50-conda-candidate-review-run-50128531977.json"
        raw=path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"0a34edbba78ab807f354e0215d2cb3055b5d7c0a0a8f3e25c645784bcf573735")
        report=json.loads(raw)
        self.assertEqual(report["manifest_sha256"],m.MANIFEST_SHA)
        self.assertEqual(report["registry_identity_matches"],28)
        self.assertTrue(report["registry_identity_complete"])
        self.assertTrue(report["pypi_osv_complete"])
        self.assertEqual([r["name"] for r in report["registry_records"]],
                         [r["name"] for r in self.rows])
        for r in report["registry_records"]:
            self.assertTrue(r["registry_identity_match"])
            self.assertTrue(r["main_label_observed"])
            self.assertEqual(r["dependency_metadata"],"equal")
            self.assertTrue(r["registry_license_declared"])
        self.assertEqual([(r["name"],r["version"]) for r in report["pypi_osv_results"]],
                         [(q["package"]["name"],q["version"]) for q in m.osv_queries(self.rows)])
        self.assertTrue(all(r["ids"]==[] and r["ecosystem"]=="PyPI" for r in report["pypi_osv_results"]))
        for key in ("accepted_reference","bootstrap_cleared","conda_native_advisories_cleared",
                    "installed","license_review_complete","package_bytes_verified","security_cleared"):
            self.assertIs(report[key],False)
        expat=next(r for r in self.rows if r["name"]=="libexpat")
        self.assertEqual((expat["version"],expat["build"]),("2.11.0","h5461014_0"))
