"""Actual local socketpair HTTP bytes only; no external endpoint."""
from dataclasses import replace
import json
import multiprocessing as mp
from pathlib import Path
import tempfile
import time
import unittest

from scripts.lantmateriet_azure_anchor_census_execution import Disposition, execute_fixture, Reply
from scripts.lantmateriet_azure_anchor_census_plan import MAX_BODY, Rejected, requests
from scripts.lantmateriet_azure_anchor_census_wire import (
    WireReply, execute_wire_fixture, wire_disposition_bytes, MAX_HEADER, _request_bytes,
)
from tests.test_lantmateriet_azure_anchor_census_execution import KEY, REV, sign
from tests.test_lantmateriet_azure_anchor_census_plan import scope, body


def wire_sign(s, per=5000, total=30000):
    return Disposition(REV, per, total, KEY.sign(wire_disposition_bytes(s, REV, per, total)))


def expected(s, i):
    req = requests(s)[i]
    target = req.path + "?api-version=" + req.api
    if req.at_scope:
        target += "&%24filter=atScope%28%29"
    return (f"GET {target} HTTP/1.1\r\nHost: management.azure.com\r\n"
            "Accept: application/json\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n").encode()


def response(raw, length=None):
    if length is None:
        length = len(raw)
    return (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
            + str(length).encode() + b"\r\n\r\n" + raw)


class WireTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        now = int(time.time())
        self.s = scope(not_before=now-1, expires=now+120)
        self.replies = [WireReply(expected(self.s, i), response(json.dumps(body(self.s, i)).encode()))
                        for i in range(8)]
        self.serial = 0

    def execute(self, *, change=None, first=None, s=None, disposition=None, per=5000, total=30000):
        if s is None:
            self.serial += 1
            s = replace(self.s, nonce=f"{self.serial:032x}")
        rs = self.replies.copy()
        if first is not None:
            rs[0] = replace(rs[0], response=first)
        if change is not None:
            rs[0] = replace(rs[0], **change)
        return execute_wire_fixture(s, wire_sign(s, per,total) if disposition is None else disposition,
                                    REV,self.root,rs)

    def test_exact_eight_requests_and_sanitized_hold(self):
        r = self.execute()
        self.assertEqual(r["observed_requests"],8)
        self.assertEqual(r["fixture_attempts_started"],8)
        self.assertEqual(r["actual_azure_attempts"],0)
        self.assertEqual(r["decision"],"HOLD")
        self.assertFalse(r["owner_authorized"])
        self.assertFalse(r["live_dispatch"])
        self.assertFalse(r["release"])
        self.assertTrue(r["direct_child_cleanup_confirmed"])
        for sensitive in (self.s.account_id,self.s.principal,"PRIVATE_IP","management.azure.com"):
            self.assertNotIn(sensitive,json.dumps(r))

    def test_request_bytes_bind_every_route(self):
        for i,req in enumerate(requests(self.s)):
            self.assertEqual(_request_bytes(self.s,i,req.digest),expected(self.s,i))
        with self.assertRaises(Rejected):
            _request_bytes(self.s,0,requests(self.s)[1].digest)

    def test_wrong_expected_method_path_host_and_query_stop(self):
        raw = self.replies[0].expected_request
        for bad in (raw.replace(b"GET ",b"POST ",1),raw.replace(b"syntheticaccount",b"other"),
                    raw.replace(b"management.azure.com",b"evil.invalid"),
                    raw.replace(b"api-version=",b"other="),raw+b"x"):
            r = self.execute(change={"expected_request":bad})
            self.assertEqual(r["fixture_execution_stop"],"invalid_wire")
            self.assertEqual(r["fixture_attempts_started"],1)
            self.assertEqual(r["observed_requests"],0)

    def test_fragmented_header_and_body(self):
        r = self.execute(change={"case":"fragment"})
        self.assertEqual(r["observed_requests"],8)

    def test_redirect_rate_limit_and_server_error_never_follow(self):
        for code in (301,302,307,308,401,403,429,500,503):
            first = (f"HTTP/1.1 {code} Test\r\nLocation: https://evil.invalid/private\r\n"
                     "Content-Length: 14\r\n\r\nprivate-secret").encode()
            r = self.execute(first=first)
            self.assertEqual(r["fixture_execution_stop"],"metadata_unavailable")
            self.assertEqual(r["fixture_attempts_started"],1)
            self.assertNotIn("evil.invalid",json.dumps(r))
            self.assertNotIn("private-secret",json.dumps(r))

    def test_interim_upgrade_and_wrong_http_version(self):
        valid = self.replies[0].response
        for raw in (b"HTTP/1.1 100 Continue\r\n\r\n"+valid,
                    b"HTTP/1.1 101 Switching Protocols\r\n\r\n",
                    valid.replace(b"HTTP/1.1",b"HTTP/1.0",1)):
            self.assertEqual(self.execute(first=raw)["fixture_execution_stop"],"invalid_wire")

    def test_duplicate_folded_and_ambiguous_headers(self):
        valid = self.replies[0].response
        for header in (b"Content-Length: 1", b"cOnTeNt-TyPe: text/plain",
                       b"Transfer-Encoding: chunked",b"Content-Encoding: gzip",
                       b"Trailer: x",b"Upgrade: websocket",b" continuation",b"Bad Name: x",
                       b"Good: bad\x00"):
            raw = valid.replace(b"\r\n\r\n",b"\r\n"+header+b"\r\n\r\n",1)
            self.assertEqual(self.execute(first=raw)["fixture_execution_stop"],"invalid_wire")

    def test_header_budget_and_truncation(self):
        for raw in (b"HTTP/1.1 200 OK\r\nX: "+b"a"*MAX_HEADER+b"\r\n\r\n",
                    b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n",
                    b"HTTP/1.1 200 OK\r\n"+b"".join(f"X-{i}: a\r\n".encode() for i in range(65))+b"\r\n"):
            self.assertEqual(self.execute(first=raw)["fixture_execution_stop"],"invalid_wire")

    def test_missing_invalid_or_non_json_content_length(self):
        valid = self.replies[0].response
        for raw in (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{}",
                    response(b"{}",-1),response(b"{}","2, 2"),response(b"{}","02"),
                    valid.replace(b"application/json",b"text/html",1)):
            self.assertEqual(self.execute(first=raw)["fixture_execution_stop"],"invalid_wire")

    def test_declared_oversize_stops_before_body(self):
        r = self.execute(first=response(b"",MAX_BODY+1))
        self.assertEqual(r["fixture_execution_stop"],"response_budget_exceeded")
        self.assertEqual(r["observed_requests"],0)

    def test_exact_boundary_and_extra_or_truncated_body(self):
        payload=json.dumps(body(self.s,0)).encode()
        raw=payload+b" "*(MAX_BODY-len(payload))
        r=self.execute(first=response(raw))
        self.assertEqual(r["observed_requests"],8)
        for invalid in (response(payload,len(payload)+1),response(payload+b"x",len(payload)),
                        response(payload)+self.replies[0].response):
            self.assertEqual(self.execute(first=invalid)["fixture_execution_stop"],"invalid_wire")

    def test_invalid_json_still_stops_in_shared_reducer(self):
        r=self.execute(first=response(b'{"duplicate":1,"duplicate":2}'))
        self.assertEqual(r["fixture_execution_stop"],"invalid_or_incomplete_metadata")
        self.assertEqual(r["fixture_attempts_started"],1)

    def test_hangs_and_crash_no_second_request(self):
        for case in ("before","header","body","eof","after","ignore_term"):
            with self.subTest(case=case):
                r=self.execute(change={"case":case},per=550,total=2500)
                self.assertEqual(r["fixture_execution_stop"],"deadline")
                self.assertEqual(r["fixture_attempts_started"],1)
                self.assertEqual(r["observed_requests"],0)
                self.assertTrue(r["direct_child_cleanup_confirmed"])
                self.assertFalse(mp.active_children())
        r=self.execute(change={"case":"crash"})
        self.assertEqual(r["fixture_execution_stop"],"process_error")
        self.assertEqual(r["fixture_attempts_started"],1)

    def test_signature_domain_and_cross_profile_replay(self):
        s=self.s
        with self.assertRaises(Rejected):
            self.execute(s=s,disposition=sign(s))
        legacy=[Reply(200,b"{}")]*8
        with self.assertRaises(Rejected):
            execute_fixture(s,wire_sign(s),REV,self.root,legacy)
        self.assertFalse(list(self.root.iterdir()))
        self.execute(s=s,first=b"HTTP/1.1 403 Forbidden\r\n\r\n")
        with self.assertRaises(Rejected):
            self.execute(s=s)
        with self.assertRaises(Rejected):
            execute_fixture(s,sign(s),REV,self.root,legacy)

    def test_tampered_signature_budget_and_invalid_fixture(self):
        d=wire_sign(self.s)
        with self.assertRaises(Rejected):
            self.execute(s=self.s,disposition=replace(d,total_ms=d.total_ms-1))
        with self.assertRaises(Rejected):
            self.execute(s=self.s,change={"response":b"x"*(MAX_HEADER+MAX_BODY+2)})
        self.assertFalse(list(self.root.iterdir()))


if __name__ == "__main__":
    unittest.main()
