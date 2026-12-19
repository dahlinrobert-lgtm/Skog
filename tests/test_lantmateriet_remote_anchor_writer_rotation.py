"""Actual provider-process rotation, retired-key and durable boundary tests."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash,_json
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_own
from scripts.lantmateriet_remote_anchor_generation_fence import FencedAnchorService
from scripts.lantmateriet_remote_anchor_writer_rotation import (
    CAS,ROTATE,RECEIPT,RotatingWriterService,provision,possession_bytes,
)

# Public synthetic test keys; no production key material.
OLD = Ed25519PrivateKey.from_private_bytes(b"\x71"*32)
NEW = Ed25519PrivateKey.from_private_bytes(b"\x72"*32)
THIRD = Ed25519PrivateKey.from_private_bytes(b"\x73"*32)
FENCER = Ed25519PrivateKey.from_private_bytes(b"\x74"*32)
SERVICE = Ed25519PrivateKey.from_private_bytes(b"\x75"*32)
SID = "1"*64
NOW = 1797638400
MODULE = "scripts.lantmateriet_remote_anchor_writer_rotation"


def service(path,*,now=NOW):
    return RotatingWriterService(path,service_id=SID,writer_key=_own(OLD),
                                fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:now)


def make(s,op,nonce,*,writer=OLD,new=NEW,signer=None,proof_signer=None,**extra):
    state = s.status()
    signer = signer or (writer if op=="CAS" else FENCER)
    b = {"scope":s.scope,"issuer":_hash(_own(signer)),"audience":_hash(_own(SERVICE)),
         "op":op,"nonce":nonce,"issued":NOW,"expires":NOW+30,
         "generation":state.generation,"next_generation":None if op=="CAS" else state.generation+1,
         "before":list(state.head),"after":[state.head[0]+1,"a"*64] if op=="CAS" else None,
         "writer":_hash(state.writer_key),"next_writer":None if op=="CAS" else _own(new).hex(),
         "next_proof":None}
    b.update(extra)
    if op=="ROTATE" and b["next_proof"] is None:
        b["next_proof"] = (proof_signer or new).sign(possession_bytes(b)).hex()
    return _frame(b,signer,CAS if op=="CAS" else ROTATE)


def delayed_old(path,ready,go,output):
    s = service(path)
    ready.set()
    if not go.wait(10):
        os._exit(90)
    # Deliberately learn CURRENT generation/head/writer after rotation, then
    # issue a new signature with the old private fixture key.
    raw = make(s,"CAS","a"*32,writer=OLD)
    try:
        s.dispatch(raw)
        output.put("APPLIED")
    except ActivationRejected:
        output.put("DENIED")


def race(path,raw,barrier,output):
    s = service(path)
    barrier.wait(timeout=10)
    try:
        s.dispatch(raw)
        output.put("APPLIED")
    except ActivationRejected:
        output.put("DENIED")


def crash(path,raw,when):
    s = service(path)
    append = s._append
    if when=="before":
        def fail(*args):
            append(*args)
            os._exit(81)
        s._append = fail
    s.dispatch(raw)
    os._exit(82)


class WriterRotationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/"provider.sqlite"
        provision(self.path,service_id=SID,writer_key=_own(OLD),
                  fence_key=_own(FENCER),service_key=_own(SERVICE))
        self.s = service(self.path)
        self.before = self.s.status().head

    def send(self,op,nonce,**kw):
        raw = make(self.s,op,nonce,**kw)
        r = _open(self.s.dispatch(raw),SERVICE.public_key(),RECEIPT)
        self.assertEqual(r["request_sha256"],_hash(raw))
        self.assertTrue(r["hold"])
        self.assertFalse(r["release"])
        return r

    def deny(self,raw,svc=None):
        s = svc or self.s
        before = s.status()
        with self.assertRaises(ActivationRejected):
            s.dispatch(raw)
        self.assertEqual(s.status(),before)

    def test_exact_rotation_and_current_writer(self):
        old = make(self.s,"CAS","a"*32)
        r = self.send("ROTATE","b"*32)
        self.assertEqual((r["generation"],r["head"],r["writer"],r["retired_writer"]),
                         (2,list(self.before),_hash(_own(NEW)),_hash(_own(OLD))))
        self.deny(old)
        self.deny(make(self.s,"CAS","c"*32,writer=OLD))
        r = self.send("CAS","d"*32,writer=NEW)
        self.assertEqual((r["generation"],r["head"],r["writer"]),(2,[1,"a"*64],_hash(_own(NEW))))

    def test_new_writer_before_rotation_denied(self):
        self.deny(make(self.s,"CAS","a"*32,writer=NEW))

    def test_real_delayed_worker_forges_fresh_current_token_denied(self):
        ctx = mp.get_context("spawn")
        ready,go,output = ctx.Event(),ctx.Event(),ctx.Queue()
        p = ctx.Process(target=delayed_old,args=(self.path,ready,go,output))
        p.start()
        try:
            self.assertTrue(ready.wait(8))
            self.send("ROTATE","b"*32)
            go.set()
            self.assertEqual(output.get(timeout=8),"DENIED")
            self.assertEqual(self.s.status().head,self.before)
        finally:
            go.set()
            p.join(10)
            try:
                self.assertEqual(p.exitcode,0)
            finally:
                if p.is_alive():
                    p.kill()
                    p.join(5)
                p.close()
                output.close()
                output.join_thread()

    def race_two(self,one,two):
        ctx = mp.get_context("spawn")
        barrier,output = ctx.Barrier(2),ctx.Queue()
        children = [ctx.Process(target=race,args=(self.path,raw,barrier,output)) for raw in (one,two)]
        for p in children:
            p.start()
        try:
            self.assertCountEqual([output.get(timeout=12),output.get(timeout=12)],["APPLIED","DENIED"])
        finally:
            for p in children:
                p.join(10)
                if p.is_alive():
                    p.kill()
                    p.join(5)
                p.close()
            output.close()
            output.join_thread()

    def test_real_concurrent_rotation_and_old_cas(self):
        self.race_two(make(self.s,"CAS","a"*32),make(self.s,"ROTATE","b"*32))
        s = self.s.status()
        self.assertEqual(s.event_count,1)
        self.assertIn((s.generation,s.head[0]),((1,1),(2,0)))

    def test_real_competing_rotations_exact_one_key(self):
        self.race_two(make(self.s,"ROTATE","a"*32),make(self.s,"ROTATE","b"*32,new=THIRD))
        s = self.s.status()
        self.assertEqual(s.generation,2)
        self.assertIn(s.writer_key,(_own(NEW),_own(THIRD)))
        rejected = THIRD if s.writer_key==_own(NEW) else NEW
        self.deny(make(self.s,"CAS","c"*32,writer=rejected))

    def test_restart_and_retired_key_never_reused(self):
        raw = make(self.s,"ROTATE","a"*32)
        self.s.dispatch(raw)
        self.s = service(self.path)
        self.deny(raw)
        self.deny(make(self.s,"CAS","b"*32,writer=OLD))
        self.deny(make(self.s,"ROTATE","c"*32,new=OLD))
        self.deny(make(self.s,"ROTATE","c"*32,new=NEW))
        self.send("ROTATE","d"*32,new=THIRD)
        self.s = service(self.path)
        self.deny(make(self.s,"CAS","e"*32,writer=NEW))
        self.deny(make(self.s,"ROTATE","f"*32,new=OLD))
        self.send("CAS","1"*32,writer=THIRD)

    def test_writer_cannot_rotate_and_admin_cannot_cas(self):
        self.deny(make(self.s,"ROTATE","a"*32,signer=OLD))
        self.deny(make(self.s,"CAS","b"*32,signer=FENCER))
        self.deny(make(self.s,"CAS","c"*32,next_writer=_own(NEW).hex()))
        self.deny(make(self.s,"CAS","d"*32,next_proof="0"*128))

    def test_wrong_and_missing_possession_proof(self):
        self.deny(make(self.s,"ROTATE","a"*32,proof_signer=THIRD))
        self.deny(make(self.s,"ROTATE","b"*32,next_proof=""))
        self.deny(make(self.s,"ROTATE","c"*32,next_proof="0"*128))

    def test_possession_bound_to_exact_intent(self):
        raw = make(self.s,"ROTATE","a"*32)
        original = _json(raw)["body"]
        for field,value in (("nonce","b"*32),("expires",NOW+29),
                            ("next_writer",_own(THIRD).hex())):
            altered = dict(original,**{field:value})
            self.deny(_frame(altered,FENCER,ROTATE))

    def test_new_key_cannot_alias_fence_or_service(self):
        self.deny(make(self.s,"ROTATE","a"*32,new=FENCER))
        self.deny(make(self.s,"ROTATE","b"*32,new=SERVICE))

    def test_wrong_scope_writer_and_generation(self):
        for extra in ({"scope":"f"*64},{"writer":"f"*64},{"generation":True},
                      {"next_generation":3},{"before":[0,"f"*64]},{"after":[1,"a"*64]}):
            b = dict(_json(make(self.s,"ROTATE","a"*32))["body"],**extra)
            b["next_proof"] = NEW.sign(possession_bytes(b)).hex()
            self.deny(_frame(b,FENCER,ROTATE))

    def real_crash(self,raw,when):
        p = mp.get_context("spawn").Process(target=crash,args=(self.path,raw,when))
        p.start()
        p.join(15)
        try:
            self.assertEqual(p.exitcode,81 if when=="before" else 82)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def test_rotation_crash_before_commit_no_key_change(self):
        self.real_crash(make(self.s,"ROTATE","a"*32),"before")
        s = service(self.path)
        self.assertEqual((s.status().generation,s.status().writer_key,s.status().event_count),(1,_own(OLD),0))

    def test_rotation_crash_after_commit_retires_old_key(self):
        raw = make(self.s,"ROTATE","a"*32)
        self.real_crash(raw,"after")
        self.s = service(self.path)
        self.assertEqual(self.s.status().writer_key,_own(NEW))
        self.deny(raw)
        self.deny(make(self.s,"CAS","b"*32,writer=OLD))
        self.send("CAS","c"*32,writer=NEW)

    def test_cas_crash_after_commit_new_key_replay_denied(self):
        self.send("ROTATE","a"*32)
        raw = make(self.s,"CAS","b"*32,writer=NEW)
        self.real_crash(raw,"after")
        self.s = service(self.path)
        self.assertEqual(self.s.status().head,(1,"a"*64))
        self.deny(raw)

    def test_cas_crash_before_commit_new_key_no_change(self):
        self.send("ROTATE","a"*32)
        self.real_crash(make(self.s,"CAS","b"*32,writer=NEW),"before")
        self.assertEqual(service(self.path).status().head,self.before)

    def test_corrupt_validly_signed_receipt_denies_reopen(self):
        self.send("ROTATE","a"*32)
        with sqlite3.connect(self.path) as db:
            raw = db.execute("SELECT receipt FROM event WHERE seq=1").fetchone()[0]
            b = _json(raw)["body"]
            b["writer"]=_hash(_own(OLD))
            db.execute("UPDATE event SET receipt=? WHERE seq=1",(_frame(b,SERVICE,RECEIPT),))
        with self.assertRaises(ActivationRejected):
            service(self.path)

    def test_legacy_constructor_cannot_open_rotating_store(self):
        with self.assertRaises(ActivationRejected):
            FencedAnchorService(self.path,service_id=SID,writer_key=_own(OLD),
                                fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:NOW)
        self.assertEqual(self.s.status().event_count,0)

    def test_restart_configuration_cannot_replace_initial_writer(self):
        self.send("ROTATE","a"*32)
        with self.assertRaises(ActivationRejected):
            RotatingWriterService(self.path,service_id=SID,writer_key=_own(NEW),
                                  fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:NOW)

    def test_clock_expiry_and_replay_nonce_across_rotation(self):
        raw = make(self.s,"ROTATE","a"*32)
        self.deny(raw,service(self.path,now=NOW+30))
        self.s.dispatch(raw)
        self.deny(make(self.s,"CAS","a"*32,writer=NEW))
        self.deny(make(self.s,"CAS","b"*32,writer=NEW,issued=NOW-1),
                  service(self.path,now=NOW-1))

    def test_capacity_denies_further_attempts(self):
        with patch(MODULE+".MAX_EVENTS",1):
            self.send("ROTATE","a"*32)
            self.deny(make(self.s,"CAS","b"*32,writer=NEW))

    def test_whole_store_rollback_negative_control(self):
        old = self.root/"old.sqlite"
        with sqlite3.connect(self.path) as db,sqlite3.connect(old) as dst:
            db.backup(dst)
        self.send("ROTATE","a"*32)
        os.replace(old,self.path)
        # Rollback removes the historical retirement. No dispatch in control.
        self.assertEqual(service(self.path).status().writer_key,_own(OLD))


if __name__=="__main__":
    unittest.main()
