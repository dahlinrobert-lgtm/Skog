from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.diary_aiv_metadata_rehearsal import LAYER_EXPECTED, PLAN, PER_RESPONSE, TOTAL_BYTES
from scripts.diary_aiv_https_custody_rehearsal import Fixture, FIXTURE_HOST, run, _request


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


def fixtures():
    return tuple(Fixture(wire(body(i))) for i in range(4))


@unittest.skipUnless(os.name == "posix" and shutil.which("openssl"), "POSIX/OpenSSL synthetic TLS")
class AivHttps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.keys.cleanup)
        cls.cert, cls.key = cls.make_cert("good", FIXTURE_HOST)
        cls.foreign, cls.foreign_key = cls.make_cert("foreign", "wrong-fixture.invalid")

    @classmethod
    def make_cert(cls, name, hostname):
        cert = Path(cls.keys.name) / (name + ".crt")
        key = Path(cls.keys.name) / (name + ".key")
        # No network, generate one disposable self-signed trust anchor per fixture.
        subprocess.run([shutil.which("openssl"), "req", "-x509", "-newkey", "rsa:2048",
                        "-nodes", "-days", "1", "-subj", "/CN=" + hostname,
                        "-addext", "subjectAltName=DNS:" + hostname,
                        "-keyout", str(key), "-out", str(cert)],
                       env={}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True, timeout=15)
        return cert, key

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.counter = 0

    def execute(self, replies=None, **kw):
        self.counter += 1
        self.grant = "g" + str(self.counter)
        args = dict(certificate=self.cert, key=self.key, fixture_ca=self.cert)
        args.update(kw)
        return run(self.root, self.grant, fixtures() if replies is None else replies, **args)

    def hold(self, replies=None, reason=None, **kw):
        got = self.execute(replies, **kw)
        self.assertEqual((got.decision, got.receipts, got.manifest_sha256), ("HOLD", (), ""))
        if reason is not None:
            self.assertEqual(got.reason, reason)
        self.assertFalse(any((got.live_acquisition_allowed, got.source_schema_verified,
                              got.private_source_custody_verified, got.publication_allowed)))
        self.assertFalse((self.root / ("aiv3-" + self.grant) / "accepted").exists())
        return got

    def replace_one(self, index, fixture):
        xs = fixtures()
        return xs[:index] + (fixture,) + xs[index+1:]

    def test_exact_request_plan_fixture_host_no_auth(self):
        for i, p in enumerate(PLAN):
            request = _request(i)
            self.assertTrue(request.startswith(b"GET /arcgis/rest/services/"))
            self.assertIn(b"?f=json HTTP/1.1\r\nHost: aiv-fixture.invalid\r\n", request)
            self.assertNotIn(b"Authorization", request)
            self.assertNotIn(b"Cookie", request)
            self.assertNotIn(b"/query", request)
            self.assertTrue(p.url.endswith("?f=json"))

    def test_actual_tls_four_http_replies_atomic_synthetic_custody(self):
        got = self.execute()
        self.assertEqual((got.decision, got.attempts), ("SYNTHETIC_HTTPS_CUSTODY_PASS", 4))
        directory = self.root / ("aiv3-" + self.grant)
        self.assertFalse((directory / "pending").exists())
        accepted = directory / "accepted"
        manifest = (accepted / "manifest.json").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(), got.manifest_sha256)
        self.assertEqual(json.loads(manifest)["scope"], "synthetic-only")
        for i, r in enumerate(got.receipts):
            path = accepted / f"response-{i}.bin"
            self.assertEqual(path.read_bytes(), body(i))
            self.assertEqual((r.size, r.sha256), (len(body(i)), hashlib.sha256(body(i)).hexdigest()))
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        self.assertFalse(any((got.live_acquisition_allowed, got.source_schema_verified,
                              got.private_source_custody_verified, got.publication_allowed)))

    def test_trust_and_hostname_fail_independently(self):
        self.hold(reason="tls_rejected", fixture_ca=self.foreign)
        self.hold(reason="tls_rejected", certificate=self.foreign, key=self.foreign_key,
                  fixture_ca=self.foreign)

    def test_abrupt_tls_end_even_with_complete_body(self):
        self.hold(self.replace_one(0, replace(fixtures()[0], close_notify=False)),
                  "tls_rejected")

    def test_http_status_redirect_and_error(self):
        for status in (b"HTTP/1.1 302 Found", b"HTTP/1.1 503 Service Unavailable"):
            self.hold(self.replace_one(0, Fixture(wire(body(0), status=status))), "http_status")

    def test_http_headers_forbidden_or_duplicate(self):
        for header in (b"Transfer-Encoding: chunked\r\n", b"Set-Cookie: synthetic\r\n",
                       b"Content-Encoding: gzip\r\n", b"content-length: 1\r\n",
                       b"Location: https://fixture.invalid\r\n", b" Bad-fold: x\r\n"):
            self.hold(self.replace_one(0, Fixture(wire(body(0), extra=header))))

    def test_missing_length_short_and_trailing(self):
        b = wire(body(0))
        without = b.replace(b"Content-Length: " + str(len(body(0))).encode() + b"\r\n", b"")
        for response in (without, b[:-1], b+b"x"):
            self.hold(self.replace_one(0, Fixture(response)))

    def test_exact_body_aggregate_limit(self):
        got = self.execute(tuple(Fixture(wire(body(i).ljust(PER_RESPONSE, b" "))) for i in range(4)))
        self.assertEqual(got.decision, "SYNTHETIC_HTTPS_CUSTODY_PASS")
        self.assertEqual(sum(r.size for r in got.receipts), TOTAL_BYTES)

    def test_body_and_header_oversize(self):
        self.hold(self.replace_one(0, Fixture(wire(b"x" * (PER_RESPONSE+1)))))
        self.hold(self.replace_one(0, Fixture(wire(body(0), extra=b"X: "+b"x"*4096+b"\r\n"))),
                  "http_header_cap_or_eof")

    def test_late_schema_failure_quarantines_previous(self):
        got = self.hold(self.replace_one(3, Fixture(wire(b'{"features":[]}'))),
                        "schema_unknown_or_missing")
        self.assertEqual(got.attempts, 4)
        pending = self.root / ("aiv3-" + self.grant) / "pending"
        self.assertEqual(len(list(pending.glob("response-*.bin"))), 3)

    def test_readback_failure_no_accepted_and_no_retry(self):
        with patch("scripts.diary_aiv_https_custody_rehearsal._readback", return_value=b"changed"):
            self.hold(reason="custody_readback")
        r = run(self.root, self.grant, fixtures(), certificate=self.cert, key=self.key,
                fixture_ca=self.cert)
        self.assertEqual((r.reason, r.attempts), ("grant_consumed", 0))

    def test_successful_grant_cannot_be_replayed(self):
        got = self.execute()
        self.assertEqual(got.decision, "SYNTHETIC_HTTPS_CUSTODY_PASS")
        r = run(self.root, self.grant, fixtures(), certificate=self.cert, key=self.key,
                fixture_ca=self.cert)
        self.assertEqual((r.reason, r.attempts), ("grant_consumed", 0))
        self.assertEqual((self.root / ("aiv3-" + self.grant) / "accepted" /
                          "response-0.bin").read_bytes(), body(0))

    def test_no_default_trust_or_socket_connection(self):
        with patch("ssl.create_default_context", side_effect=AssertionError("system trust")), \
             patch("socket.create_connection", side_effect=AssertionError("network")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("DNS")):
            got = self.execute()
        self.assertEqual(got.decision, "SYNTHETIC_HTTPS_CUSTODY_PASS")

    def test_invalid_scope_before_custody(self):
        for replies in (fixtures()[:-1], fixtures() + (fixtures()[0],),
                        self.replace_one(0, Fixture(b"x"*300000))):
            self.hold(replies, "invalid_envelope")
            self.assertFalse((self.root / ("aiv3-" + self.grant)).exists())


if __name__ == "__main__":
    unittest.main()
