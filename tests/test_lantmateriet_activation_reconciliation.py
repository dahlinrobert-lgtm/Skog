"""Read-only reconciliation of synthetic unresolved activations."""
import dataclasses
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_activation_reconciliation import observe_unresolved_activation
from scripts.lantmateriet_pinned_activation import (
    ActivationOutcomeUnknown, Predecessor, Snapshot, _canonical, _hash, _pointer_payload,
)
from scripts.lantmateriet_pinned_version_custody import _version_pointer_fields
from scripts.lantmateriet_signed_activation import ApprovalDenied, LedgerOutcomeUnknown, provision, request_bytes
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, POINTER
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke


class ObserveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"approval.sqlite"
        provision(self.path,ledger_id=ID,trusted_key=pub())
        self.store = VersionStore()
        self.a = prepare(self.store)
        self.r = request(self.a)

    def signed(self, req=None):
        return key().sign(request_bytes(self.store,req or self.r))

    def observe(self, req=None, signature=None, path=None):
        req = req or self.r
        return observe_unresolved_activation(self.store,req,
            self.signed(req) if signature is None else signature,
            path=self.path if path is None else path,ledger_id=ID,trusted_key=pub())

    def pending(self, req=None, *, commit=False):
        req = req or self.r
        if not commit:
            with patch("scripts.lantmateriet_signed_activation.activate_version_pinned",
                       side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    invoke(self.store,req,self.path)
        else:
            with patch("scripts.lantmateriet_signed_activation._finish",
                       side_effect=LedgerOutcomeUnknown("fixture outcome failure")):
                with self.assertRaises(LedgerOutcomeUnknown):
                    invoke(self.store,req,self.path)

    def unknown(self, req=None):
        self.store.unknown = True
        with self.assertRaises(ActivationOutcomeUnknown):
            invoke(self.store,req or self.r,self.path)

    def check(self, status, *, verified=False, state="PENDING"):
        before=self.path.read_bytes()
        writes=list(self.store.writes)
        r=self.observe()
        self.assertEqual(r.status,status)
        self.assertEqual(r.ledger_state,state)
        self.assertEqual(r.target_bytes_verified,verified)
        self.assertTrue(r.hold_required)
        self.assertFalse(r.causal_commit_proven)
        self.assertFalse(r.noncommit_proven)
        self.assertFalse(r.resolution_authorized)
        self.assertFalse(r.live_readiness_verified)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.store.writes,writes)
        return r

    def test_pending_before_cas_absence_is_not_noncommit(self):
        self.pending()
        self.store.reads.clear()
        r=self.check("ABSENT_OBSERVED")
        self.assertIsNone(r.pointer_etag)
        self.assertEqual(self.store.reads,[])
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,self.path)

    def test_unknown_after_fake_cas_target_exact_bytes_and_no_release(self):
        self.unknown()
        self.store.reads.clear()
        result=self.check("TARGET_OBSERVED_BYTES_VERIFIED",verified=True,state="UNKNOWN")
        self.assertEqual(result.pointer_sha256,_hash(self.store.store[POINTER].raw))
        self.assertEqual(result.pointer_etag,self.store.store[POINTER].etag)
        self.assertEqual(self.store.reads,[(p.scope,p.name,p.version_id,p.size)
                                          for p in (self.a.manifest,self.a.package)])
        b=prepare(self.store,"v2")
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,request(b,"2"*32),self.path)

    def test_pending_after_commit_target_is_observation_not_attribution(self):
        self.pending(commit=True)
        self.check("TARGET_OBSERVED_BYTES_VERIFIED",verified=True)
        # Another coherent revision with exact same pointer bytes is possible.
        self.store.put(POINTER,self.store.store[POINTER].raw)
        self.check("TARGET_OBSERVED_BYTES_VERIFIED",verified=True)

    def test_predecessor_requires_exact_hash_revision_and_identity(self):
        first=invoke(self.store,self.r,self.path)
        b=prepare(self.store,"v2",Predecessor("v1",first["pointer_sha256"],first["committed_etag"]))
        self.r=request(b,"2"*32)
        self.pending()
        self.check("PREDECESSOR_OBSERVED")
        old=self.store.store[POINTER]
        self.store.put(POINTER,old.raw)
        self.check("DIVERGENT_OBSERVED")
        self.store.store[POINTER]=Snapshot(b"changed",old.etag)
        self.check("DIVERGENT_OBSERVED")
        del self.store.store[POINTER]
        self.check("DIVERGENT_OBSERVED")

    def test_target_pointer_present_but_missing_or_corrupt_version_is_unverified(self):
        self.unknown()
        for p in (self.a.manifest,self.a.package):
            k=(p.scope,p.name,p.version_id)
            old=self.store.versions.pop(k)
            self.store.put_version(p.name,old.raw)
            self.check("TARGET_OBSERVED_UNVERIFIED",state="UNKNOWN")
            self.store.versions[k]=dataclasses.replace(old,raw=b"x"*p.size)
            self.check("TARGET_OBSERVED_UNVERIFIED",state="UNKNOWN")
            self.store.versions[k]=old

    def test_pointer_changes_during_full_byte_read_never_positive(self):
        self.pending(commit=True)
        def rotate(name,value):
            self.store.put(POINTER,b"another generation")
            return value
        self.store.override=rotate
        r=self.check("POINTER_CHANGED")
        self.assertIsNone(r.pointer_sha256)

    def test_pointer_error_or_invalid_etag_not_absence(self):
        self.pending()
        with patch.object(self.store,"read_snapshot",side_effect=TimeoutError):
            self.check("OBSERVATION_UNAVAILABLE")
        self.store.store[POINTER]=Snapshot(b"candidate",'W/"weak"')
        self.check("OBSERVATION_UNAVAILABLE")

    def test_unrelated_or_noncanonical_pointer_not_target(self):
        self.pending()
        raw=_canonical(_pointer_payload(self.a.activation,_version_pointer_fields(self.a)))
        self.store.put(POINTER,raw+b" ")
        self.check("DIVERGENT_OBSERVED")
        self.store.put(POINTER,b'{"status":"active","status":"active"}')
        self.check("DIVERGENT_OBSERVED")

    def test_historical_request_authentication_and_reservation_bindings_before_reads(self):
        self.pending()
        with patch.object(self.store,"read_snapshot",side_effect=AssertionError("unexpected read")):
            for field,value in (("reserved_at",NOW+61),("request_sha256","0"*64),
                                ("signature_sha256","0"*64),("pointer_sha256","0"*64)):
                with closing(sqlite3.connect(self.path)) as db:
                    old=db.execute(f"SELECT {field} FROM reservation").fetchone()[0]
                    db.execute(f"UPDATE reservation SET {field}=?",(value,))
                    db.commit()
                with self.assertRaises(ApprovalDenied):
                    self.observe()
                with closing(sqlite3.connect(self.path)) as db:
                    db.execute(f"UPDATE reservation SET {field}=?",(old,))
                    db.commit()
            with self.assertRaises(ApprovalDenied):
                self.observe(signature=bytes(64))
            changed=dataclasses.replace(self.r,expires_at=NOW+61)
            with self.assertRaises(ApprovalDenied):
                self.observe(req=changed)

    def test_missing_ledger_or_reserved_row_and_terminal_outcome_denied_before_reads(self):
        with patch.object(self.store,"read_snapshot",side_effect=AssertionError("unexpected read")):
            with self.assertRaises(ApprovalDenied):
                self.observe(path=Path(self.temp.name)/"missing")
            with self.assertRaises(ApprovalDenied):
                self.observe()
        invoke(self.store,self.r,self.path)
        with patch.object(self.store,"read_snapshot",side_effect=AssertionError("unexpected read")):
            with self.assertRaises(ApprovalDenied):
                self.observe()

    def test_ledger_transition_during_observation_discards_positive_result(self):
        self.pending(commit=True)
        original=self.store.read_snapshot
        def read(name,cap):
            result=original(name,cap)
            with closing(sqlite3.connect(self.path)) as db:
                db.execute("INSERT OR IGNORE INTO outcome VALUES (?,?,?)",
                           (self.r.nonce,"VERIFIED",result.etag))
                db.commit()
            return result
        with patch.object(self.store,"read_snapshot",side_effect=read):
            result=self.observe()
        self.assertEqual(result.status,"LEDGER_CHANGED")
        self.assertTrue(result.hold_required)
        self.assertFalse(result.target_bytes_verified)

    def test_historical_expiry_does_not_authorize_execution(self):
        self.pending()
        # Real current time deliberately irrelevant to read-only historical observation.
        self.check("ABSENT_OBSERVED")
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,self.path,clock=lambda:NOW+100)


if __name__ == "__main__":
    unittest.main()
