"""Actual Azure SDK calls to a terminal network-free test transport."""
import hashlib
import json
import unittest
from unittest.mock import patch
from azure.core.exceptions import ServiceResponseError
from azure.storage.blob import ContainerClient
from scripts.lantmateriet_azure_anchor_sdk_wire import (
    CONTROL, EVIDENCE, CONTROL_NAME, MAX_BYTES, PutGate, WriteSpec,
    WireHold, WireConflict, WireRejected,
)
from tests.test_lantmateriet_pinned_sdk_wire import Wire, STAMP

OLD = "2026-12-20T10:00:00.0000000Z"
NEW = "2026-12-20T10:00:01.0000000Z"
OTHER = "2026-12-20T10:00:02.0000000Z"
INTENT = "anchor/9768/0001/intent.json"
OUTCOME = "anchor/9768/0001/outcome.json"


class AnchorWire(Wire):
    def __init__(self):
        super().__init__()
        self.gate = None
        self.objects = {CONTROL_NAME: (b"old", '"old"', OLD)}
        self.versions = {(CONTROL_NAME, OLD): b"old"}
        self.fault = None
        self.late = None
        self.serial = 0

    def send(self, request, **kwargs):
        raw = request.body
        if hasattr(raw, "read"):
            raw = raw.read(MAX_BYTES+1)
        raw = bytes(raw)
        pairs = [(str(k), str(v)) for k,v in request.headers.items()]
        if self.fault == "strip-condition":
            pairs = [(k,v) for k,v in pairs if not k.lower().startswith("if-")]
        self.calls.append((request.method, request.url, pairs, raw))
        self.gate.before_dispatch(request.method, request.url, pairs, raw)
        s = self.gate.spec
        existing = self.objects.get(s.name)
        status, code = 201, None
        if self.fault == "redirect":
            status = 307
        elif self.fault == "busy":
            status, code = 503, "ServerBusy"
        elif self.fault == "unrelated-conflict":
            status, code = 409, "LeaseAlreadyPresent"
        elif s.expected_etag is None and existing:
            status, code = 409, "BlobAlreadyExists"
        elif s.expected_etag is not None and (not existing or existing[1] != s.expected_etag):
            status, code = 412, "ConditionNotMet"
        if status != 201:
            headers = {"Location": "https://redirect.invalid/never"} if status == 307 else {"x-ms-error-code": code}
            # The same bounded error bytes and headers reach the real SDK.
            body = (b"" if status == 307 else
                    f"<Error><Code>{code}</Code><Message>synthetic</Message></Error>".encode())
            if body:
                headers["Content-Type"] = "application/xml"
            self.gate.accept_response(status, list(headers.items()), body)
            return self.response(request, status, raw=body, headers=headers)
        self.serial += 1
        tag = f'"new-{self.serial}"'
        vid = f"2026-12-20T10:00:{self.serial:02d}.0000000Z"
        candidate = (raw, tag, vid)
        if self.fault == "late":
            self.late = (s.name, candidate)
            raise ServiceResponseError("synthetic response lost before late commit")
        self.objects[s.name] = candidate
        self.versions[s.name, vid] = raw
        if self.fault == "lost":
            raise ServiceResponseError("synthetic response lost after commit")
        hs = {"ETag": tag, "x-ms-version-id": vid, "Last-Modified": STAMP}
        if self.fault == "missing-version":
            del hs["x-ms-version-id"]
        elif self.fault == "same-version":
            hs["x-ms-version-id"] = OLD
        elif self.fault == "same-etag":
            hs["ETag"] = '"old"'
        elif self.fault == "weak-etag":
            hs["ETag"] = 'W/"weak"'
        elif self.fault == "success-body":
            self.gate.accept_response(201, list(hs.items()), b"unexpected")
        elif self.fault == "duplicate-version":
            self.gate.accept_response(201, list(hs.items())+[("X-MS-Version-ID", OTHER)], b"")
        self.gate.accept_response(201, list(hs.items()), b"")
        if self.fault == "sdk-diverges":
            hs["x-ms-version-id"] = OTHER
        return self.response(request, 201, headers=hs)

    def deliver_late(self):
        name, candidate = self.late
        self.objects[name] = candidate
        self.versions[name, candidate[2]] = candidate[0]
        self.late = None


class AnchorSdkWireTests(unittest.TestCase):
    def setUp(self):
        for target in ("socket.getaddrinfo","socket.socket.connect","socket.socket.connect_ex",
                       "requests.sessions.Session.send"):
            guard = patch(target, side_effect=AssertionError("real network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.wire = AnchorWire()
        self.control = ContainerClient("https://control-fixture.invalid", "synthetic-control",
                                       credential=None, transport=self.wire)
        self.evidence = ContainerClient("https://evidence-fixture.invalid", "synthetic-evidence",
                                        credential=None, transport=self.wire)
        self.addCleanup(self.control.close)
        self.addCleanup(self.evidence.close)

    def control_spec(self, raw=b'{"generation":1,"head":"new","writer":"b"}'):
        return WriteSpec(CONTROL_NAME, raw, '"old"', OLD)

    def put(self, spec):
        gate = self.wire.gate = PutGate(spec)
        return gate.put_once(self.control if spec.container_url == CONTROL else self.evidence)

    def test_create_intent_cas_outcome_exact_conditions(self):
        intent = self.put(WriteSpec(INTENT, b'{"intent":"one"}'))
        receipt = self.put(self.control_spec())
        outcome = self.put(WriteSpec(OUTCOME, json.dumps({"version":receipt.version_id,
                                                         "etag":receipt.etag}).encode()))
        self.assertEqual(len(self.wire.calls), 3)
        for index, key in enumerate(("if-none-match","if-match","if-none-match")):
            headers = {k.lower():v for k,v in self.wire.calls[index][2]}
            self.assertEqual(headers[key], '"old"' if index == 1 else "*")
        self.assertEqual(receipt.version_id, self.wire.objects[CONTROL_NAME][2])
        self.assertEqual(receipt.sha256, hashlib.sha256(self.control_spec().raw).hexdigest())
        self.assertEqual({url.split("/")[2] for _,url,_,_ in self.wire.calls},
                         {"control-fixture.invalid", "evidence-fixture.invalid"})
        self.assertEqual(self.wire.versions[CONTROL_NAME, OLD], b"old")
        self.assertEqual(intent.name, INTENT)
        self.assertEqual(outcome.name, OUTCOME)

    def test_evidence_create_conflict(self):
        self.put(WriteSpec(INTENT, b"one"))
        with self.assertRaises(WireConflict):
            self.put(WriteSpec(INTENT, b"two"))
        self.assertEqual(self.wire.objects[INTENT][0], b"one")
        self.assertEqual(len(self.wire.calls), 2)

    def test_stale_cas_412(self):
        self.put(self.control_spec())
        with self.assertRaises(WireConflict):
            self.put(self.control_spec(b"other"))
        self.assertEqual(len(self.wire.calls), 2)

    def assert_hold(self, fault):
        self.wire.fault = fault
        with self.assertRaises(WireHold) as ctx:
            self.put(self.control_spec())
        self.assertNotIsInstance(ctx.exception, WireConflict)
        self.assertEqual(len(self.wire.calls), 1)
        self.assertEqual(self.wire.gate.attempted, 1)
        self.assertEqual(self.wire.sleeps, [])

    def test_no_retry_busy(self): self.assert_hold("busy")
    def test_no_redirect(self): self.assert_hold("redirect")
    def test_no_retry_lost_response(self): self.assert_hold("lost")
    def test_unrelated_conflict_unknown(self): self.assert_hold("unrelated-conflict")
    def test_missing_version_hold(self): self.assert_hold("missing-version")
    def test_same_version_hold(self): self.assert_hold("same-version")
    def test_same_etag_hold(self): self.assert_hold("same-etag")
    def test_weak_etag_hold(self): self.assert_hold("weak-etag")
    def test_duplicate_version_hold(self): self.assert_hold("duplicate-version")
    def test_sdk_receipt_diverges(self): self.assert_hold("sdk-diverges")
    def test_success_body_hold(self): self.assert_hold("success-body")

    def test_late_commit_unknown(self):
        self.assert_hold("late")
        self.assertEqual(self.wire.objects[CONTROL_NAME][2], OLD)
        self.wire.deliver_late()
        self.assertNotEqual(self.wire.objects[CONTROL_NAME][2], OLD)
        self.assertIsNone(self.wire.gate.receipt)
        with self.assertRaises(WireHold):
            self.wire.gate.put_once(self.control)

    def test_wire_missing_condition_rejected_before_forward(self):
        self.assert_hold("strip-condition")
        self.assertEqual(self.wire.gate.forwarded, 0)
        self.assertEqual(self.wire.objects[CONTROL_NAME][2], OLD)

    def test_actual_wire_route_body_guard(self):
        for url, raw in ((CONTROL+"/"+CONTROL_NAME+"?comp=block", self.control_spec().raw),
                         (CONTROL+"/"+CONTROL_NAME, b"wrong")):
            g = PutGate(self.control_spec())
            g.started = True
            headers = [("Content-Length", str(len(raw))), ("x-ms-blob-type", "BlockBlob"),
                       ("x-ms-blob-content-type", "application/json"), ("If-Match", '"old"')]
            with self.assertRaises(WireRejected):
                g.before_dispatch("PUT", url, headers, raw)
            self.assertEqual(g.forwarded, 0)

    def test_one_use(self):
        self.put(self.control_spec())
        with self.assertRaises(WireHold):
            self.wire.gate.put_once(self.control)
        self.assertEqual(len(self.wire.calls), 1)

    def test_wrong_container(self):
        g = PutGate(self.control_spec())
        with self.assertRaises(WireRejected):
            g.put_once(self.evidence)
        self.assertEqual(self.wire.calls, [])

    def test_invalid_specs(self):
        for args in ((CONTROL_NAME,b"x",None,None),(CONTROL_NAME,b"x","*",OLD),
                     (INTENT,b"x",'"old"',OLD),("outside",b"x",None,None),
                     (INTENT,b"x"*(MAX_BYTES+1),None,None),
                     ("anchor/9768/0017/intent.json",b"x",None,None)):
            with self.subTest(args=args[:1]):
                with self.assertRaises(WireRejected):
                    WriteSpec(*args)
        self.assertEqual(self.wire.calls, [])

    def test_guard_rejects_second_dispatch_even_if_sdk_retries(self):
        self.put(self.control_spec())
        g = self.wire.gate
        with self.assertRaises(WireHold):
            g.before_dispatch("PUT", CONTROL+"/"+CONTROL_NAME, [], b"bad")
        self.assertEqual(g.forwarded, 1)


if __name__ == "__main__":
    unittest.main()
