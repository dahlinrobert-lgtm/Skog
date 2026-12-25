import json
import socket
import ssl
import unittest
from regional_metadata_probe import MAX_BYTES, TARGETS, probe

class Response:
    def __init__(self, status=200, raw=b"", headers=None):
        self.status, self.raw, self.headers = status, raw, headers or {}
        self.read_count = 0
    def getheader(self, name):
        return self.headers.get(name)
    def read(self, n):
        self.read_count += 1
        return self.raw[:n]

class Connection:
    def __init__(self, response, error=None):
        self.response, self.error = response, error
        self.requests = []
        self.closed = False
    def connect(self):
        if self.error:
            raise self.error
    def request(self, method, path, headers):
        self.requests.append((method, path))
    def getresponse(self):
        return self.response
    def close(self):
        self.closed = True

class Tests(unittest.TestCase):
    def run_probe(self, response, target=TARGETS[0], error=None):
        c = Connection(response, error)
        r = probe(target, lambda *a, **k: c)
        self.assertTrue(c.closed)
        self.assertEqual(len(c.requests), 0 if error else 1)
        if not error:
            self.assertEqual(c.requests[0], ("GET", target[1]))
        return r
    def good(self, number=0):
        return json.dumps({"id":number,"type":"Feature Layer","geometryType":"esriGeometryPolygon","capabilities":"Map,Query"}).encode()
    def test_exact_layers(self):
        for target in TARGETS:
            self.assertEqual(self.run_probe(Response(raw=self.good(target[2])),target)["status"],"PASS")
    def test_redirect_is_hold_without_read(self):
        res = Response(status=302)
        self.assertEqual(self.run_probe(res)["reason"],"non_200")
        self.assertEqual(res.read_count,0)
    def test_bad_metadata(self):
        for data in (b'{"error":{}}', b'{"id":0,"id":0}', self.good(1), b"<html>"):
            self.assertEqual(self.run_probe(Response(raw=data))["status"],"HOLD")
    def test_size_cap(self):
        res = Response(raw=b"x"*(MAX_BYTES+1))
        self.assertEqual(self.run_probe(res)["reason"],"body_limit")
        res = Response(headers={"Content-Length":str(MAX_BYTES+1)})
        self.assertEqual(self.run_probe(res)["reason"],"length_limit_or_invalid")
        self.assertEqual(res.read_count,0)
    def test_transport(self):
        for error, expected in ((socket.gaierror(),"dns_failure"), (ssl.SSLError(),"tls_failure"), (TimeoutError(),"timeout")):
            self.assertEqual(self.run_probe(Response(),error=error)["reason"],expected)

if __name__ == "__main__":
    unittest.main()
