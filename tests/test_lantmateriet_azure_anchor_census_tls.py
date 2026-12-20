"""Actual native TLS handshake + local HTTPS bytes, never external I/O."""
from dataclasses import replace
import json
import multiprocessing as mp
from pathlib import Path
import ssl
import tempfile
import time
import unittest
from cryptography import x509
from cryptography.hazmat.primitives import serialization

from scripts.lantmateriet_azure_anchor_census_execution import Disposition, Reply, execute_fixture
from scripts.lantmateriet_azure_anchor_census_plan import MAX_BODY, Rejected
from scripts.lantmateriet_azure_anchor_census_wire import WireReply, execute_wire_fixture
from scripts.lantmateriet_azure_anchor_census_tls import (
    TLSReply, execute_tls_fixture, tls_disposition_bytes, _prepare, _client_context, _strict_peer,
)
from tests.test_lantmateriet_azure_anchor_census_execution import KEY, REV, sign
from tests.test_lantmateriet_azure_anchor_census_plan import scope, body
from tests.test_lantmateriet_azure_anchor_census_wire import expected, response, wire_sign


def tls_sign(s, per=5000, total=30000):
    return Disposition(REV, per, total, KEY.sign(tls_disposition_bytes(s, REV, per, total)))


class TLSTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        now = int(time.time())
        self.s = scope(not_before=now-1, expires=now+120)
        self.replies = [TLSReply(WireReply(expected(self.s, i),
                         response(json.dumps(body(self.s, i)).encode()))) for i in range(8)]
        self.serial = 0

    def execute(self, *, profile="valid", case="ok", raw=None, expected_request=None,
                s=None, disposition=None, per=5000, total=30000):
        if s is None:
            self.serial += 1
            s = replace(self.s, nonce=f"{self.serial:032x}")
        rs = self.replies.copy()
        wire = rs[0].wire
        rs[0] = TLSReply(replace(wire, response=wire.response if raw is None else raw,
                                 expected_request=wire.expected_request if expected_request is None else expected_request,
                                 case=case), profile)
        return execute_tls_fixture(s, tls_sign(s,per,total) if disposition is None else disposition,
                                   REV,self.root,rs)

    def test_complete_real_https_chain_and_hold(self):
        r=self.execute()
        self.assertEqual(r["observed_requests"],8)
        self.assertEqual(r["fixture_attempts_started"],8)
        self.assertEqual(r["transport"],"fixture_unix_socketpair_tls_http1")
        self.assertEqual(r["actual_azure_attempts"],0)
        self.assertTrue(r["direct_child_cleanup_confirmed"])
        for k in ("owner_authorized","release","live_dispatch","effective_permissions_verified",
                  "exact_version_worm_verified","independent_restore_domain_verified"):
            self.assertFalse(r[k])
        self.assertEqual(r["decision"],"HOLD")
        for value in (self.s.account_id,self.s.nonce,"PRIVATE_IP","management.azure.com","BEGIN PRIVATE KEY"):
            self.assertNotIn(value,json.dumps(r))

    def test_tls12_and_fragmented_http(self):
        r=self.execute(profile="tls12",case="fragment")
        self.assertEqual(r["observed_requests"],8)

    def test_chain_hostname_validity_eku_and_alpn_rejections(self):
        for profile in ("wrong_host","cn_only","untrusted","expired","future",
                        "missing_intermediate","wrong_eku","no_alpn"):
            with self.subTest(profile=profile):
                r=self.execute(profile=profile)
                self.assertEqual(r["fixture_execution_stop"],"tls_rejected")
                self.assertEqual(r["fixture_attempts_started"],1)
                self.assertEqual(r["observed_requests"],0)
                self.assertTrue(r["direct_child_cleanup_confirmed"])

    def test_native_context_and_independent_root_only_verifier(self):
        with tempfile.TemporaryDirectory() as directory:
            prepared=_prepare(Path(directory),[self.replies[0]])[0]
            ctx=_client_context(prepared.root_pem)
            self.assertEqual(ctx.verify_mode,ssl.CERT_REQUIRED)
            self.assertTrue(ctx.check_hostname)
            self.assertFalse(ctx.hostname_checks_common_name)
            self.assertEqual(ctx.minimum_version,ssl.TLSVersion.TLSv1_2)
            self.assertTrue(ctx.verify_flags & ssl.VERIFY_X509_STRICT)
            root = x509.load_pem_x509_certificate(prepared.root_pem.encode())
            self.assertIn(root.public_bytes(serialization.Encoding.DER),ctx.get_ca_certs(binary_form=True))
            leaf = x509.load_pem_x509_certificates(Path(prepared.cert_path).read_bytes())[0]
            self.assertTrue(_strict_peer(prepared,leaf.public_bytes(serialization.Encoding.DER)))
            self.assertEqual(Path(prepared.key_path).stat().st_mode & 0o777,0o600)

    def test_independent_verifier_rejects_non_root_chain_and_other_leaf(self):
        with tempfile.TemporaryDirectory() as directory:
            good, bad = _prepare(Path(directory),
                                 [self.replies[0],replace(self.replies[0],profile="untrusted")])
            good_leaf = x509.load_pem_x509_certificates(Path(good.cert_path).read_bytes())[0]
            bad_leaf = x509.load_pem_x509_certificates(Path(bad.cert_path).read_bytes())[0]
            self.assertFalse(_strict_peer(bad,bad_leaf.public_bytes(serialization.Encoding.DER)))
            self.assertFalse(_strict_peer(good,bad_leaf.public_bytes(serialization.Encoding.DER)))
            self.assertTrue(_strict_peer(good,good_leaf.public_bytes(serialization.Encoding.DER)))

    def test_changed_request_rejected_after_tls(self):
        raw=self.replies[0].wire.expected_request
        for bad in (raw.replace(b"GET ",b"POST ",1),raw.replace(b"management.azure.com",b"wrong.invalid"),
                    raw.replace(b"syntheticaccount",b"wrongaccount")):
            r=self.execute(expected_request=bad)
            self.assertEqual(r["fixture_execution_stop"],"invalid_wire")
            self.assertEqual(r["fixture_attempts_started"],1)

    def test_redirect_never_follows_location(self):
        r=self.execute(raw=b"HTTP/1.1 302 Found\r\nLocation: https://wrong.invalid/private\r\nContent-Length: 6\r\n\r\nsecret")
        self.assertEqual(r["fixture_attempts_started"],1)
        self.assertEqual(r["fixture_execution_stop"],"metadata_unavailable")
        self.assertNotIn("wrong.invalid",json.dumps(r))
        self.assertNotIn("secret",json.dumps(r))

    def test_tls_http_framing_preserves_guard(self):
        payload=json.dumps(body(self.s,0)).encode()
        raw=response(payload)
        for bad in (raw.replace(b"\r\n\r\n",b"\r\nTransfer-Encoding: chunked\r\n\r\n",1),
                    response(payload,len(payload)+1),response(payload+b"x",len(payload))):
            r=self.execute(raw=bad)
            self.assertEqual(r["fixture_execution_stop"],"invalid_wire")
            self.assertEqual(r["fixture_attempts_started"],1)
        r=self.execute(raw=response(b"",MAX_BODY+1))
        self.assertEqual(r["fixture_execution_stop"],"response_budget_exceeded")
        self.assertEqual(r["observed_requests"],0)

    def test_ragged_tls_eof_not_accepted(self):
        r=self.execute(case="ragged")
        self.assertEqual(r["fixture_execution_stop"],"invalid_wire")
        self.assertEqual(r["observed_requests"],0)

    def test_timeout_handshake_headers_body_eof_and_after(self):
        for case in ("handshake","header","body","eof","after","ignore_term"):
            with self.subTest(case=case):
                r=self.execute(case=case,per=600,total=2500)
                self.assertEqual(r["fixture_execution_stop"],"deadline")
                self.assertEqual(r["fixture_attempts_started"],1)
                self.assertEqual(r["observed_requests"],0)
                self.assertTrue(r["direct_child_cleanup_confirmed"])
                self.assertFalse(mp.active_children())

    def test_child_crash(self):
        r=self.execute(case="crash")
        self.assertEqual(r["fixture_execution_stop"],"process_error")
        self.assertEqual(r["fixture_attempts_started"],1)
        self.assertTrue(r["direct_child_cleanup_confirmed"])

    def test_separate_signature_domain_and_common_reservation(self):
        s=self.s
        for old in (sign(s),wire_sign(s)):
            with self.assertRaises(Rejected):
                self.execute(s=s,disposition=old)
        ds=tls_sign(s)
        with self.assertRaises(Rejected):
            execute_wire_fixture(s,ds,REV,self.root,[r.wire for r in self.replies])
        with self.assertRaises(Rejected):
            execute_fixture(s,ds,REV,self.root,[Reply(200,b"{}")]*8)
        self.assertFalse(list(self.root.iterdir()))
        self.execute(s=s,raw=b"HTTP/1.1 403 Forbidden\r\n\r\n")
        with self.assertRaises(Rejected):
            self.execute(s=s)
        with self.assertRaises(Rejected):
            execute_wire_fixture(s,wire_sign(s),REV,self.root,[r.wire for r in self.replies])

    def test_tampered_signature_or_profile_rejected_before_marker(self):
        d=tls_sign(self.s)
        with self.assertRaises(Rejected):
            self.execute(s=self.s,disposition=replace(d,total_ms=d.total_ms-1))
        with self.assertRaises(Rejected):
            self.execute(s=self.s,profile="custom-trust")
        self.assertFalse(list(self.root.iterdir()))


if __name__ == "__main__":
    unittest.main()
