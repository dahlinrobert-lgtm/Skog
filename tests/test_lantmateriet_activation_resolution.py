"""Local fenced fixture: separate signer, no network/real identity/remote writes."""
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

from scripts.lantmateriet_activation_reconciliation import observe_unresolved_activation
from scripts.lantmateriet_activation_resolution import (
    ResolutionIntent, observation_sha256, resolution_bytes, resolve_verified_target,
)
from scripts.lantmateriet_pinned_activation import ActivationOutcomeUnknown, Predecessor, Snapshot, _canonical, _hash, _json
from scripts.lantmateriet_pinned_version_custody import _version_pointer_fields
from scripts.lantmateriet_pinned_activation import _pointer_payload
from scripts.lantmateriet_signed_activation import (
    ApprovalDenied, provision, request_bytes,
)
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, POINTER
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke


def resolver():
    return Ed25519PrivateKey.from_private_bytes(b"\x02"*32)


def resolution_pub():
    return resolver().public_key().public_bytes_raw()


def crash_after_fake_cas(store, req, path, marker):
    def crash():
        snap=store.store[POINTER]
        with open(marker,"xb") as f:
            f.write(_canonical({"raw":snap.raw.hex(),"etag":snap.etag}))
            f.flush()
            os.fsync(f.fileno())
        os._exit(81)
    store.after_write=crash
    invoke(store,req,path)


class ResolutionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"fenced.sqlite"
        provision(self.path,ledger_id=ID,trusted_key=pub(),resolution_key=resolution_pub())
        self.store=VersionStore()
        self.a=prepare(self.store)
        self.r=request(self.a)
        self.sig=key().sign(request_bytes(self.store,self.r))

    def observe(self):
        return observe_unresolved_activation(self.store,self.r,self.sig,path=self.path,
                                              ledger_id=ID,trusted_key=pub())

    def decision(self, observation=None,nonce="9"*32):
        obs=observation or self.observe()
        return ResolutionIntent(ID,self.r.nonce,obs.reservation_sha256,
                                observation_sha256(obs),nonce,NOW-1,NOW+30)

    def resolve(self, intent=None, signature=None, public=None, clock=lambda:NOW):
        intent=intent or self.decision()
        sig=resolver().sign(resolution_bytes(intent)) if signature is None else signature
        return resolve_verified_target(self.store,self.r,self.sig,intent,sig,path=self.path,
                ledger_id=ID,trusted_key=pub(),resolution_key=resolution_pub() if public is None else public,clock=clock)

    def unknown(self):
        self.store.unknown=True
        with self.assertRaises(ActivationOutcomeUnknown):
            invoke(self.store,self.r,self.path)
        self.store.unknown=False

    def rows(self,table):
        # Names are test constants.
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(f"SELECT * FROM {table} ORDER BY nonce").fetchall()

    def test_unknown_verified_target_release_append_only_and_next_distinct_activation(self):
        self.unknown()
        before=[self.rows(t) for t in ("reservation","outcome")]
        d=self.decision()
        receipt=self.resolve(d)
        self.assertTrue(receipt.local_fixture_hold_released)
        self.assertFalse(receipt.production_authorized)
        self.assertFalse(receipt.causal_commit_proven)
        self.assertEqual([self.rows(t) for t in ("reservation","outcome")],before)
        self.assertEqual(len(self.rows("resolution")),1)
        self.assertEqual(len(self.store.writes),1)
        with self.assertRaises(ApprovalDenied):
            self.resolve(d)
        with self.assertRaises(ApprovalDenied):
            invoke(self.store,self.r,self.path)
        old=self.store.store[POINTER]
        b=prepare(self.store,"v2",Predecessor("v1",_hash(old.raw),old.etag))
        result=invoke(self.store,request(b,"3"*32),self.path)
        self.assertEqual(result["pointer"]["delivery_id"],"v2")
        self.assertEqual(len(self.store.writes),2)

    def test_process_death_after_fake_cas_releases_local_transaction_not_reservation(self):
        marker=Path(self.temp.name)/"fake-pointer.json"
        ctx=multiprocessing.get_context("spawn")
        proc=ctx.Process(target=crash_after_fake_cas,args=(self.store,self.r,self.path,marker))
        proc.start()
        proc.join(10)
        if proc.is_alive():
            proc.kill()
            proc.join()
            self.fail("crash fixture timeout")
        self.assertEqual(proc.exitcode,81)
        self.assertEqual(len(self.rows("reservation")),1)
        self.assertEqual(self.rows("outcome"),[])
        data=_json(marker.read_bytes())
        self.store.store[POINTER]=Snapshot(bytes.fromhex(data["raw"]),data["etag"])
        self.assertEqual(self.observe().ledger_state,"PENDING")
        self.assertTrue(self.resolve().local_fixture_hold_released)
        self.assertEqual(self.store.writes,[])

    def test_signed_observation_stale_pointer_or_missing_version_denied(self):
        self.unknown()
        d=self.decision()
        current=self.store.store[POINTER]
        self.store.put(POINTER,current.raw)
        with self.assertRaises(ApprovalDenied):
            self.resolve(d)
        self.store.store[POINTER]=current
        p=self.a.package
        del self.store.versions[(p.scope,p.name,p.version_id)]
        with self.assertRaises(ApprovalDenied):
            self.resolve(d)
        self.assertEqual(self.rows("resolution"),[])

    def test_signature_key_domain_and_expiry_rejected(self):
        self.unknown()
        d=self.decision()
        for sig in (key().sign(resolution_bytes(d)),resolver().sign(b"other"+resolution_bytes(d)),b"short"):
            with self.assertRaises(ApprovalDenied):
                self.resolve(d,signature=sig)
        with self.assertRaises(ApprovalDenied):
            self.resolve(d,public=pub(),signature=key().sign(resolution_bytes(d)))
        other=Ed25519PrivateKey.generate()
        with self.assertRaises(ApprovalDenied):
            self.resolve(d,public=other.public_key().public_bytes_raw(),signature=other.sign(resolution_bytes(d)))
        with self.assertRaises(ApprovalDenied):
            self.resolve(d,clock=lambda:NOW+30)
        timing=iter((NOW,NOW,NOW+30))
        with self.assertRaises(ApprovalDenied):
            self.resolve(d,clock=lambda:next(timing))
        self.assertEqual(self.rows("resolution"),[])

    def test_legacy_unfenced_ledger_denied(self):
        self.path=Path(self.temp.name)/"legacy.sqlite"
        provision(self.path,ledger_id=ID,trusted_key=pub())
        self.unknown()
        with self.assertRaises(ApprovalDenied):
            self.resolve()
        self.assertEqual(len(self.store.writes),1)

    def test_absence_cannot_be_released(self):
        with patch("scripts.lantmateriet_signed_activation._activate_fenced",side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                invoke(self.store,self.r,self.path)
        self.assertEqual(self.observe().status,"ABSENT_OBSERVED")
        with self.assertRaises(ApprovalDenied):
            self.resolve()
        self.assertEqual(self.rows("resolution"),[])
        self.assertEqual(self.store.writes,[])

    def test_predecessor_cannot_be_released(self):
        first=invoke(self.store,self.r,self.path)
        b=prepare(self.store,"v2",Predecessor("v1",first["pointer_sha256"],first["committed_etag"]))
        self.r=request(b,"2"*32)
        self.sig=key().sign(request_bytes(self.store,self.r))
        with patch("scripts.lantmateriet_signed_activation._activate_fenced",side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                invoke(self.store,self.r,self.path)
        self.assertEqual(self.observe().status,"PREDECESSOR_OBSERVED")
        with self.assertRaises(ApprovalDenied):
            self.resolve()
        self.assertEqual(self.rows("resolution"),[])
        self.assertEqual(len(self.store.writes),1)

    def test_decision_nonce_cannot_be_reused_for_another_attempt(self):
        self.unknown()
        first=self.decision()
        self.resolve(first)
        old=self.store.store[POINTER]
        b=prepare(self.store,"v2",Predecessor("v1",_hash(old.raw),old.etag))
        self.r=request(b,"2"*32)
        self.sig=key().sign(request_bytes(self.store,self.r))
        self.unknown()
        second=self.decision(nonce=first.decision_nonce)
        with self.assertRaises(ApprovalDenied):
            self.resolve(second)
        self.assertEqual(len(self.rows("resolution")),1)
        self.assertTrue(self.resolve(self.decision(nonce="8"*32)).local_fixture_hold_released)

    def test_delayed_dispatch_cannot_resume_after_resolution(self):
        from scripts.lantmateriet_signed_activation import _activate_fenced
        with patch("scripts.lantmateriet_signed_activation._activate_fenced",side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                invoke(self.store,self.r,self.path)
        # Another fixture writer made exactly this pointer visible. No causal
        # attribution is asserted. Delayed original must be fenced out.
        self.store.put(POINTER,_canonical(_pointer_payload(self.a.activation,_version_pointer_fields(self.a))))
        self.assertTrue(self.resolve().local_fixture_hold_released)
        with self.assertRaises(ApprovalDenied):
            _activate_fenced(self.store,self.r,pub(),self.path,lambda:NOW,
                             request_bytes(self.store,self.r),self.sig)
        self.assertEqual(self.store.writes,[])

    def test_concurrent_dispatch_and_resolution_cannot_overlap(self):
        entered=threading.Event()
        leave=threading.Event()
        def after_write():
            entered.set()
            if not leave.wait(5):
                raise RuntimeError("fixture timeout")
        self.store.after_write=after_write
        def dispatch():
            return invoke(self.store,self.r,self.path)
        with ThreadPoolExecutor(max_workers=2) as pool:
            future=pool.submit(dispatch)
            try:
                self.assertTrue(entered.wait(5))
                d=self.decision()
                # Worker holds write lock; separate read-only observation is
                # possible, but resolution cannot acquire fence until exit.
                started=threading.Event()
                def attempt_release():
                    started.set()
                    return self.resolve(d)
                release=pool.submit(attempt_release)
                self.assertTrue(started.wait(5))
                with self.assertRaises(TimeoutError):
                    release.result(timeout=0.15)
            finally:
                leave.set()
            self.assertEqual(future.result(timeout=10)["status"],"verified_transport_readback")
            with self.assertRaises(ApprovalDenied):
                release.result(timeout=10)
        self.assertEqual(self.rows("resolution"),[])
        self.assertEqual(len(self.store.writes),1)

    def test_pointer_race_inside_fence_denies_resolution(self):
        self.unknown()
        d=self.decision()
        def mutate(name,result):
            self.store.put(POINTER,b"other pointer")
            return result
        self.store.override=mutate
        with self.assertRaises(ApprovalDenied):
            self.resolve(d)
        self.assertEqual(self.rows("resolution"),[])

    def test_concurrent_resolvers_only_one_appends(self):
        self.unknown()
        d=self.decision()
        barrier=threading.Barrier(2)
        def run():
            barrier.wait(timeout=5)
            try:
                self.resolve(d)
                return "released"
            except ApprovalDenied:
                return "denied"
        with ThreadPoolExecutor(max_workers=2) as pool:
            one=pool.submit(run)
            two=pool.submit(run)
            self.assertCountEqual([one.result(timeout=10),two.result(timeout=10)],["released","denied"])
        self.assertEqual(len(self.rows("resolution")),1)
        self.assertEqual(len(self.store.writes),1)


if __name__=="__main__":
    unittest.main()
