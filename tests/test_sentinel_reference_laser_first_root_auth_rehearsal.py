import base64
import getpass
import json
import pickle
import ssl
import subprocess
import sys
import time
import unittest
import warnings
from unittest.mock import patch

from scripts import sentinel_reference_laser_first_root_auth_rehearsal as m
from scripts import sentinel_reference_laser_http_status_probe_candidate as probe


class Response:
    def __init__(self, numeric):
        self.status = numeric

    def close(self):
        pass


class FakeConnection:
    def __init__(self, numeric=200, error=None):
        self.sock = self
        self.auto_open = 1
        self.numeric = numeric
        self.error = error
        self.requests = []
        self.closed = False

    def connect(self):
        if self.error == "connect":
            raise OSError("fixture-private")

    def settimeout(self, timeout):
        pass

    def request(self, method, path, headers):
        self.requests.append((method, path, headers.copy()))
        if self.error == "request":
            raise OSError("fixture-private")

    def getresponse(self):
        return Response(self.numeric)

    def close(self):
        self.closed = True
        if self.error == "close":
            raise OSError("fixture-private")


class AuthTests(unittest.TestCase):
    def secret(self):
        return m._Secret("fixture-user", "fixture:password")

    def test_strict_credential_format(self):
        for u,p in (("", "p"), ("u", ""), ("u:x", "p"), ("u\n", "p"),
                    ("u x", "p"), ("u", "p\r\n"), ("u", "å"), ("u"*129, "p"),
                    ("u", "p"*257), (True, "p"), ("u", 1), ("u", "   ")):
            with self.assertRaisesRegex(m.Stop, "^credential_format$"):
                m._Secret(u,p)

    def test_header_once_redacted_and_cleanup(self):
        value=self.secret()
        self.assertNotIn("fixture",repr(value))
        with self.assertRaisesRegex(m.Stop,"^credential_serialization$"):
            pickle.dumps(value)
        self.assertEqual(value._header_once(),"Basic "+base64.b64encode(b"fixture-user:fixture:password").decode())
        self.assertEqual(set(value._raw),{0})
        with self.assertRaisesRegex(m.Stop,"^credential_reuse$"):
            value._header_once()

    def test_masked_input_no_interactive_console(self):
        with patch.object(m.sys.stdin,"isatty",return_value=False), patch.object(m.getpass,"getpass") as read:
            with self.assertRaisesRegex(m.Stop,"^interactive_console_required$"):
                m._masked_input()
            read.assert_not_called()

    def test_masked_input_fallback_blocks(self):
        def warn(*args):
            warnings.warn("fixture-private",getpass.GetPassWarning)
            self.fail("echo fallback reached")
        with patch.object(m.sys.stdin,"isatty",return_value=True), patch.object(m.sys.stderr,"isatty",return_value=True), patch.object(m.getpass,"getpass",side_effect=warn):
            with self.assertRaisesRegex(m.Stop,"^credential_input_blocked$"):
                m._masked_input()

    def test_masked_input_success_and_interrupt(self):
        with patch.object(m.sys.stdin,"isatty",return_value=True), patch.object(m.sys.stderr,"isatty",return_value=True):
            with patch.object(m.getpass,"getpass",side_effect=["fixture-user","fixture-password"]) as read:
                value=m._masked_input()
                self.assertEqual(read.call_count,2)
                self.assertNotIn("fixture",repr(value))
                value.clear()
            with patch.object(m.getpass,"getpass",side_effect=KeyboardInterrupt):
                with self.assertRaisesRegex(m.Stop,"^credential_input_blocked$"):
                    m._masked_input()

    def test_fixed_get_auth_and_status_without_leakage(self):
        for numeric in (200,401,403,302,500):
            value=self.secret()
            fake=FakeConnection(numeric)
            def factory(host,port,**kw):
                self.assertEqual((host,port),(m.HOST,443))
                self.assertTrue(kw["context"].check_hostname)
                self.assertEqual(kw["context"].verify_mode,ssl.CERT_REQUIRED)
                return fake
            result=m._capture_synthetic(value,time.monotonic()+5,factory)
            self.assertEqual(result["diagnostic"]["http_status"],numeric)
            self.assertEqual(len(fake.requests),1)
            method,path,headers=fake.requests[0]
            self.assertEqual((method,path),("GET",m.PATH))
            self.assertEqual(headers["Authorization"],"Basic "+base64.b64encode(b"fixture-user:fixture:password").decode())
            self.assertEqual({k:v for k,v in headers.items() if k!="Authorization"},m.HEADERS)
            self.assertTrue(fake.closed)
            self.assertEqual(set(value._raw),{0})
            self.assertEqual(result["network_requests"],0)
            self.assertFalse(result["authentication_scheme_verified"])
            self.assertNotIn("fixture",json.dumps(result))
            for flag in m.FLAGS:
                self.assertIs(result[flag],False)

    def test_wrong_request_scope_never_injects(self):
        for method,path,headers in (("POST",m.PATH,m.HEADERS),("GET","/other",m.HEADERS),
                                    ("GET",m.PATH,{**m.HEADERS,"Authorization":"fixture"}),
                                    ("GET",m.PATH,{**m.HEADERS,"Host":"evil.example"})):
            fake=FakeConnection()
            value=self.secret()
            conn=m._ScopedConnection(fake,value)
            conn.connect()
            conn.auto_open=0
            with self.assertRaisesRegex(m.Stop,"^request_outside_scope$"):
                conn.request(method,path,headers)
            self.assertEqual(fake.requests,[])
            conn.close()

    def test_duplicate_request_and_reconnect_block(self):
        fake=FakeConnection()
        conn=m._ScopedConnection(fake,self.secret())
        conn.connect()
        conn.auto_open=0
        conn.request("GET",m.PATH,m.HEADERS)
        with self.assertRaisesRegex(m.Stop,"^request_outside_scope$"):
            conn.request("GET",m.PATH,m.HEADERS)
        with self.assertRaisesRegex(m.Stop,"^request_outside_scope$"):
            conn.connect()
        self.assertEqual(len(fake.requests),1)
        conn.getresponse()
        with self.assertRaisesRegex(m.Stop,"^request_outside_scope$"):
            conn.getresponse()
        conn.close()

    def test_wrong_host_port_and_tls_block_before_factory(self):
        for host,port,weak in (("evil.example",443,False),(m.HOST,80,False),(m.HOST,443,True)):
            def bad_capture(index,deadline,*,connection_factory):
                context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                if weak:
                    context.check_hostname=False
                connection_factory(host,port,timeout=1,context=context)
            with patch.object(probe,"_capture",side_effect=bad_capture):
                value=self.secret()
                result=m._capture_synthetic(value,time.monotonic()+5,lambda *a,**k:self.fail("factory called"))
                self.assertEqual(result["reason"],"synthetic_capture_blocked")
                self.assertEqual(set(value._raw),{0})

    def test_errors_sanitized_and_no_retry(self):
        for mode in ("connect","request","close"):
            fake=FakeConnection(error=mode)
            value=self.secret()
            result=m._capture_synthetic(value,time.monotonic()+5,lambda *a,**k:fake)
            self.assertIsNone(result["diagnostic"])
            self.assertLessEqual(len(fake.requests),1)
            self.assertNotIn("fixture",json.dumps(result))
            self.assertEqual(set(value._raw),{0})

    def test_forged_receipt_rejected(self):
        for changes in ({"reason":"fixture-secret"},{"live_execution_authorized":True},
                        {"request_attempts_upper_bound":True}):
            with patch.object(probe,"_capture",return_value={**probe._report("transport_error",0),**changes}):
                result=m._capture_synthetic(self.secret(),time.monotonic()+5,lambda *a,**k:self.fail("factory called"))
                self.assertEqual(result["reason"],"untrusted_receipt")
                self.assertNotIn("fixture",json.dumps(result))

    def test_cli_always_inert(self):
        for args in ([],["--confirm-owner-one-shot-first-root-status-only","fixture"]):
            result=subprocess.run([sys.executable,"-I","-S","-B",m.__file__,*args],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,2)
            payload=json.loads(result.stdout)
            self.assertEqual(payload["network_requests"],0)
            self.assertFalse(payload["authentication_scheme_verified"])


if __name__=="__main__":
    unittest.main()
