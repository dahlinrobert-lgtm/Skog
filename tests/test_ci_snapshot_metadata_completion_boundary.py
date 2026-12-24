import json
import unittest
from unittest.mock import patch
from scripts import ci_snapshot_metadata_completion_boundary as boundary
from scripts import ci_snapshot_metadata_continuation as cont
from scripts import ci_snapshot_metadata_observation as obs
from test_ci_snapshot_metadata_continuation import mock_receipt, fixture_responses, LEDGER
import test_ci_snapshot_metadata_continuation as fixture_tests
from test_ci_snapshot_metadata_observation import ROWS

# Import the synthetic archive helper without adding its test class to discovery.
URL = "https://pypi.org/simple/attrs/"

class Clock:
    def __init__(self):
        self.now=0
    def __call__(self):
        return self.now

class Response(cont._FixtureResponse):
    def __init__(self,body=b"x",length=None,action=None,close_action=None):
        super().__init__(URL,body,200,"application/vnd.pypi.simple.v1+json","identity",None)
        if length is not None:self.headers["Content-Length"]=str(length)
        self.action=action
        self.close_action=close_action
        self.reads=[]
    def read(self,n):
        self.reads.append(n)
        if self.action:return self.action(self,n)
        return super().read(n)
    def __exit__(self,*exc):
        super().__exit__(*exc)
        if self.close_action:self.close_action()

class Opener:
    def __init__(self,res,action=None):
        self.response=res
        self.action=action
        self.calls=[]
    def open(self,request,timeout):
        self.calls.append((request,timeout))
        if self.action:self.action()
        return self.response

class BoundaryTests(unittest.TestCase):
    def build(self,response,clock=None,action=None):
        clock=clock or Clock()
        opener=Opener(response,action)
        b=boundary._CompletionBoundary(ROWS[1:],mock_receipt(),opener,clock)
        return b,opener,clock
    def request(self,b):
        return b("GET",URL,None,obs.MAX_INDEX)
    def test_exact_package_scope_and_order(self):
        for method,url,body,limit in (
            ("POST",obs.OSV,b"{}",obs.MAX_OSV),
            ("GET","https://pypi.org/simple/affine/",None,obs.MAX_INDEX),
            ("GET","https://pypi.org/simple/azure-core/",None,obs.MAX_INDEX),
            ("GET",URL,b"unexpected",obs.MAX_INDEX),
            ("GET",URL,None,obs.MAX_METADATA)):
            with self.subTest(method=method,url=url,limit=limit):
                b,o,_=self.build(Response())
                with self.assertRaises(ValueError):b(method,url,body,limit)
                self.assertEqual(len(o.calls),0)
                self.assertTrue(b.failed)
                self.assertEqual(b.failure_code,"request_scope_or_budget")
    def test_success_and_headers(self):
        res=Response(b"ok",length=2)
        b,o,_=self.build(res)
        self.assertEqual(self.request(b),b"ok")
        self.assertEqual(b.received,2)
        self.assertEqual(b.requests,1)
        self.assertEqual(b.position,1)
        req,timeout=o.calls[0]
        self.assertEqual(req.get_method(),"GET")
        self.assertEqual(req.get_header("Accept"),"application/vnd.pypi.simple.v1+json")
        self.assertEqual(req.get_header("Accept-encoding"),"identity")
        self.assertEqual(timeout,8)
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(len(o.calls),1)
    def test_rejects_wrong_sidecar_identity(self):
        b,o,_=self.build(Response())
        self.request(b)
        row=ROWS[2]
        url="https://files.pythonhosted.org/packages/aa/bb/"+("c"*60)+"/"+row["observed_wheel_filename"]+".metadata"
        with self.assertRaises(ValueError):b("GET",url,None,obs.MAX_METADATA)
        self.assertEqual(len(o.calls),1)
    def test_deadline_before_open(self):
        b,o,c=self.build(Response())
        c.now=obs.MAX_SECONDS
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(b.requests,0)
        self.assertEqual(b.failure_code,"deadline_before_open")
    def test_deadline_after_open(self):
        c=Clock()
        res=Response()
        b,o,_=self.build(res,c,lambda:setattr(c,"now",obs.MAX_SECONDS))
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(b.requests,1)
        self.assertEqual(res.reads,[])
        self.assertEqual(b.failure_code,"deadline_after_open")
    def test_deadline_after_read_counts_rejected_bytes(self):
        c=Clock()
        def late(res,n):
            c.now=obs.MAX_SECONDS
            return b"abc"
        b,o,_=self.build(Response(action=late),c)
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(b.received,3)
        self.assertEqual(b.failure_code,"deadline_after_read")
        self.assertEqual(b.position,0)
    def test_deadline_after_close(self):
        c=Clock()
        b,o,_=self.build(Response(close_action=lambda:setattr(c,"now",obs.MAX_SECONDS)),c)
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(b.received,1)
        self.assertEqual(b.failure_code,"deadline_after_close")
    def test_failed_partial_read_reservation_and_latch(self):
        def read(res,n):
            if len(res.reads)==1:return b"abc"
            raise OSError("raw private-shaped error")
        res=Response(action=read);b,o,_=self.build(res)
        with self.assertRaisesRegex(ValueError,"completion boundary refused"):self.request(b)
        self.assertEqual(b.received,3)
        self.assertEqual(b.failed_read_reserve,res.reads[-1])
        self.assertEqual(b.accounted,b.initial_total+3+res.reads[-1])
        self.assertEqual(b.failure_code,"body_read")
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(len(o.calls),1)
        self.assertEqual(b.failure_code,"body_read")
    def test_no_overflow_sentinel_combined_budget(self):
        res=Response(b"abc");b,o,_=self.build(res)
        with patch.object(obs,"MAX_TOTAL",b.initial_total+2):
            with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(res.reads,[2])
        self.assertEqual(b.received,2)
        self.assertEqual(b.failure_code,"body_budget")
    def test_no_overflow_sentinel_per_response_budget(self):
        res=Response(b"abc");b,o,_=self.build(res)
        with patch.object(obs,"MAX_INDEX",2):
            with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(res.reads,[2])
        self.assertEqual(b.received,2)
    def test_overlong_read_refuses_and_counts(self):
        res=Response(action=lambda res,n:b"x"*(n+1));b,o,_=self.build(res)
        with patch.object(obs,"MAX_TOTAL",b.initial_total+2):
            with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(b.received,3)
        self.assertEqual(b.failure_code,"read_cap_contract")
    def test_header_denials_before_body(self):
        for field,value in (("Content-Encoding","gzip"),("Content-Type","text/html"),("Content-Length","9a"),("Content-Length","999999999")):
            with self.subTest(field=field,value=value):
                res=Response()
                if field in res.headers:del res.headers[field]
                res.headers[field]=value
                b,o,_=self.build(res)
                with self.assertRaises(ValueError):self.request(b)
                self.assertEqual(res.reads,[])
                self.assertEqual(b.failure_code,"response_headers")
        res=Response(length=1);res.headers["Content-Length"]="1"
        b,o,_=self.build(res)
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(res.reads,[])
    def test_declared_length_mismatch_counted(self):
        res=Response(b"abc",length=2);b,o,_=self.build(res)
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(b.received,3)
        self.assertEqual(b.failure_code,"content_length_mismatch")
    def test_final_url_and_status_refused(self):
        for status,url in ((302,URL),(200,"https://invalid.example/")):
            res=Response();res.status=status;res.final_url=url
            b,o,_=self.build(res)
            with self.assertRaises(ValueError):self.request(b)
            self.assertEqual(res.reads,[])
    def test_maximum_request_budget_before_open(self):
        b,o,_=self.build(Response());b.requests=78
        with self.assertRaises(ValueError):self.request(b)
        self.assertEqual(o.calls,[])
    def test_complete_replay_exact_39_no_network(self):
        case=fixture_tests.ContinuationTests();case.setUp()
        try:
            with case.pin_fixture(),patch.object(obs.urllib.request,"build_opener",side_effect=AssertionError("network")),patch.object(obs.urllib.request,"urlopen",side_effect=AssertionError("network")):
                r=boundary.rehearse(LEDGER,case.archive,fixture_responses())
            self.assertEqual(r["status"],"HOLD_SYNTHETIC_BOUNDARY")
            self.assertEqual(r["new_request_count"],78)
            self.assertEqual(r["combined_request_count"],83)
            self.assertEqual(len(r["synthetic_packages"]),39)
            self.assertEqual(r["new_delivered_body_bytes"],sum(len(x["body"]) for x in fixture_responses().values()))
            self.assertFalse(r["wire_bytes_verified"])
            self.assertFalse(r["blocking_io_deadline_verified"])
            for k in cont.DENIALS:self.assertIs(r[k],False)
        finally:case.doCleanups()
    def test_partial_replay_uses_sanitized_boundary_code(self):
        case=fixture_tests.ContinuationTests();case.setUp()
        try:
            data=fixture_responses()
            data["https://pypi.org/simple/azure-core/"]["final_url"]="https://invalid.example/private"
            with case.pin_fixture():r=boundary.rehearse(LEDGER,case.archive,data)
            self.assertEqual(r["new_request_count"],3)
            self.assertEqual(len(r["synthetic_packages"]),1)
            self.assertEqual(r["failure_at"]["boundary_code"],"response_headers")
            self.assertNotIn("invalid.example",json.dumps(r))
        finally:case.doCleanups()
# Avoid exposing imported unittest.TestCase class under a module-level alias.
