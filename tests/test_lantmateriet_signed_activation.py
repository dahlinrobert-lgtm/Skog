"""Authenticated local fixture: no real identity, storage, network or credentials."""
import dataclasses
import multiprocessing
import os
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import (
    ActivationConflict, ActivationOutcomeUnknown, ActivationRejected, Predecessor,
)
from scripts.lantmateriet_signed_activation import (
    ApprovalDenied, LedgerOutcomeUnknown, SignedRequest, activate_signed_once, provision, request_bytes,
)
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, POINTER

ID = "a"*64
NOW = 1797680000


def key():
    return Ed25519PrivateKey.from_private_bytes(b"\x01"*32)


def pub():
    return key().public_key().public_bytes_raw()


def request(approval, nonce="1"*32):
    return SignedRequest(ID,nonce,NOW-1,NOW+60,approval)


def invoke(store, req, path, *, signature=None, public=None, clock=lambda:NOW):
    sig = key().sign(request_bytes(store,req)) if signature is None else signature
    return activate_signed_once(store,req,sig,path=path,ledger_id=ID,
                                trusted_key=pub() if public is None else public,clock=clock)


def crash_after_cas(path, marker):
    store = VersionStore()
    a = prepare(store)
    def crash():
        # Marker is test-only evidence that fake CAS committed before exit.
        with open(marker,"xb") as f:
            f.write(store.store[POINTER].raw)
            f.flush()
            os.fsync(f.fileno())
        os._exit(79)
    store.after_write = crash
    invoke(store,request(a),path)


def crash_before_cas(path):
    store = VersionStore()
    a = prepare(store)
    store.override = lambda *_: os._exit(78)
    invoke(store,request(a),path)


class SignedActivationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"approval.sqlite"
        provision(self.path,ledger_id=ID,trusted_key=pub())
        self.store = VersionStore()
        self.a = prepare(self.store)
        self.r = request(self.a)
        self.store.reads.clear()

    def rows(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("""SELECT r.nonce,o.state FROM reservation r
                                 LEFT JOIN outcome o ON r.nonce=o.nonce ORDER BY r.nonce""").fetchall()

    def test_signed_create_and_distinct_update_replay_blocked_after_reopen(self):
        first = invoke(self.store,self.r,self.path)
        self.assertEqual(self.rows(),[(self.r.nonce,"VERIFIED")])
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,self.path)
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,request(self.a,"2"*32),self.path)
        b = prepare(self.store,"v2",Predecessor("v1",first["pointer_sha256"],first["committed_etag"]))
        result = invoke(self.store,request(b,"3"*32),self.path)
        self.assertEqual(result["pointer"]["delivery_id"],"v2")
        self.assertEqual(len(self.store.writes),2)
        self.assertEqual(self.rows(),[(self.r.nonce,"VERIFIED"),("3"*32,"VERIFIED")])

    def test_reservation_durable_before_first_read_and_binds_message(self):
        from scripts.lantmateriet_pinned_activation import _hash
        message = request_bytes(self.store,self.r)
        sig = key().sign(message)
        def before_read(name, value):
            with closing(sqlite3.connect(self.path)) as db:
                row = db.execute("SELECT request_sha256,signature_sha256 FROM reservation").fetchone()
                self.assertEqual(row,(_hash(message),_hash(sig)))
                self.assertEqual(db.execute("SELECT * FROM outcome").fetchall(),[])
            return value
        self.store.override = before_read
        invoke(self.store,self.r,self.path,signature=sig)
        self.assertEqual(self.rows(),[(self.r.nonce,"VERIFIED")])

    def test_fresh_signature_for_changed_versions_same_delivery_denied(self):
        invoke(self.store,self.r,self.path)
        changed = prepare(self.store)
        self.assertNotEqual(changed,self.a)
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,request(changed,"8"*32),self.path)
        self.assertEqual(len(self.store.writes),1)

    def test_signature_covers_every_pin_nonce_and_expiry(self):
        sig = key().sign(request_bytes(self.store,self.r))
        other = prepare(self.store,"v2")
        for case, changed in zip(('changed_nonce', 'changed_expiry', 'changed_custody', 'changed_manifest_version'),
                    (dataclasses.replace(self.r,nonce="2"*32),
                        dataclasses.replace(self.r,expires_at=NOW+61),
                        dataclasses.replace(self.r,custody=other),
                        dataclasses.replace(self.r,custody=dataclasses.replace(self.a,
                            manifest=dataclasses.replace(self.a.manifest,version_id="2026-12-19T12:00:00.9999999Z")))), strict=True):
            with self.subTest(case=case):
                with self.assertRaises(ApprovalDenied):
                    invoke(self.store,changed,self.path,signature=sig)
        self.assertEqual(self.rows(),[])
        self.assertEqual(self.store.writes,[])

    def test_wrong_key_domain_and_expired_or_future_approval_denied(self):
        for sig in (Ed25519PrivateKey.generate().sign(request_bytes(self.store,self.r)),
                    key().sign(b"another-domain"+request_bytes(self.store,self.r)),b"short"):
            with self.assertRaises(ApprovalDenied):
                invoke(self.store,self.r,self.path,signature=sig)
        for t in (NOW-2,NOW+60,True):
            with self.assertRaises(ApprovalDenied):
                invoke(self.store,self.r,self.path,clock=lambda:t)
        self.assertEqual(self.store.reads,[])
        self.assertEqual(self.rows(),[])

    def test_expiry_during_preflight_denies_dispatch_and_holds(self):
        times = iter((NOW,NOW,NOW+60))
        with self.assertRaises(ActivationOutcomeUnknown):
            invoke(self.store,self.r,self.path,clock=lambda:next(times))
        self.assertEqual(self.store.writes,[])
        self.assertEqual(self.rows(),[(self.r.nonce,"UNKNOWN")])

    def test_definite_conflict_and_rejection_consume_without_retry(self):
        self.store.before_write = lambda: self.store.put(POINTER,b"winner")
        with self.assertRaises(ActivationConflict):
            invoke(self.store,self.r,self.path)
        self.assertEqual(len(self.store.writes),1)
        self.assertEqual(self.rows(),[(self.r.nonce,"CONFLICT")])
        b = prepare(self.store,"v2")
        with self.assertRaises(ActivationRejected):
            invoke(self.store,request(b,"2"*32),self.path)
        self.assertEqual(self.rows(),[(self.r.nonce,"CONFLICT"),("2"*32,"REJECTED")])
        self.assertEqual(len(self.store.writes),1)

    def test_unknown_blocks_new_signed_delivery_not_just_nonce(self):
        self.store.unknown = True
        with self.assertRaises(ActivationOutcomeUnknown):
            invoke(self.store,self.r,self.path)
        b = prepare(self.store,"v2")
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,request(b,"2"*32),self.path)
        self.assertEqual(self.rows(),[(self.r.nonce,"UNKNOWN")])
        self.assertEqual(len(self.store.writes),1)

    def test_actual_process_death_before_and_after_cas_persists_hold(self):
        ctx = multiprocessing.get_context("spawn")
        for case, (fn,exitcode) in zip(('before_cas', 'after_cas'),
                    ((crash_before_cas,78),(crash_after_cas,79)), strict=True):
            with self.subTest(case=case):
                path = Path(self.temp.name)/f"crash-{exitcode}.sqlite"
                marker = Path(self.temp.name)/f"marker-{exitcode}"
                provision(path,ledger_id=ID,trusted_key=pub())
                args = (path,marker) if exitcode==79 else (path,)
                proc = ctx.Process(target=fn,args=args)
                proc.start()
                proc.join(10)
                if proc.is_alive():
                    proc.kill()
                    proc.join()
                    self.fail("crash fixture timeout")
                self.assertEqual(proc.exitcode,exitcode)
                self.assertEqual(marker.exists(),exitcode==79)
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT nonce FROM reservation").fetchall(),[(self.r.nonce,)])
                    self.assertEqual(db.execute("SELECT * FROM outcome").fetchall(),[])
                b = prepare(self.store,"v2")
                with self.assertRaises(ApprovalDenied):
                    invoke(self.store,request(b,"4"*32),path)
        self.assertEqual(self.store.writes,[])

    def test_concurrent_same_intent_only_one_cas(self):
        other = VersionStore()
        a2 = prepare(other)
        self.assertEqual(a2,self.a)
        barrier=threading.Barrier(2)
        def run(store,req):
            barrier.wait(timeout=5)
            try:
                invoke(store,req,self.path)
                return "verified"
            except ApprovalDenied:
                return "denied"
        with ThreadPoolExecutor(max_workers=2) as pool:
            one=pool.submit(run,self.store,self.r)
            two=pool.submit(run,other,request(a2,"2"*32))
            self.assertCountEqual([one.result(timeout=10),two.result(timeout=10)],["verified","denied"])
        self.assertEqual(len(self.store.writes)+len(other.writes),1)

    def test_missing_ledger_wrong_authority_and_trigger_fail_closed(self):
        missing=Path(self.temp.name)/"missing.sqlite"
        with self.assertRaises(LedgerOutcomeUnknown):
            invoke(self.store,self.r,missing)
        self.assertFalse(missing.exists())
        wrong=Path(self.temp.name)/"wrong.sqlite"
        provision(wrong,ledger_id="b"*64,trusted_key=pub())
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,wrong)
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TRIGGER sneaky BEFORE INSERT ON reservation BEGIN SELECT RAISE(IGNORE); END")
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,self.path)
        self.assertEqual(self.store.reads,[])
        self.assertEqual(self.store.writes,[])

    def test_outcome_persistence_failure_leaves_pending_and_denies_next(self):
        with patch("scripts.lantmateriet_signed_activation._finish",
                   side_effect=LedgerOutcomeUnknown("fixture outcome failure")):
            with self.assertRaises(LedgerOutcomeUnknown):
                invoke(self.store,self.r,self.path)
        self.assertEqual(self.rows(),[(self.r.nonce,None)])
        self.assertEqual(len(self.store.writes),1)
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,self.path)


if __name__ == "__main__":
    unittest.main()
