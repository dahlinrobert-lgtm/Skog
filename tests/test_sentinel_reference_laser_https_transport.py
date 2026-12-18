import json
import ssl
import subprocess
import sys
import time
import unittest

from scripts import sentinel_reference_laser_https_transport as m

BODY = b'{"currentVersion":11.3,"bandCount":1,"pixelType":"S16","pixelSizeX":1,"pixelSizeY":1}'
MAP = b'{"currentVersion":11.3,"layers":[{"id":0,"name":"PRIVATE_UNTRUSTED"}]}'


class FakeResponse:
    def __init__(self, body=BODY, status=200, headers=None):
        self.body = body
        self.status = status
        self.headers = headers if headers is not None else [
            ("Content-Type", "application/json"), ("Content-Length", str(len(body)))]
        self.reads = []
        self.closed = False

    def getheaders(self):
        return self.headers

    def read(self, size):
        self.reads.append(size)
        return self.body[:size]

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, response):
        self.response = response
        self.sock = self
        self.events = []
        self.auto_open = True
        self.closed = False

    def connect(self):
        self.events.append("connect")

    def settimeout(self, timeout):
        self.events.append(("timeout", timeout))

    def request(self, method, path, headers):
        self.events.append((method, path, headers))

    def getresponse(self):
        self.events.append("response")
        return self.response

    def close(self):
        self.closed = True


def quick_worker(index, deadline):
    return m._result("synthetic_ok", service={"index": index})


def stalled_worker(index, deadline):
    time.sleep(30)


def failed_worker(index, deadline):
    raise ValueError("PRIVATE_UNTRUSTED")


def oversized_worker(index, deadline):
    return {"value": "x" * (m.MAX_RESULT + 1)}


class TransportTests(unittest.TestCase):
    def exchange(self, response=None, index=0, deadline=None):
        response = response or FakeResponse()
        connection = FakeConnection(response)
        calls = []

        def factory(host, port, **kwargs):
            calls.append((host, port, kwargs))
            return connection

        result = m._exchange(index, deadline if deadline is not None else time.monotonic()+5, factory)
        return result, connection, calls

    def test_exact_image_request_and_tls(self):
        result, conn, calls = self.exchange()
        self.assertEqual(result["status"], "schema_observed")
        self.assertEqual(len(calls), 1)
        host, port, kwargs = calls[0]
        self.assertEqual((host,port), ("geodata.skogsstyrelsen.se",443))
        self.assertTrue(kwargs["context"].check_hostname)
        self.assertEqual(kwargs["context"].verify_mode, ssl.CERT_REQUIRED)
        self.assertEqual(kwargs["context"].minimum_version, ssl.TLSVersion.TLSv1_2)
        requests = [x for x in conn.events if isinstance(x,tuple) and x[0] == "GET"]
        self.assertEqual(len(requests),1)
        self.assertEqual(requests[0][1],"/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json")
        self.assertEqual(requests[0][2]["Accept-Encoding"],"identity")
        self.assertNotIn("Authorization", requests[0][2])
        self.assertFalse(conn.auto_open)
        self.assertTrue(conn.closed and conn.response.closed)
        self.assertEqual(conn.response.reads,[len(BODY)])
        self.assertFalse(result["actual_reference_verified"])

    def test_exact_map_request_and_sanitized_receipt(self):
        result,conn,calls = self.exchange(FakeResponse(MAP),1)
        self.assertEqual(calls[0][:2],("geodpags.skogsstyrelsen.se",443))
        self.assertEqual([x[1] for x in conn.events if isinstance(x,tuple) and x[0]=="GET"],
                         ["/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer?f=json"])
        self.assertEqual(result["service"]["layer_count"],1)
        self.assertNotIn("PRIVATE_UNTRUSTED",json.dumps(result))

    def test_no_redirect_retry_or_error_body(self):
        for status in (301,302,307,308,401,403,429,500):
            result,conn,calls = self.exchange(FakeResponse(status=status))
            self.assertEqual(result["reason"],"http_status")
            self.assertEqual(len(calls),1)
            self.assertEqual(conn.response.reads,[])
            self.assertTrue(conn.closed and conn.response.closed)

    def test_no_arbitrary_index(self):
        for index in (-1,2,"0",True,None):
            result,conn,calls=self.exchange(index=index)
            self.assertEqual(result["reason"],"request_outside_plan")
            self.assertEqual(calls,[])

    def test_deadline_before_connection(self):
        result,conn,calls=self.exchange(deadline=time.monotonic()-1)
        self.assertEqual(result["reason"],"deadline")
        self.assertEqual(calls,[])

    def test_body_and_header_limits(self):
        cases=[
            ([("Content-Type","application/json")],"header_contract"),
            ([("Content-Type","application/json"),("Content-Length","262145")],"body_budget"),
            ([("Content-Type","application/json"),("Content-Length","-1")],"body_budget"),
            ([("Content-Type","application/json"),("Content-Length","0")],"body_budget"),
            ([("Content-Type","application/json"),("Content-Length","1"),("Content-Length","1")],"header_contract"),
            ([("Content-Type","application/json"),("Content-Length","1"),("Transfer-Encoding","chunked")],"transfer_encoding"),
            ([("Content-Type","application/json"),("Content-Length","1"),("Content-Encoding","gzip")],"content_encoding"),
            ([("Content-Type","image/tiff"),("Content-Length","1")],"content_type"),
        ]
        for headers,reason in cases:
            result,conn,_=self.exchange(FakeResponse(headers=headers))
            self.assertEqual(result["reason"],reason)
            self.assertEqual(conn.response.reads,[])

    def test_short_body_and_schema_rejection(self):
        response=FakeResponse(headers=[("Content-Type","application/json"),("Content-Length",str(len(BODY)+1))])
        result,_,_=self.exchange(response)
        self.assertEqual(result["reason"],"body_length")
        result,_,_=self.exchange(FakeResponse(b'{"error":{"message":"PRIVATE_UNTRUSTED"}}'))
        self.assertEqual(result["reason"],"arcgis_error")
        self.assertNotIn("PRIVATE_UNTRUSTED",json.dumps(result))

    def test_supervisor_success(self):
        result=m._supervise(quick_worker,1,5)
        self.assertEqual(result["status"],"synthetic_ok")
        self.assertEqual(result["service"],{"index":1})

    def test_supervisor_timeout_and_reap(self):
        before=time.monotonic()
        result=m._supervise(stalled_worker,0,0.5)
        self.assertEqual(result["reason"],"deadline")
        self.assertLess(time.monotonic()-before,5)

    def test_supervisor_failed_or_oversized_receipt(self):
        for worker in (failed_worker,oversized_worker):
            result=m._supervise(worker,0,5)
            self.assertEqual(result["reason"],"worker_failure")
            self.assertNotIn("PRIVATE_UNTRUSTED",json.dumps(result))

    def test_supervisor_bad_budget(self):
        for seconds in (0,16,True,float("nan"),float("inf")):
            self.assertEqual(m._supervise(quick_worker,0,seconds)["reason"],"request_outside_plan")

    def test_cli_always_inert(self):
        for args in ([],["--confirm-live"],["--url","anything"]):
            result=subprocess.run([sys.executable,"-I","-S","-B",m.__file__,*args],
                                  capture_output=True,timeout=5)
            self.assertEqual(result.returncode,2)
            payload=json.loads(result.stdout)
            self.assertEqual(payload["network_requests"],0)
            self.assertEqual(payload["reason"],"live_activation_not_implemented")


if __name__ == "__main__":
    unittest.main()
