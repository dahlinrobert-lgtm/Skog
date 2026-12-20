"""Actual paired-provider rollback, concurrent process and crash rehearsals."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash
from scripts.lantmateriet_remote_head_anchor import _open,_own
from scripts.lantmateriet_reader_head_anchor import HeadAnchor
from scripts.lantmateriet_remote_anchor_writer_rotation import RotatingWriterService,RECEIPT
from scripts.lantmateriet_remote_anchor_provider_witness import WitnessedRotatingWriterService,provision
from tests.test_lantmateriet_remote_anchor_writer_rotation import OLD,NEW,THIRD,FENCER,SERVICE,SID,NOW,make

WID = "9"*64
MODULE = "scripts.lantmateriet_remote_anchor_provider_witness"


def service(base,*,now=NOW):
    return WitnessedRotatingWriterService(base/"provider",base/"witness",witness_id=WID,
                 service_id=SID,writer_key=_own(OLD),fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:now)


def fresh(base):
    provision(base/"provider",base/"witness",witness_id=WID,service_id=SID,
              writer_key=_own(OLD),fence_key=_own(FENCER),service_key=_own(SERVICE))


def backup(src,dst):
    with sqlite3.connect(src) as db,sqlite3.connect(dst) as target:
        db.backup(target)


def crash(base,raw,when):
    s = service(base)
    advance = HeadAnchor.advance
    def fail(self,before,after):
        if when=="before-witness":
            os._exit(81)
        advance(self,before,after)
        if when=="after-witness":
            os._exit(82)
    with patch.object(HeadAnchor,"advance",fail):
        s.dispatch(raw)
    os._exit(83)


def race(base,raw,barrier,output):
    try:
        s = service(base)
        barrier.wait(10)
        s.dispatch(raw)
        output.put("APPLIED")
    except ActivationRejected:
        output.put("DENIED")


class ProviderWitnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        fresh(self.base)
        self.s = service(self.base)

    def send(self,op,nonce,**kw):
        raw = make(self.s,op,nonce,**kw)
        r = _open(self.s.dispatch(raw),SERVICE.public_key(),RECEIPT)
        self.assertEqual(r["request_sha256"],_hash(raw))
        self.assertTrue(r["hold"])
        self.assertFalse(r["release"])
        return r

    def counts(self):
        with sqlite3.connect(self.base/"provider") as db,sqlite3.connect(self.base/"witness") as ad:
            return (db.execute("SELECT COUNT(*) FROM event").fetchone()[0],
                    ad.execute("SELECT COUNT(*) FROM anchor").fetchone()[0])

    def backups(self):
        for name in ("provider","witness"):
            backup(self.base/name,self.base/("old-"+name))

    def restore(self,name):
        os.replace(self.base/("old-"+name),self.base/name)

    def denied(self,raw=None):
        with self.assertRaises((ActivationRejected,FileNotFoundError)):
            service(self.base)
        if raw is not None:
            with self.assertRaises((ActivationRejected,FileNotFoundError)):
                self.s.dispatch(raw)

    def test_exact_paired_history_and_restart(self):
        self.send("CAS","a"*32)
        self.send("ROTATE","b"*32)
        self.send("CAS","c"*32,writer=NEW,after=[2,"b"*64])
        self.send("ROTATE","d"*32,writer=NEW,new=THIRD)
        self.assertEqual(self.counts(),(4,4))
        self.assertEqual(service(self.base).status(),self.s.status())
        self.assertEqual(self.s.status().writer_key,_own(THIRD))
        self.assertEqual(self.s.status().generation,3)

    def test_provider_rollback_cannot_resurrect_retired_key(self):
        self.backups()
        raw = make(self.s,"CAS","a"*32)
        self.send("ROTATE","b"*32)
        self.restore("provider")
        self.denied(raw)
        self.assertEqual(self.counts(),(0,1))

    def test_inplace_provider_rollback_fails_existing_instance(self):
        self.backups()
        raw = make(self.s,"CAS","a"*32)
        self.send("ROTATE","b"*32)
        inode = (self.base/"provider").stat().st_ino
        backup(self.base/"old-provider",self.base/"provider")
        self.assertEqual((self.base/"provider").stat().st_ino,inode)
        self.denied(raw)
        self.assertEqual(self.counts(),(0,1))

    def test_inplace_witness_rollback_fails_existing_instance(self):
        self.backups()
        self.send("ROTATE","b"*32)
        raw = make(self.s,"CAS","c"*32,writer=NEW)
        inode = (self.base/"witness").stat().st_ino
        backup(self.base/"old-witness",self.base/"witness")
        self.assertEqual((self.base/"witness").stat().st_ino,inode)
        self.denied(raw)
        self.assertEqual(self.counts(),(1,0))

    def test_witness_rollback_denied(self):
        self.backups()
        self.send("ROTATE","b"*32)
        raw = make(self.s,"CAS","c"*32,writer=NEW)
        self.restore("witness")
        self.denied(raw)
        self.assertEqual(self.counts(),(1,0))

    def test_rollback_to_compatible_head_after_rotation(self):
        self.send("CAS","a"*32)
        self.backups()
        raw = make(self.s,"CAS","c"*32)
        before = self.s.status().head
        self.send("ROTATE","b"*32)
        self.assertEqual(self.s.status().head,before)
        self.restore("provider")
        self.denied(raw)
        self.assertEqual(self.counts(),(1,2))

    def test_same_count_signed_fork_denied(self):
        # Create a second valid signed branch of the exact paired genesis.
        other = self.base/"fork"
        other.mkdir()
        for name in ("provider","witness"):
            backup(self.base/name,other/name)
        s = service(other)
        s.dispatch(make(s,"ROTATE","d"*32,new=THIRD))
        self.send("ROTATE","b"*32)
        os.replace(other/"provider",self.base/"provider")
        self.assertEqual(self.counts(),(1,1))
        self.denied()

    def test_same_count_witness_fork_denied(self):
        other = self.base/"fork"
        other.mkdir()
        for name in ("provider","witness"):
            backup(self.base/name,other/name)
        s = service(other)
        s.dispatch(make(s,"CAS","d"*32))
        self.send("CAS","a"*32)
        os.replace(other/"witness",self.base/"witness")
        self.denied()

    def test_retired_key_and_replay_denied_without_witness_advance(self):
        raw = make(self.s,"ROTATE","a"*32)
        old = make(self.s,"CAS","b"*32)
        self.s.dispatch(raw)
        for candidate in (raw,old,make(self.s,"CAS","c"*32,writer=OLD),
                          make(self.s,"ROTATE","d"*32,new=OLD)):
            with self.subTest(candidate=_hash(candidate)),self.assertRaises(ActivationRejected):
                self.s.dispatch(candidate)
        self.assertEqual(self.counts(),(1,1))

    def actual_crash(self,op,when):
        raw = make(self.s,op,"a"*32)
        p = mp.get_context("spawn").Process(target=crash,args=(self.base,raw,when))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,{"before-witness":81,"after-witness":82,"after-provider":83}[when])
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        if when=="before-witness":
            self.assertEqual(self.counts(),(0,0))
            self.assertEqual(service(self.base).status().event_count,0)
        elif when=="after-witness":
            self.assertEqual(self.counts(),(0,1))
            self.denied(raw)
        else:
            self.assertEqual(self.counts(),(1,1))
            s = service(self.base)
            with self.assertRaises(ActivationRejected):
                s.dispatch(raw)
            self.assertEqual(s.status().event_count,1)

    def test_cas_death_before_witness_commit(self):
        self.actual_crash("CAS","before-witness")

    def test_cas_death_after_witness_before_provider_commit(self):
        self.actual_crash("CAS","after-witness")

    def test_cas_death_after_provider_commit(self):
        self.actual_crash("CAS","after-provider")

    def test_rotation_death_before_witness_commit(self):
        self.actual_crash("ROTATE","before-witness")

    def test_rotation_death_after_witness_before_provider_commit(self):
        self.actual_crash("ROTATE","after-witness")

    def test_rotation_death_after_provider_commit(self):
        self.actual_crash("ROTATE","after-provider")

    def test_real_concurrent_rotation_and_cas(self):
        ctx = mp.get_context("spawn")
        barrier,output = ctx.Barrier(2),ctx.Queue()
        raws = [make(self.s,"ROTATE","b"*32),make(self.s,"CAS","a"*32)]
        ps = [ctx.Process(target=race,args=(self.base,raw,barrier,output)) for raw in raws]
        try:
            for p in ps:
                p.start()
            for p in ps:
                p.join(15)
                self.assertEqual(p.exitcode,0)
            self.assertCountEqual([output.get(timeout=3),output.get(timeout=3)],["APPLIED","DENIED"])
        finally:
            for p in ps:
                if p.pid is not None:
                    if p.is_alive():
                        p.kill()
                        p.join(5)
                    p.close()
            output.close()
            output.join_thread()
        self.assertEqual(self.counts(),(1,1))
        self.assertEqual(service(self.base).status().event_count,1)

    def test_missing_witness_and_no_reprovision(self):
        (self.base/"witness").unlink()
        self.denied()
        with self.assertRaises(ActivationRejected):
            fresh(self.base)
        self.assertFalse((self.base/"witness").exists())

    def test_witness_lock_contention_no_mutation(self):
        raw = make(self.s,"CAS","a"*32)
        anchor = HeadAnchor(self.base/"witness",self.s.witness_binding)
        try:
            with self.assertRaises(BlockingIOError):
                self.s.dispatch(raw)
        finally:
            anchor.close()
        self.assertEqual(self.counts(),(0,0))

    def test_legacy_provider_cannot_open_new_identity(self):
        with self.assertRaises(ActivationRejected):
            RotatingWriterService(self.base/"provider",service_id=SID,writer_key=_own(OLD),
                                fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:NOW)

    def test_witness_commit_failure_rolls_provider_back(self):
        raw = make(self.s,"CAS","a"*32)
        with patch.object(HeadAnchor,"advance",side_effect=ActivationRejected("uncertain witness")):
            with self.assertRaises(ActivationRejected):
                self.s.dispatch(raw)
        self.assertEqual(self.counts(),(0,0))
        self.assertEqual(service(self.base).status().event_count,0)

    def test_witness_commit_then_exception_denies(self):
        raw = make(self.s,"ROTATE","a"*32)
        advance = HeadAnchor.advance
        def fail(anchor,before,after):
            advance(anchor,before,after)
            raise ActivationRejected("uncertain witness response")
        with patch.object(HeadAnchor,"advance",fail):
            with self.assertRaises(ActivationRejected):
                self.s.dispatch(raw)
        self.assertEqual(self.counts(),(0,1))
        self.denied(raw)

    def test_history_tamper_denied_even_with_matching_count(self):
        self.send("CAS","a"*32)
        with sqlite3.connect(self.base/"provider") as db:
            db.execute("UPDATE event SET receipt=? WHERE seq=1",(b"x",))
        self.denied()

    def test_coordinated_rollback_negative_control_no_dispatch(self):
        # Both stores restore a matching old prefix: outside this model.
        self.backups()
        self.send("ROTATE","b"*32)
        self.restore("provider")
        self.restore("witness")
        state = service(self.base).status()
        self.assertEqual(state.generation,1)
        self.assertEqual(state.writer_key,_own(OLD))
        self.assertTrue(state.hold)
        self.assertFalse(state.release_authorized)

    def test_capacity_denial_no_witness_advance(self):
        self.send("CAS","a"*32)
        raw = make(self.s,"ROTATE","b"*32)
        with patch(MODULE+".MAX_EVENTS",1),self.assertRaises(ActivationRejected):
            self.s.dispatch(raw)
        self.assertEqual(self.counts(),(1,1))

    def test_alias_denied(self):
        with self.assertRaises(ActivationRejected):
            WitnessedRotatingWriterService(self.base/"provider",self.base/"provider",
                          witness_id=WID,service_id=SID,writer_key=_own(OLD),
                          fence_key=_own(FENCER),service_key=SERVICE,clock=lambda:NOW)

    def test_read_status_does_not_change_clean_store_bytes(self):
        self.send("CAS","a"*32)
        files = [self.base/"provider",self.base/"witness"]
        before = [p.read_bytes() for p in files]
        self.assertEqual(service(self.base).status(),self.s.status())
        self.assertEqual(before,[p.read_bytes() for p in files])
