"""Actual multi-process atomic CAS/fence ordering and crash/restart tests."""
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash,_json
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_own
from scripts.lantmateriet_remote_anchor_generation_fence import (
    CAS,FENCE,RECEIPT,FencedAnchorService,provision,
)

# Public synthetic fixture keys, no operational authority.
WRITER = Ed25519PrivateKey.from_private_bytes(b"\x61"*32)
FENCER = Ed25519PrivateKey.from_private_bytes(b"\x62"*32)
SERVICE = Ed25519PrivateKey.from_private_bytes(b"\x63"*32)
SID = "1"*64
NOW = 1797638400
MODULE = "scripts.lantmateriet_remote_anchor_generation_fence"


def service(path,*,now=NOW):
    return FencedAnchorService(path,service_id=SID,writer_key=_own(WRITER),
                               fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:now)


def request(s,op,nonce,*,generation=None,before=None,after=None,issued=NOW,key=None,**extra):
    state = s.status()
    generation = state.generation if generation is None else generation
    before = state.head if before is None else before
    signer = key or (WRITER if op=="CAS" else FENCER)
    domain = CAS if op=="CAS" else FENCE
    body = {"scope":s.scope,"issuer":_hash(_own(signer)),"audience":_hash(_own(SERVICE)),
            "op":op,"nonce":nonce,"issued":issued,"expires":issued+30,
            "generation":generation,"next_generation":None if op=="CAS" else generation+1,
            "before":list(before),"after":list(after or (before[0]+1,"a"*64)) if op=="CAS" else None}
    body.update(extra)
    return _frame(body,signer,domain)


def race(path,raw,barrier,output):
    s = service(path)
    barrier.wait(timeout=10)
    try:
        s.dispatch(raw)
        output.put("APPLIED")
    except ActivationRejected:
        output.put("DENIED")


def delayed(path,raw,ready,go,output):
    s = service(path)
    ready.set()
    if not go.wait(10):
        os._exit(90)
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


class GenerationFenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/"service.sqlite"
        provision(self.path,service_id=SID,writer_key=_own(WRITER),
                  fence_key=_own(FENCER),service_key=_own(SERVICE))
        self.s = service(self.path)
        self.before = self.s.status().head

    def send(self,op,nonce,**kwargs):
        raw = request(self.s,op,nonce,**kwargs)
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

    def join(self,p):
        p.join(15)
        try:
            self.assertEqual(p.exitcode,0)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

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

    def test_exact_fence_without_head_change_and_new_cas(self):
        old = request(self.s,"CAS","a"*32)
        r = self.send("FENCE","b"*32)
        self.assertEqual((r["generation"],r["head"],r["result"]),(2,list(self.before),"FENCED_KEEP_HOLD"))
        self.deny(old)
        r = self.send("CAS","c"*32)
        self.assertEqual((r["generation"],r["head"],r["result"]),(2,[1,"a"*64],"APPLIED_KEEP_HOLD"))

    def test_real_delayed_pre_fence_request_same_head_denied(self):
        ctx = mp.get_context("spawn")
        ready,go,output = ctx.Event(),ctx.Event(),ctx.Queue()
        p = ctx.Process(target=delayed,args=(self.path,request(self.s,"CAS","a"*32),ready,go,output))
        p.start()
        try:
            self.assertTrue(ready.wait(8))
            self.send("FENCE","b"*32)
            self.assertEqual(self.s.status().head,self.before)
            go.set()
            self.assertEqual(output.get(timeout=8),"DENIED")
            self.assertEqual(self.s.status().event_count,1)
        finally:
            go.set()
            self.join(p)
            output.close()
            output.join_thread()

    def test_cas_first_fence_with_stale_head_denied_then_fresh_fence(self):
        fence = request(self.s,"FENCE","a"*32)
        self.send("CAS","b"*32)
        self.deny(fence)
        r = self.send("FENCE","c"*32)
        self.assertEqual(r["head"],[1,"a"*64])
        self.assertEqual(r["generation"],2)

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
                self.join(p)
            output.close()
            output.join_thread()

    def test_real_concurrent_fence_and_cas_one_winner(self):
        self.race_two(request(self.s,"CAS","a"*32),request(self.s,"FENCE","b"*32))
        s = self.s.status()
        self.assertEqual(s.event_count,1)
        self.assertIn((s.generation,s.head[0]),((1,1),(2,0)))

    def test_real_concurrent_duplicate_one_winner(self):
        raw = request(self.s,"CAS","a"*32)
        self.race_two(raw,raw)
        self.assertEqual(self.s.status().head,(1,"a"*64))

    def test_real_concurrent_two_fences_one_winner(self):
        self.race_two(request(self.s,"FENCE","a"*32),request(self.s,"FENCE","b"*32))
        self.assertEqual(self.s.status().generation,2)

    def test_restart_rejects_replayed_and_stale_generation(self):
        old = request(self.s,"CAS","a"*32)
        fence = request(self.s,"FENCE","b"*32)
        self.s.dispatch(fence)
        self.s = service(self.path)
        self.deny(old)
        self.deny(fence)
        self.deny(request(self.s,"CAS","b"*32)) # nonce replay, current generation
        self.send("CAS","c"*32)

    def test_fence_death_before_commit_no_generation_advance(self):
        raw = request(self.s,"FENCE","a"*32)
        self.real_crash(raw,"before")
        reopened = service(self.path)
        self.assertEqual((reopened.status().generation,reopened.status().event_count),(1,0))
        # No retry asserted; independent read-only diagnostic only.

    def test_fence_death_after_commit_denies_old_worker(self):
        old = request(self.s,"CAS","a"*32)
        raw = request(self.s,"FENCE","b"*32)
        self.real_crash(raw,"after")
        self.s = service(self.path)
        self.assertEqual(self.s.status().generation,2)
        self.deny(old)
        self.deny(raw)

    def test_cas_death_before_commit_no_write(self):
        self.real_crash(request(self.s,"CAS","a"*32),"before")
        self.assertEqual(service(self.path).status().head,self.before)

    def test_cas_death_after_commit_replay_denied(self):
        raw = request(self.s,"CAS","a"*32)
        self.real_crash(raw,"after")
        self.s = service(self.path)
        self.assertEqual(self.s.status().head,(1,"a"*64))
        self.deny(raw)

    def test_role_separation_no_fence_by_writer_or_cas_by_fencer(self):
        self.deny(request(self.s,"FENCE","a"*32,key=WRITER))
        self.deny(request(self.s,"CAS","b"*32,key=FENCER))
        # Even the correct writer signature under the CAS domain cannot say FENCE.
        raw = request(self.s,"CAS","c"*32)
        body = _json(raw)["body"]
        body["op"]="FENCE"
        self.deny(_frame(body,WRITER,CAS))

    def test_future_skipped_and_boolean_generation_denied(self):
        for raw in (request(self.s,"CAS","a"*32,generation=2),
                    request(self.s,"FENCE","a"*32,next_generation=3),
                    request(self.s,"FENCE","a"*32,next_generation=True),
                    request(self.s,"CAS","a"*32,generation=True),
                    request(self.s,"CAS","a"*32,next_generation=2)):
            self.deny(raw)

    def test_freshness_sampled_at_dispatch_and_clock_regression(self):
        raw = request(self.s,"CAS","a"*32)
        self.deny(raw,service(self.path,now=NOW+30))
        self.send("FENCE","b"*32)
        self.deny(request(self.s,"CAS","c"*32,issued=NOW-1),service(self.path,now=NOW-1))

    def test_waiting_on_real_transaction_rechecks_freshness(self):
        queued,clock_called = Event(),Event()
        raw = request(self.s,"CAS","a"*32)
        current = [NOW]
        def clock():
            clock_called.set()
            return current[0]
        contender = service(self.path)
        contender.clock = clock
        def call():
            queued.set()
            contender.dispatch(raw)
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.s._transaction():
                future = pool.submit(call)
                self.assertTrue(queued.wait(2))
                self.assertFalse(clock_called.wait(0.1))
                current[0] = NOW+30
            with self.assertRaises(ActivationRejected):
                future.result(timeout=6)
        self.assertTrue(clock_called.is_set())
        self.assertEqual(self.s.status().event_count,0)

    def test_wrong_scope_audience_head_and_signature_denied(self):
        for extra in ({"scope":"f"*64},{"audience":"f"*64},{"before":[0,"f"*64]},
                      {"after":[2,"a"*64]},{"unexpected":True}):
            self.deny(request(self.s,"CAS","a"*32,**extra))
        self.deny(request(self.s,"CAS","a"*32)[:-1]+b" ")
        self.deny(b"x"*2049)

    def test_corrupt_persisted_receipt_denies_reopen(self):
        self.send("FENCE","a"*32)
        with sqlite3.connect(self.path) as db:
            raw = db.execute("SELECT receipt FROM event WHERE seq=1").fetchone()[0]
            body = _json(raw)["body"]
            body["generation"]=1
            db.execute("UPDATE event SET receipt=? WHERE seq=1",(_frame(body,SERVICE,RECEIPT),))
        with self.assertRaises(ActivationRejected):
            service(self.path)

    def test_capacity_fail_closed(self):
        with patch(MODULE+".MAX_EVENTS",1):
            self.send("FENCE","a"*32)
            self.deny(request(self.s,"CAS","b"*32))

    def test_store_replacement_and_no_reprovision(self):
        old = self.root/"old"
        os.replace(self.path,old)
        shutil.copyfile(old,self.path)
        with self.assertRaises(ActivationRejected):
            self.s.status()
        with self.assertRaises(FileExistsError):
            provision(self.path,service_id=SID,writer_key=_own(WRITER),
                      fence_key=_own(FENCER),service_key=_own(SERVICE))

    def test_whole_store_rollback_outside_model_no_dispatch(self):
        old = self.root/"old.sqlite"
        with sqlite3.connect(self.path) as db,sqlite3.connect(old) as dst:
            db.backup(dst)
        self.send("FENCE","a"*32)
        os.replace(old,self.path)
        # No independent retained witness in this isolated provider fixture.
        # Demonstrate limitation without dispatching a stale request.
        self.assertEqual(service(self.path).status().generation,1)

    def test_wrong_identity_and_equal_authorities_denied(self):
        with self.assertRaises(ActivationRejected):
            FencedAnchorService(self.path,service_id="2"*64,writer_key=_own(WRITER),
                                fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:NOW)
        with self.assertRaises(ActivationRejected):
            provision(self.root/"other",service_id=SID,writer_key=_own(WRITER),
                      fence_key=_own(WRITER),service_key=_own(SERVICE))


if __name__=="__main__":
    unittest.main()
