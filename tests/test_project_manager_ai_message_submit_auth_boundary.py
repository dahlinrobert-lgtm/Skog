"""AB01–AB18: offline trust-boundary and authority-confusion rehearsal."""
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_manager_ai_message_submit_auth_boundary as A
from project_manager_ai_message_broker_custody import canonical, digest
from project_manager_ai_message_submit_fixture import (
    ACTOR, OWNER, SESSION, GRANT, GRANT_HASH, GRANT_ID, REQUEST, DRAFT,
)


def receipts():
    common = {"schema": "mock-auth-boundary-v1", "audience": A.AUDIENCE,
              "actor": ACTOR, "session": SESSION, "grant_hash": GRANT_HASH,
              "grant_id": GRANT_ID, "request_id": REQUEST,
              "payload_sha256": GRANT.payload_sha256,
              "issued": 105, "expires": 155, "epoch": 1}
    actor = {**common, "kind": "actor_session", "issuer": A.ACTOR_ISSUER,
             "subject": ACTOR, "role": "mock-reserve"}
    pin = digest(canonical(actor))
    owner = {**common, "kind": "owner_approval", "issuer": A.OWNER_ISSUER,
             "subject": OWNER, "approved": True, "actor_receipt_sha256": pin}
    model = {**common, "kind": "model_attestation", "issuer": A.MODEL_ISSUER,
             "subject": A.MODEL, "workspace": A.WORKSPACE, "actor_receipt_sha256": pin}
    return actor, owner, model


def request(**changes):
    return json.dumps({"grant_id": GRANT_ID, "request_id": REQUEST,
                       "draft": DRAFT, **changes}).encode()


class AuthBoundaryTest(unittest.TestCase):
    def call(self, *, change=None, raw=None, override=None, ctx=None, declared=A.MODEL,
             pins=None, repin=True):
        objs = list(receipts())
        if change:
            i, fields = change
            objs[i].update(fields)
        wires = [canonical(o) for o in objs]
        # Mutations may have fresh hypothetical pins; semantic checking must still deny.
        if override:
            i, value = override
            wires[i] = value
        if pins is None:
            sources = wires if repin else [canonical(o) for o in receipts()]
            pins = A.Pins(*[digest(x) if type(x) is bytes else None for x in sources])
        r = A.inspect(request() if raw is None else raw, *wires, pins,
                      A.Context(110, 1) if ctx is None else ctx, declared)
        self.assertEqual(r.status, "HOLD")
        self.assertEqual(r.actual_github_calls, 0)
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(r, flag), False)
        return r

    def reject(self, **kw):
        self.assertFalse(self.call(**kw).synthetic_binding_match)

    def test_AB01_exact_binding_inert(self):
        with patch("socket.socket", side_effect=AssertionError), patch("subprocess.Popen", side_effect=AssertionError):
            r = self.call()
        self.assertTrue(r.synthetic_binding_match)
        self.assertEqual(r.model_evidence, "fixture_bound")

    def test_AB02_model_label_not_provenance(self):
        r = self.call(override=(2, None))
        self.assertEqual(r.reason, "model_evidence_missing")
        self.assertEqual(r.model_evidence, "unknown")
        self.assertFalse(r.synthetic_binding_match)

    def test_AB03_malformed_partial_pair(self):
        pins = A.Pins(*[digest(canonical(o)) for o in receipts()])
        self.reject(override=(2, None), pins=pins)
        self.reject(pins=replace(pins, model=None))

    def test_AB04_declaration_conflict(self):
        r = self.call(declared="mock-other-model")
        self.assertEqual(r.reason, "model_declaration_conflict")
        self.assertFalse(r.synthetic_binding_match)
        self.assertTrue(self.call(declared=None).synthetic_binding_match)

    def test_AB05_pin_wrong_even_valid_receipt(self):
        p = A.Pins(*[digest(canonical(o)) for o in receipts()])
        for name in ("actor", "owner", "model"):
            self.reject(pins=replace(p, **{name: "0" * 64}))

    def test_AB06_cross_issuer_audience_kind(self):
        for i in range(3):
            for fields in ({"issuer": "mock-other"}, {"audience": "mock-other"},
                           {"kind": "wrong"}):
                self.reject(change=(i, fields))

    def test_AB07_subject_role_and_owner_confusion(self):
        self.reject(change=(0, {"subject": OWNER}))
        self.reject(change=(0, {"role": "main_ai"}))
        self.reject(change=(1, {"subject": ACTOR}))
        self.reject(change=(1, {"approved": 1}))
        self.reject(change=(1, {"approved": False}))

    def test_AB08_exact_grant_request_payload_session(self):
        for i in range(3):
            for field in ("grant_hash", "grant_id", "request_id", "payload_sha256", "session", "actor"):
                self.reject(change=(i, {field: "other"}))

    def test_AB09_cross_receipt_join(self):
        for i in (1, 2):
            self.reject(change=(i, {"actor_receipt_sha256": "0"*64}))
        # A still-fresh actor receipt cannot be silently swapped under old approvals.
        self.reject(change=(0, {"issued": 104}))

    def test_AB10_model_workspace(self):
        self.reject(change=(2, {"subject": "mock-other"}))
        self.reject(change=(2, {"workspace": "default"}))

    def test_AB11_expiry_and_future_boundary(self):
        for i in range(3):
            for fields in ({"expires": 110}, {"issued": 111}, {"expires": 400},
                           {"issued": 99}, {"expires": 166}, {"issued": True}):
                self.reject(change=(i, fields))

    def test_AB12_epoch_and_clock(self):
        for c in (A.Context(110, 2), A.Context(110, True), A.Context(400, 1),
                  A.Context(99, 1), A.Context(True, 1)):
            self.reject(ctx=c)
        for i in range(3):
            self.reject(change=(i, {"epoch": True}))
            self.reject(change=(i, {"epoch": 2}))

    def test_AB13_stop_and_revoke(self):
        for c in (A.Context(110, 1, revoked=True), A.Context(110, 1, stopped=True)):
            self.assertEqual(self.call(ctx=c).reason, "stop_or_revoke")
        self.reject(ctx=A.Context(110, 1, revoked=0))
        self.reject(ctx=A.Context(110, 1, stopped=None))

    def test_AB14_untrusted_route_and_scope_fields(self):
        for k in ("issuer", "audience", "credential", "model", "repo", "operation", "branch"):
            self.reject(raw=request(**{k: "mock-extra"}))
        self.reject(raw=request(draft=DRAFT + "x"))
        self.reject(raw=request(request_id="other"))
        self.reject(raw=request(draft={"text": DRAFT}))

    def test_AB15_receipt_schema_and_canonical_encoding(self):
        for i in range(3):
            self.reject(change=(i, {"extra": "value"}))
            wire = canonical(receipts()[i])
            for raw in (b" " + wire, b"\xef\xbb\xbf" + wire,
                        b'{"a":1,"a":2}', b'{"x":NaN}', b"\xff", b"[]" ,
                        b"["*2000+b"]"*2000, b"x"*(A.MAX_RECEIPT_BYTES+1)):
                self.reject(override=(i, raw))

    def test_AB16_request_duplicate_and_wrong_bytes(self):
        for raw in (b'{"draft":"a","draft":"b"}', b'{"x":Infinity}', b"[]",
                    b"\x00", b"\xff", b"["*2000+b"]"*2000):
            self.reject(raw=raw)

    def test_AB17_wrong_receipt_channel(self):
        a, o, m = map(canonical, receipts())
        for i, raw in ((0, o), (1, a), (2, o)):
            self.reject(override=(i, raw))

    def test_AB18_replay_not_consumption_or_authority(self):
        first, second = self.call(), self.call()
        self.assertEqual(first, second)
        self.assertTrue(first.synthetic_binding_match)
        self.assertLessEqual(first.actual_github_calls, 0)


if __name__ == "__main__":
    unittest.main()
