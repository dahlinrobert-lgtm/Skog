import copy
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts import ci_snapshot_metadata_continuation as cont
from scripts import ci_snapshot_metadata_observation as obs
from test_ci_snapshot_metadata_observation import ROWS, ROOT, fixtures, encode

LEDGER=ROOT/".github/ci/snapshot-metadata-observation-ledger.json"

def mock_receipt():
    i,md=fixtures(ROWS[0])
    p=obs.package_observation(ROWS[0],lambda m,u,b,l:encode(i) if "pypi.org/simple/" in u else md)
    osv=obs.osv_observation(ROWS,lambda *a:encode({"results":[{} for _ in ROWS]}))
    return {"status":"HOLD_PARTIAL_OR_FAILED","failure_at":{"error":"ValueError","source":"attrs"},
            "request_count":5,"response_bytes":68526,"packages":[p],"osv":osv,
            **{k:False for k in cont.DENIALS}}

def fixture_responses():
    data={}
    for row in ROWS[1:]:
        i,md=fixtures(row)
        data[f"https://pypi.org/simple/{row['distribution']}/"]={"body":encode(i)}
        data[i["files"][0]["url"]+".metadata"]={"body":md}
    return data

class ContinuationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.archive=Path(self.temp.name)/"synthetic.zip"
        self.receipt=mock_receipt()

    def pin_fixture(self, receipt=None, filename=cont.RECEIPT_NAME, extra=False):
        raw=encode(self.receipt if receipt is None else receipt)
        with zipfile.ZipFile(self.archive,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr(filename,raw)
            if extra:z.writestr("extra.json",b"{}")
        a=self.archive.read_bytes()
        return patch.multiple(cont,ARCHIVE_SHA=obs.sha(a),ARCHIVE_SIZE=len(a),RECEIPT_SHA=obs.sha(raw))

    def test_exact_pins_required(self):
        with self.pin_fixture():
            data=self.archive.read_bytes()
        with self.assertRaises(ValueError):
            cont.rehearse(LEDGER,self.archive,{})
        with self.pin_fixture():
            b=self.archive.read_bytes()
            self.archive.write_bytes(b[:-1]+bytes([b[-1]^1]))
            with self.assertRaises(ValueError):cont.rehearse(LEDGER,self.archive,{})
        self.assertTrue(data)

    def test_receipt_digest_independent_of_archive(self):
        with self.pin_fixture():
            with patch.object(cont,"RECEIPT_SHA","0"*64):
                with self.assertRaises(ValueError):cont.rehearse(LEDGER,self.archive,{})

    def test_unexpected_archive_member_denied(self):
        for name,extra in (("../metadata-observation-HOLD.json",False),(cont.RECEIPT_NAME,True)):
            with self.subTest(name=name,extra=extra),self.pin_fixture(filename=name,extra=extra):
                with self.assertRaises(ValueError):cont.rehearse(LEDGER,self.archive,{})

    def test_semantic_custody_mismatch_denied(self):
        for key in ("failure","prefix","osv","query","flags","count"):
            with self.subTest(key=key):
                x=copy.deepcopy(self.receipt)
                if key=="failure":x["failure_at"]["source"]="other"
                if key=="prefix":x["packages"][0]["distribution"]="attrs"
                if key=="osv":x["osv"]["results"][1]["complete"]=False
                if key=="query":x["osv"]["pages"][0]["request_sha256"]="0"*64
                if key=="flags":x["security_review_complete"]=True
                if key=="count":x["request_count"]=6
                with self.pin_fixture(x):
                    with self.assertRaises(ValueError):cont.rehearse(LEDGER,self.archive,{})

    def test_ledger_modified_before_replay(self):
        p=Path(self.temp.name)/"ledger.json"
        p.write_bytes(LEDGER.read_bytes()+b" ")
        with self.pin_fixture():
            with self.assertRaises(ValueError):cont.rehearse(p,self.archive,{})

    def test_39_completed_use_real_validator_no_network(self):
        d=fixture_responses()
        with self.pin_fixture(),patch.object(obs.urllib.request,"build_opener",side_effect=AssertionError("real opener forbidden")),patch.object(obs.urllib.request,"urlopen",side_effect=AssertionError("network forbidden")):
            r=cont.rehearse(LEDGER,self.archive,d)
        self.assertEqual(r["status"],"HOLD_SYNTHETIC_COMPLETION")
        self.assertEqual([x["distribution"] for x in r["synthetic_packages"]],[x["distribution"] for x in ROWS[1:]])
        self.assertEqual(r["new_request_count"],78)
        self.assertEqual(r["combined_request_count"],83)
        self.assertEqual(r["new_response_bytes"],sum(len(x["body"]) for x in d.values()))
        self.assertEqual(r["combined_response_bytes"],68526+r["new_response_bytes"])
        self.assertEqual(r["budget_reserved_bytes"],obs.MAX_METADATA+2)
        self.assertEqual(r["budget_accounted_bytes"],r["combined_response_bytes"]+r["budget_reserved_bytes"])
        self.assertEqual(r["historical_packages"],self.receipt["packages"])
        self.assertEqual(r["historical_osv"],self.receipt["osv"])
        self.assertFalse(r["historical_osv_freshness_verified"])
        for k in cont.DENIALS:self.assertIs(r[k],False)

    def test_http_failure_classification_stops(self):
        url="https://pypi.org/simple/attrs/"
        for field,value in (("status",302),("content_type","text/html"),("encoding","gzip"),("final_url","https://invalid.example/private")):
            with self.subTest(field=field):
                d=fixture_responses()
                d[url][field]=value
                with self.pin_fixture():r=cont.rehearse(LEDGER,self.archive,d)
                self.assertEqual(r["failure_at"]["stage"],"index_request")
                self.assertEqual(r["new_request_count"],1)
                self.assertEqual(r["synthetic_packages"],[])
                self.assertNotIn("invalid.example",json.dumps(r))

    def test_sidecar_validation_failure_preserves_historical(self):
        for field,value in (("body",b"incorrect metadata"),("status",403),("content_type","text/html")):
            with self.subTest(field=field):
                d=fixture_responses()
                side=next(k for k in d if k.endswith("/"+ROWS[1]["observed_wheel_filename"]+".metadata"))
                d[side][field]=value
                with self.pin_fixture():r=cont.rehearse(LEDGER,self.archive,d)
                self.assertEqual(r["failure_at"]["stage"],"sidecar_digest" if field=="body" else "sidecar_request")
                self.assertEqual(r["new_request_count"],2)
                self.assertEqual(r["historical_packages"],self.receipt["packages"])

    def test_combined_response_cap(self):
        d=fixture_responses()
        with self.pin_fixture(),patch.object(obs,"MAX_TOTAL",68526+cont.HISTORICAL_UNCOUNTED_RESERVE+cont.NEW_OVERFLOW_SENTINEL_RESERVE+1):
            r=cont.rehearse(LEDGER,self.archive,d)
        self.assertEqual(r["failure_at"]["stage"],"index_request")
        self.assertEqual(r["new_request_count"],1)
        self.assertEqual(r["combined_response_bytes"],68526)

    def test_time_cap_before_request(self):
        with self.pin_fixture(),patch.object(obs,"MAX_SECONDS",0):
            r=cont.rehearse(LEDGER,self.archive,fixture_responses())
        self.assertEqual(r["failure_at"]["stage"],"index_request")
        self.assertEqual(r["new_request_count"],0)

    def test_request_scope_and_duplicate_refusal(self):
        d=fixture_responses()
        t=cont._ReplayTransport(ROWS[1:],self.receipt,d)
        for method,url,body,limit in (("POST",obs.OSV,b"{}",obs.MAX_OSV),
                                     ("GET","https://pypi.org/simple/affine/",None,obs.MAX_INDEX),
                                     ("GET","https://example.invalid/",None,obs.MAX_INDEX)):
            with self.assertRaises(ValueError):t(method,url,body,limit)
        self.assertEqual(t.requests,5)
        url="https://pypi.org/simple/attrs/"
        t("GET",url,None,obs.MAX_INDEX)
        with self.assertRaises(ValueError):t("GET",url,None,obs.MAX_INDEX)
        self.assertEqual(t.requests,6)
        self.assertEqual(t.opener.calls,[url])

    def test_request_cap_before_open(self):
        t=cont._ReplayTransport(ROWS[1:],self.receipt,fixture_responses())
        t.requests=t.initial_requests+78
        with self.assertRaises(ValueError):t("GET","https://pypi.org/simple/attrs/",None,obs.MAX_INDEX)
        self.assertEqual(t.opener.calls,[])

    def test_failure_after_new_prefix(self):
        d=fixture_responses()
        del d["https://pypi.org/simple/azure-core/"]
        with self.pin_fixture():r=cont.rehearse(LEDGER,self.archive,d)
        self.assertEqual([x["distribution"] for x in r["synthetic_packages"]],["attrs"])
        self.assertEqual(r["new_request_count"],3)
        self.assertEqual(r["failure_at"]["source"],"azure-core")
        self.assertEqual(r["status"],"HOLD_SYNTHETIC_PARTIAL_OR_FAILED")
