import json
import ssl
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_first_root_challenge_rehearsal as m


class Header:
    def __init__(self, value):
        self.value=value
        self.reads=[]
    def get_all(self,name):
        self.reads.append(name)
        if name!="WWW-Authenticate":
            raise AssertionError("private")
        return self.value


class Response:
    def __init__(self,numeric,value):
        self.status=numeric
        self.headers=Header(value)
    def close(self):
        pass
    def read(self,*args):
        raise AssertionError("body read")


class Connection:
    def __init__(self,numeric=401,values=None,error=None):
        self.sock=self
        self.response=Response(numeric,values)
        self.requests=[]
        self.error=error
    def connect(self):
        if self.error=="connect":
            raise OSError("private")
    def settimeout(self,timeout):
        pass
    def request(self,method,path,headers):
        self.requests.append((method,path,headers.copy()))
        if self.error=="request":
            raise OSError("private")
    def getresponse(self):
        return self.response
    def close(self):
        if self.error=="close":
            raise OSError("private")


class ChallengeTests(unittest.TestCase):
    def capture(self,connection,index=0):
        def factory(host,port,**kw):
            self.assertEqual((host,port),(m.HOST,443))
            self.assertTrue(kw["context"].check_hostname)
            self.assertEqual(kw["context"].verify_mode,ssl.CERT_REQUIRED)
            return connection
        result=m._capture_synthetic(index,time.monotonic()+5,fake_factory=factory)
        self.assertEqual(result["network_requests"],0)
        self.assertEqual(result["status"],"blocked")
        for flag in m.FLAGS:
            self.assertIs(result[flag],False)
        self.assertNotIn("private",json.dumps(result))
        return result

    def test_basic_realm_and_charset(self):
        for value in ('Basic realm="private"', 'bAsIc realm="private, quoted", charset="UTF-8"',
                      'Basic realm=private', 'Basic realm="private\\\"escaped"'):
            self.assertEqual(m._classify([value]),"basic",value)

    def test_other_single_schemes(self):
        for value,label in (('Digest realm="private", nonce="private"',"digest"),
                            ('Bearer realm="private"',"bearer"),("Negotiate","negotiate"),
                            ("Negotiate Zm9v==","negotiate"),("NTLM aGVsbG8=","ntlm")):
            self.assertEqual(m._classify([value]),label)

    def test_combined_and_duplicate_challenges_not_basic(self):
        for values in (['Basic realm="private"','Bearer realm="private"'],
                       ['Basic realm="private", Bearer realm="private"'],
                       ['Basic realm="private", realm="duplicate"'],
                       ['Basic realm="private", charset="unknown"'],
                       ['Basic realm="private", x=1'],['Basic'],['Basic abc==']):
            self.assertEqual(m._classify(values),"ambiguous")

    def test_missing_unknown_malformed_and_budget(self):
        for values,expected in ((None,"missing"),([],"missing"),(["Other credential"],"unsupported"),
                                (["Basic realm=\"private\r\nInjected: yes\""],"malformed"),
                                (["Basic realm=é"],"malformed"),
                                (["Basic realm=\""+"a"*4096+"\""],"budget_exceeded"),
                                (["Basic"]*5,"budget_exceeded"),("Basic","malformed"),([1],"malformed")):
            self.assertEqual(m._classify(values),expected)

    def test_401_only_allowlisted_header_access(self):
        c=Connection(values=['Basic realm="private"'])
        result=self.capture(c)
        self.assertEqual(result["challenge_scheme_observed"],"basic")
        self.assertEqual(result["diagnostic"]["http_status"],401)
        self.assertEqual(c.response.headers.reads,["WWW-Authenticate"])
        self.assertEqual(len(c.requests),1)
        method,path,headers=c.requests[0]
        self.assertEqual((method,path),("GET",m.PATH))
        self.assertNotIn("Authorization",headers)
        self.assertNotIn("Proxy-Authorization",headers)

    def test_non401_never_reads_headers(self):
        for numeric in (200,302,403,407,500):
            c=Connection(numeric,['Basic realm="private"'])
            result=self.capture(c)
            self.assertEqual(result["challenge_scheme_observed"],"not_applicable")
            self.assertEqual(result["diagnostic"]["http_status"],numeric)
            self.assertEqual(c.response.headers.reads,[])
            self.assertEqual(len(c.requests),1)

    def test_no_response_no_fabricated_scheme(self):
        for mode in ("connect","request","close"):
            c=Connection(values=['Basic realm="private"'],error=mode)
            result=self.capture(c)
            self.assertIsNone(result["diagnostic"])
            self.assertEqual(result["challenge_scheme_observed"],"not_applicable")
            self.assertLessEqual(len(c.requests),1)

    def test_header_access_exception_sanitized(self):
        c=Connection()
        with patch.object(c.response.headers,"get_all",side_effect=ValueError("private")):
            result=self.capture(c)
        self.assertEqual(result["challenge_scheme_observed"],"unavailable")
        self.assertEqual(result["diagnostic"]["http_status"],401)

    def test_wrong_role_and_invalid_status(self):
        c=Connection()
        result=self.capture(c,1)
        self.assertEqual(result["reason"],"request_outside_plan")
        self.assertEqual(c.requests,[])
        c=Connection(True)
        result=self.capture(c)
        self.assertEqual(result["reason"],"invalid_http_status")
        self.assertEqual(c.response.headers.reads,[])

    def test_late_response_discards_scheme(self):
        c=Connection(values=['Basic realm="private"'])
        # Force late response after status retrieval and header classification.
        with patch.object(m,"_remaining",side_effect=[1,1,1,1,1,m.Stop("deadline")]):
            result=self.capture(c)
        self.assertIsNone(result["diagnostic"])
        self.assertEqual(result["challenge_scheme_observed"],"not_applicable")

    def test_receipt_reconstruction_and_mutations(self):
        value=self.capture(Connection(values=['Basic realm="private"']))
        self.assertEqual(m.validate_receipt(value),value)
        for changes in ({"challenge_scheme_observed":"private"},
                        {"authentication_scheme_verified":True},
                        {"network_requests":False},
                        {"synthetic_request_attempts_upper_bound":True},
                        {"reason":"private"},{"extra":"private"}):
            with self.assertRaisesRegex(m.Stop,"^untrusted_receipt$"):
                m.validate_receipt({**value,**changes})
        other=self.capture(Connection(200))
        with self.assertRaisesRegex(m.Stop,"^untrusted_receipt$"):
            m.validate_receipt({**other,"challenge_scheme_observed":"basic"})
        failure=self.capture(Connection(error="connect"))
        with self.assertRaisesRegex(m.Stop,"^untrusted_receipt$"):
            m.validate_receipt({**failure,"challenge_scheme_observed":"basic"})

    def test_cli_always_inert(self):
        for args in ([],["--confirm-owner-one-shot-first-root-status-only","private"]):
            result=subprocess.run([sys.executable,"-I","-S","-B",m.__file__,*args],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,2)
            payload=json.loads(result.stdout)
            self.assertEqual(payload["network_requests"],0)
            self.assertEqual(payload["synthetic_request_attempts_upper_bound"],0)
            self.assertFalse(payload["authentication_scheme_verified"])


if __name__=="__main__":
    unittest.main()
