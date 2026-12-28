import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts.diary_aiv_metadata_rehearsal import PLAN, PER_RESPONSE, TOTAL_BYTES, LAYER_EXPECTED
from scripts.diary_aiv_candidate_readiness import (
    Reply, review_plan, request_bytes, run_local,
)


def body(index):
    layers = [{"id": i, "name": n, "geometryType": g} for i, n, g in LAYER_EXPECTED]
    if index == 0:
        value = {"currentVersion": 11.1, "spatialReference": {"wkid": 3006},
                 "layers": layers, "maxRecordCount": 2000}
    else:
        value = dict(layers[index-1], type="Feature Layer", spatialReference={"wkid": 3006},
                     fields=[{"name":"InventedOID","type":"esriFieldTypeOID"}],
                     objectIdField="InventedOID", maxRecordCount=2000, hasAttachments=False)
    return json.dumps(value, separators=(",", ":")).encode()


def wire(b, extra=b"", status=b"HTTP/1.1 200 OK"):
    return (status + b"\r\nContent-Type: application/json\r\nContent-Length: "
            + str(len(b)).encode() + b"\r\nConnection: close\r\n" + extra + b"\r\n" + b)


def replies():
    return tuple(Reply(wire(body(i))) for i in range(4))


@unittest.skipUnless(os.name == "posix" and shutil.which("openssl"), "POSIX/OpenSSL local fixture")
class CandidateReady(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.cert, cls.key = Path(temp.name)/"test.crt", Path(temp.name)/"test.key"
        subprocess.run([shutil.which("openssl"), "req", "-x509", "-newkey", "rsa:2048",
                        "-nodes", "-days", "1", "-subj", "/CN=aiv-fixture.invalid",
                        "-addext", "subjectAltName=DNS:aiv-fixture.invalid",
                        "-keyout", str(cls.key), "-out", str(cls.cert)],
                       env={}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True, timeout=15)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.counter = 0

    def execute(self, xs=None, **kw):
        self.counter += 1
        self.grant = "g" + str(self.counter)
        return run_local(self.root, self.grant, replies() if xs is None else xs,
                         certificate=self.cert, key=self.key, fixture_ca=self.cert, **kw)

    def hold(self, xs, reason=None, **kw):
        r = self.execute(xs, **kw)
        self.assertEqual((r.decision, r.receipts, r.manifest_sha256), ("HOLD", (), ""))
        if reason is not None:
            self.assertEqual(r.reason, reason)
        self.assertEqual(r.attempts, r.finished_workers)
        self.assertFalse(any((r.live_acquisition_allowed, r.actual_origin_verified,
                              r.actual_source_schema_verified, r.private_source_custody_verified,
                              r.publication_allowed)))
        self.assertFalse((self.root / ("aiv4-"+self.grant) / "accepted").exists())
        return r

    def replace_one(self, index, item):
        xs = replies()
        return xs[:index] + (item,) + xs[index+1:]

    def test_exact_four_historical_review_requests_never_sent(self):
        expected = "/arcgis/rest/services/atgarderivatten/lst_aiv_read/MapServer"
        for i, suffix in enumerate(("", "/0", "/1", "/2")):
            correct = (f"GET {expected}{suffix}?f=json HTTP/1.1\r\n"
                       "Host: ext-geodata-acc.lansstyrelsen.se\r\n"
                       "Accept: application/json\r\nAccept-Encoding: identity\r\n"
                       "Connection: close\r\n\r\n").encode("ascii")
            self.assertEqual(request_bytes(i), correct)
            self.assertEqual(review_plan()[i], (PLAN[i].url, hashlib.sha256(correct).hexdigest()))
            self.assertIn(b"Host: aiv-fixture.invalid\r\n", request_bytes(i, fixture=True))

    def test_socketpair_tls_and_custody_without_dns_or_remote_dial(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), \
             patch("socket.create_connection", side_effect=AssertionError("dial")), \
             patch("ssl.create_default_context", side_effect=AssertionError("default trust")):
            r = self.execute()
        self.assertEqual((r.decision, r.attempts, r.finished_workers), ("LOCAL_READINESS_PASS", 4, 4))
        directory = self.root / ("aiv4-"+self.grant)
        manifest = (directory/"accepted"/"manifest.json").read_bytes()
        self.assertEqual(r.manifest_sha256, hashlib.sha256(manifest).hexdigest())
        self.assertEqual(json.loads(manifest)["review_plan"], [list(x) for x in review_plan()])
        for i, receipt in enumerate(r.receipts):
            self.assertEqual((directory/"accepted"/f"response-{i}.bin").read_bytes(), body(i))
            self.assertEqual(receipt.sha256, hashlib.sha256(body(i)).hexdigest())
        self.assertFalse(any((r.live_acquisition_allowed, r.actual_origin_verified,
                              r.actual_source_schema_verified, r.private_source_custody_verified,
                              r.publication_allowed)))

    def test_safe_header_values_not_disclosed(self):
        x = Reply(wire(body(0), b"Date: invented\r\nServer: NOT_FOR_OUTPUT\r\nETag: example\r\n"))
        r = self.execute(self.replace_one(0, x))
        self.assertEqual(r.decision, "LOCAL_READINESS_PASS")
        self.assertNotIn("NOT_FOR_OUTPUT", repr(r))
        self.assertNotIn(b"NOT_FOR_OUTPUT", (self.root/("aiv4-"+self.grant)/
                         "accepted"/"manifest.json").read_bytes())

    def test_forbidden_headers_status_and_no_partial(self):
        for extra in (b"Location: https://fixture.invalid\r\n", b"Set-Cookie: x\r\n",
                      b"Transfer-Encoding: chunked\r\n", b"X-Unknown: x\r\n",
                      b"Date: a\r\nDate: b\r\n"):
            self.hold(self.replace_one(2, Reply(wire(body(2), extra))))
        self.hold(self.replace_one(0, Reply(wire(body(0), status=b"HTTP/1.1 302 Found"))),
                  "http_status")

    def test_frame_and_body_bounds(self):
        r = self.execute(tuple(Reply(wire(body(i).ljust(PER_RESPONSE, b" "))) for i in range(4)))
        self.assertEqual(r.decision, "LOCAL_READINESS_PASS")
        self.assertEqual(sum(x.size for x in r.receipts), TOTAL_BYTES)
        for b in (wire(body(0))+b"x", wire(body(0))[:-1],
                  wire(b"x"*(PER_RESPONSE+1)),
                  wire(body(0), b"Server: "+b"x"*4096+b"\r\n")):
            self.hold(self.replace_one(0, Reply(b)))

    def test_actual_header_and_body_stalls(self):
        for scenario in ("stall_header", "stall_body"):
            start = time.monotonic()
            r = self.hold(self.replace_one(0, Reply(wire(body(0)), scenario)),
                          "deadline", session_seconds=0.8)
            self.assertEqual(r.attempts, 1)
            self.assertLess(time.monotonic()-start, 3.0)

    def test_deadline_not_reset_at_each_exchange(self):
        start = time.monotonic()
        r = self.hold(tuple(Reply(wire(body(i)), "paced") for i in range(4)),
                      "deadline", session_seconds=1.5)
        self.assertLess(r.attempts, 4)
        self.assertLess(time.monotonic()-start, 3.5)

    def test_abrupt_tls_end(self):
        self.hold(self.replace_one(0, Reply(wire(body(0)), "abrupt")), "tls_rejected")

    def test_unknown_schema_holds_and_pending_retained(self):
        self.hold(self.replace_one(3, Reply(wire(b'{"features":[]}'))),
                  "schema_unknown_or_missing")
        self.assertEqual(len(list((self.root/("aiv4-"+self.grant)/"pending").glob("response-*.bin"))), 3)

    def test_custody_failure_and_one_shot(self):
        with patch("scripts.diary_aiv_candidate_readiness._readback", return_value=b"changed"):
            self.hold(replies(), "custody_readback")
        r = run_local(self.root, self.grant, replies(), certificate=self.cert,
                      key=self.key, fixture_ca=self.cert)
        self.assertEqual((r.reason, r.attempts), ("grant_consumed", 0))

    def test_bad_scope_no_worker_or_custody(self):
        for xs in (replies()[:-1], replies()+replies()[:1],
                   self.replace_one(0, Reply(wire(body(0)), "unknown"))):
            r = self.hold(xs, "invalid_envelope")
            self.assertEqual(r.attempts, 0)
            self.assertFalse((self.root/("aiv4-"+self.grant)).exists())


if __name__ == "__main__":
    unittest.main()
