import io
import os
import ssl
import unittest
from email.message import Message
from urllib import request
from urllib.response import addinfourl
from unittest.mock import patch

from scripts import ci_snapshot_metadata_network_contract as net
from scripts import ci_snapshot_metadata_observation as obs
from test_ci_snapshot_metadata_continuation import LEDGER, mock_receipt, fixture_responses
from scripts import ci_snapshot_metadata_completion_boundary as boundary
import time
from test_ci_snapshot_metadata_observation import ROWS

URL="https://pypi.org/simple/attrs/"
UA="Skogssikt-CI-metadata-completion-candidate/1"
def req(url=URL,headers=None,method="GET",data=None):
    h={"User-Agent":UA,"Accept-Encoding":"identity"}
    if url.startswith("https://pypi.org/"):h["Accept"]="application/vnd.pypi.simple.v1+json"
    h.update(headers or {})
    return request.Request(url,headers=h,method=method,data=data)
def fixture_response(url,code=200,location=None):
    h=Message()
    h["Content-Type"]="application/vnd.pypi.simple.v1+json"
    if location is not None:h["Location"]=location
    response=addinfourl(io.BytesIO(b"fixture"),h,url,code)
    response.msg="synthetic"
    return response

class NetworkContractTests(unittest.TestCase):
    def make(self):
        with patch.dict(os.environ,{},clear=True):return net._DirectHTTPSOpener(LEDGER)
    def test_tls_and_handler_inventory(self):
        with patch.dict(os.environ,{"HTTPS_PROXY":"http://invalid.example:80","ALL_PROXY":"http://invalid.example:80"},clear=True):
            o=net._DirectHTTPSOpener(LEDGER)
        self.assertTrue(o.context.check_hostname)
        self.assertEqual(o.context.verify_mode,ssl.CERT_REQUIRED)
        self.assertEqual(o.context.minimum_version,ssl.TLSVersion.TLSv1_2)
        self.assertEqual({type(h).__name__ for h in o.director.handlers},
                         {"HTTPSHandler","_NoRedirect","HTTPDefaultErrorHandler","HTTPErrorProcessor","UnknownHandler"})
        self.assertFalse(any(isinstance(h,request.ProxyHandler) for h in o.director.handlers))
    def test_ambient_tls_overrides_denied(self):
        for k in ("SSLKEYLOGFILE","SSL_CERT_FILE","SSL_CERT_DIR"):
            with self.subTest(k=k),patch.dict(os.environ,{k:"not-accessed"},clear=True),patch.object(ssl,"create_default_context") as ctx:
                with self.assertRaises(ValueError):net._DirectHTTPSOpener(LEDGER)
                ctx.assert_not_called()
    def test_synthetic_https_dispatch_rebuilds_request(self):
        o=self.make();r=req();r.host="invalid.example";r.selector="/unexpected"
        def fake(handler,r):
            self.assertEqual(r.full_url,URL)
            self.assertEqual(r.host,"pypi.org")
            self.assertEqual(r.selector,"/simple/attrs/")
            self.assertEqual(r.get_method(),"GET")
            self.assertIsNone(r.data)
            self.assertIsNone(r.get_header("Authorization"))
            return fixture_response(URL)
        with patch.object(request.HTTPSHandler,"https_open",autospec=True,side_effect=fake) as dispatch:
            with o.open(r,1) as response:self.assertEqual(response.read(),b"fixture")
        self.assertEqual(dispatch.call_count,1)
    def test_redirect_denied_before_follow_for_each_status(self):
        for code in (301,302,303,307,308):
            with self.subTest(code=code):
                for location in ("https://pypi.org/simple/azure-core/","https://invalid.example/"):
                    o=self.make();r=fixture_response(URL,code,location)
                    with patch.object(request.HTTPSHandler,"https_open",return_value=r) as dispatch:
                        with self.assertRaises(ValueError):o.open(req(),1)
                        self.assertEqual(dispatch.call_count,1)
                        self.assertTrue(r.closed)
                        with self.assertRaises(ValueError):o.open(req(),1)
                        self.assertEqual(dispatch.call_count,1)
    def test_status_errors_close_and_latch(self):
        for code in (401,403,429,500):
            o=self.make();r=fixture_response(URL,code)
            with patch.object(request.HTTPSHandler,"https_open",return_value=r) as dispatch:
                with self.assertRaisesRegex(ValueError,"HTTP response refused"):o.open(req(),1)
                self.assertTrue(r.closed)
                with self.assertRaises(ValueError):o.open(req(),1)
                self.assertEqual(dispatch.call_count,1)
    def test_forbidden_urls_denied_before_dispatch(self):
        for url in (obs.OSV,"https://pypi.org/simple/affine/","https://evil.example/","http://pypi.org/simple/attrs/",
                    "file:///etc/hosts","https://user@pypi.org/simple/attrs/","https://pypi.org/simple/attrs/?x=1"):
            with self.subTest(url=url):
                o=self.make()
                with patch.object(request.HTTPSHandler,"https_open") as dispatch:
                    with self.assertRaises(ValueError):o.open(req(url),1)
                    dispatch.assert_not_called()
    def test_wheel_and_wrong_http_method_denied(self):
        row=ROWS[1];url="https://files.pythonhosted.org/packages/aa/bb/"+("c"*60)+"/"+row["observed_wheel_filename"]
        for r in (req(url),req(method="POST"),req(data=b"payload")):
            o=self.make()
            with patch.object(request.HTTPSHandler,"https_open") as dispatch:
                with self.assertRaises(ValueError):o.open(r,1)
                dispatch.assert_not_called()
    def test_sidecar_accepted_only_mocked(self):
        row=ROWS[1];url="https://files.pythonhosted.org/packages/aa/bb/"+("c"*60)+"/"+row["observed_wheel_filename"]+".metadata"
        o=self.make()
        with patch.object(request.HTTPSHandler,"https_open",return_value=fixture_response(url)) as dispatch:
            with o.open(req(url),1) as response:self.assertEqual(response.read(),b"fixture")
            self.assertEqual(dispatch.call_count,1)
    def test_sensitive_headers_and_invalid_timeout_denied(self):
        for h in ("Authorization","Cookie","Proxy-Authorization","Host","Range"):
            o=self.make()
            with patch.object(request.HTTPSHandler,"https_open") as dispatch:
                with self.assertRaises(ValueError):o.open(req(headers={h:"not-sent"}),1)
                dispatch.assert_not_called()
        for timeout in (0,-1,9,float("nan"),float("inf"),True):
            o=self.make()
            with patch.object(request.HTTPSHandler,"https_open") as dispatch:
                with self.assertRaises(ValueError):o.open(req(),timeout)
                dispatch.assert_not_called()
    def test_boundary_and_https_contract_full_synthetic_cohort(self):
        opener=self.make()
        data=fixture_responses()
        calls=[]
        def fake(handler,r):
            calls.append(r.full_url)
            fixture=data[r.full_url]
            h=Message()
            h["Content-Type"]="application/vnd.pypi.simple.v1+json" if r.full_url.startswith("https://pypi.org/") else "application/octet-stream"
            response=addinfourl(io.BytesIO(fixture["body"]),h,r.full_url,200)
            response.msg="synthetic"
            return response
        b=boundary._CompletionBoundary(ROWS[1:],mock_receipt(),opener,time.monotonic)
        with patch.object(request.HTTPSHandler,"https_open",autospec=True,side_effect=fake):
            packages=[obs.package_observation(row,b) for row in ROWS[1:]]
        self.assertEqual(len(packages),39)
        self.assertEqual(len(calls),78)
        self.assertEqual(b.received,sum(len(f["body"]) for f in data.values()))
        self.assertEqual(b.requests,78)
        self.assertEqual(b.position,78)
        self.assertFalse(b.failed)
        self.assertTrue(all(not p["artifact_bytes_verified"] for p in packages))

    @unittest.skipUnless(os.name=="posix","POSIX fixture only")
    def test_outer_deadline_terminates_and_reaps_blocked_child(self):
        r=net.rehearse_outer_deadline("blocked",0.5)
        self.assertEqual(r["status"],"HOLD_SYNTHETIC_DEADLINE")
        self.assertTrue(r["terminated_on_timeout"])
        self.assertTrue(r["child_reaped"])
        self.assertLess(r["returncode"],0)
        self.assertFalse(r["live_io_deadline_verified"])
        self.assertFalse(r["external_observation_authorized"])
    @unittest.skipUnless(os.name=="posix","POSIX fixture only")
    def test_outer_deadline_normal_and_nonzero_exit(self):
        for scenario,code in (("success",0),("failure",7)):
            r=net.rehearse_outer_deadline(scenario,3)
            self.assertEqual(r["status"],"HOLD_SYNTHETIC_EXIT")
            self.assertEqual(r["returncode"],code)
            self.assertTrue(r["child_reaped"])
            self.assertFalse(r["terminated_on_timeout"])
    @unittest.skipUnless(os.name=="posix","POSIX fixture only")
    def test_outer_deadline_rejects_nonfixture_before_spawn(self):
        for scenario,seconds in (("python",1),("blocked",0),("success",6),("success",float("nan")),("success",True)):
            with patch.object(net.subprocess,"Popen") as spawn:
                with self.assertRaises(ValueError):net.rehearse_outer_deadline(scenario,seconds)
                spawn.assert_not_called()
