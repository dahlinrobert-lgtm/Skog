"""Actual local rollback, divergent history, and split-commit crash fixtures."""
from pathlib import Path
import multiprocessing as mp
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_durable_reader_fence import (
    DurableReaderFence, provision_reader_journal, provision_reader_head_witness,
)
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor, _hash
from scripts.lantmateriet_signed_activation import provision, request_bytes
from scripts.lantmateriet_version_retention_plan import Census, Delivery
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke
from tests.test_lantmateriet_activation_resolution import resolution_pub
from tests.test_lantmateriet_durable_reader_fence import REG, ROLES
from tests.test_lantmateriet_reader_orphan_resolution import orphan_pub, orphan_key
from scripts.lantmateriet_reader_orphan_resolution import ExitWitness, OrphanIntent, marker_sha256, resolution_bytes

WIT = "d"*64


def open_fixture(store,census,reader,ledger,witness,clock=lambda:NOW,witness_id=WIT):
    return DurableReaderFence(store,census,reader_path=reader,registry_id=REG,path=ledger,
                    ledger_id=ID,trusted_key=pub(),clock=clock,grace_seconds=10,
                    orphan_resolution_key=orphan_pub(),head_witness_path=witness,
                    head_witness_id=witness_id)


def split_crash(store,census,reader,ledger,witness,when):
    fence = open_fixture(store,census,reader,ledger,witness)
    store.override = lambda *_: os._exit(99)  # body admission must not occur
    if when=="prepared":
        prepare_step = fence._witness.prepare
        def fail(before,after):
            prepare_step(before,after)
            os._exit(81)
        fence._witness.prepare = fail
    elif when=="committed":
        fence._witness.confirm = lambda *_: os._exit(82)
    else:
        fence._transport.override = lambda *_: os._exit(83)
    with fence.read(census.active):
        os._exit(98)


def ack_child(store,census,reader,ledger,witness,marker):
    f=open_fixture(store,census,reader,ledger,witness)
    def exit_after_admit(*_):
        revision,session,held,active=f._journal.inspect()
        owner,raw=active[revision]
        if held or owner!=session:
            os._exit(79)
        marker[:]=bytes.fromhex(marker_sha256(_hash(f._journal.binding),owner,revision,_hash(raw)))
        os._exit(81)
    f._transport.override=exit_after_admit
    with f.read(census.active):
        os._exit(98)


@unittest.skipUnless(sys.platform=="linux","local Linux flock fixture")
class WitnessTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.reader=self.root/"reader.sqlite"
        self.ledger=self.root/"activation.sqlite"
        self.witness=self.root/"head.sqlite"
        self.store=VersionStore()
        provision(self.ledger,ledger_id=ID,trusted_key=pub(),resolution_key=resolution_pub())
        a=prepare(self.store,"v1")
        result=invoke(self.store,request(a),self.ledger)
        self.pin=ActiveReadPin(a,result["pointer_sha256"],result["committed_etag"])
        self.old=prepare(self.store,"v0")
        self.census=Census(SCOPE,CODE,1,NOW,self.pin,(Delivery(self.old,NOW-1000),Delivery(a)),
                           (),ROLES,True,True)
        provision_reader_journal(self.reader,self.census,registry_id=REG,ledger_id=ID,
            trusted_key=pub(),orphan_resolution_key=orphan_pub(),head_witness_id=WIT)
        provision_reader_head_witness(self.witness,self.census,registry_id=REG,ledger_id=ID,
            trusted_key=pub(),orphan_resolution_key=orphan_pub(),head_witness_id=WIT)
        self.now=NOW

    def open(self,census=None,witness_id=WIT):
        f=open_fixture(self.store,census or self.census,self.reader,self.ledger,self.witness,
                       lambda:self.now,witness_id)
        self.addCleanup(f.close)
        return f

    def rows(self,path,table):
        with sqlite3.connect(path) as db:
            return db.execute(f"SELECT * FROM {table} ORDER BY seq").fetchall()

    def backup(self):
        dst=self.root/"old.sqlite"
        with sqlite3.connect(self.reader) as src, sqlite3.connect(dst) as target:
            src.backup(target)
        return dst

    def crash(self,when):
        p=mp.get_context("spawn").Process(target=split_crash,args=(
            self.store,self.census,self.reader,self.ledger,self.witness,when))
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,{"prepared":81,"committed":82,"confirmed":83}[when])
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def test_normal_advance_and_commit_before_body_release(self):
        f=self.open()
        def verify(name,value):
            events=self.rows(self.reader,"event")
            checkpoints=self.rows(self.witness,"checkpoint")
            self.assertEqual(events[-1][2],"ADMIT")
            self.assertEqual(checkpoints[-1][1],"CONFIRM")
            self.assertEqual(checkpoints[-1][4],events[-1][0])
            return value
        self.store.override=verify
        with f.read(self.pin) as r:
            self.assertEqual(r.pin,self.pin)
            self.assertEqual(f.plan().status,"CANDIDATE_ONLY")
        self.assertEqual([x[1] for x in self.rows(self.witness,"checkpoint")],
                         ["PREPARE","CONFIRM"]*3)
        f.close()
        self.assertEqual(self.open().plan().status,"CANDIDATE_ONLY")

    def test_restore_earlier_valid_journal_with_lost_reader_rejected(self):
        f=self.open()
        backup=self.backup()
        f.close()
        self.crash("committed")
        # For a fully confirmed newer history see next test; this test covers
        # uncertain ADMIT plus restore of old valid image.
        shutil.copyfile(backup,self.reader)
        self.assertEqual(self.rows(self.reader,"event")[-1][2],"START")
        with self.assertRaises(ActivationRejected):
            self.open()
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"PREPARE")

    def test_confirmed_reader_lost_by_rollback_rejected(self):
        f=self.open()
        backup=self.backup()
        f.close()
        self.crash("confirmed")
        self.assertEqual(self.rows(self.reader,"event")[-1][2],"ADMIT")
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"CONFIRM")
        shutil.copyfile(backup,self.reader)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_confirmed_rollback_to_old_snapshot_rejected(self):
        f=self.open()
        backup=self.backup()
        with f.read(self.pin):
            pass
        f.close()
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"CONFIRM")
        shutil.copyfile(backup,self.reader)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_same_revision_different_structurally_valid_history_denied(self):
        f=self.open()
        pin=prepare(self.store,"v2",Predecessor("v1",self.pin.pointer_sha256,self.pin.pointer_etag))
        f.stage(Delivery(pin))
        f.close()
        with sqlite3.connect(self.reader) as db:
            seq=db.execute("SELECT max(seq) FROM event").fetchone()[0]
            db.execute("UPDATE event SET kind='START',session=? WHERE seq=?",(seq,seq))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_crash_after_prepare_before_commit_holds(self):
        self.crash("prepared")
        self.assertEqual([r[2] for r in self.rows(self.reader,"event")],["START"])
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"PREPARE")
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_crash_after_journal_commit_before_confirm_holds(self):
        self.crash("committed")
        self.assertEqual([r[2] for r in self.rows(self.reader,"event")],["START","ADMIT"])
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"PREPARE")
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_missing_witness_never_recreated_and_wrong_identity_denied(self):
        with self.assertRaises(ActivationRejected):
            self.open(witness_id="e"*64)
        self.witness.unlink()
        with self.assertRaises(FileNotFoundError):
            self.open()
        self.assertFalse(self.witness.exists())

    def test_missing_witness_opt_in_cannot_be_bypassed(self):
        with self.assertRaises(ActivationRejected):
            DurableReaderFence(self.store,self.census,reader_path=self.reader,
                registry_id=REG,path=self.ledger,ledger_id=ID,trusted_key=pub(),
                clock=lambda:NOW,grace_seconds=10,orphan_resolution_key=orphan_pub())
        with self.assertRaises(ActivationRejected):
            DurableReaderFence(self.store,self.census,reader_path=self.reader,
                registry_id=REG,path=self.ledger,ledger_id=ID,trusted_key=pub(),
                clock=lambda:NOW,grace_seconds=10,orphan_resolution_key=orphan_pub(),
                head_witness_id=WIT)

    def test_live_witness_inode_replacement_latches_hold(self):
        f=self.open()
        moved=self.root/"moved.sqlite"
        self.witness.rename(moved)
        shutil.copyfile(moved,self.witness)
        self.assertEqual(f.plan().status,"HOLD")

    def test_witness_older_than_journal_denied_no_automatic_catchup(self):
        f=self.open()
        b=self.root/"oldhead.sqlite"
        with sqlite3.connect(self.witness) as src, sqlite3.connect(b) as target:
            src.backup(target)
        with f.read(self.pin):
            pass
        f.close()
        shutil.copyfile(b,self.witness)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_signed_rotation_and_plan_revision_still_works(self):
        f=self.open()
        original=f.plan()
        a=prepare(self.store,"v2",Predecessor("v1",self.pin.pointer_sha256,self.pin.pointer_etag))
        f.stage(Delivery(a))
        r=request(a,"2"*32)
        new=f.rotate(r,key().sign(request_bytes(self.store,r)))
        self.now+=1
        self.assertEqual(f.recheck(original).status,"HOLD")
        with f.read(new):
            p=f.plan()
            self.assertIn(a.package,p.retained_packages)
            self.assertFalse(p.deletion_authorized)

    def test_signed_orphan_ack_advances_independent_head(self):
        f=self.open()
        checkpoint=f._journal.inspect()[0]
        binding=_hash(f._journal.binding)
        f.close()
        ctx=mp.get_context("spawn")
        marker=ctx.RawArray("B",32)
        child=ctx.Process(target=ack_child,args=(self.store,self.census,self.reader,self.ledger,self.witness,marker))
        child.start()
        child.join(10)
        try:
            self.assertEqual(child.exitcode,81)
            digest=bytes(marker).hex()
        finally:
            if child.is_alive():
                child.kill()
                child.join(5)
            child.close()
        f=self.open()
        rev,session,held,active=f._journal.inspect()
        token=checkpoint+2
        owner,raw=active[token]
        self.assertEqual(digest,marker_sha256(binding,owner,token,_hash(raw)))
        intent=OrphanIntent(ExitWitness(binding,checkpoint,owner,token,_hash(raw),digest,81,True),
                            session,rev,"9"*32,NOW-1,NOW+30)
        receipt=f.resolve_local_orphan(intent,orphan_key().sign(resolution_bytes(intent)))
        self.assertFalse(receipt.deletion_authorized)
        self.assertEqual(self.rows(self.reader,"event")[-1][2],"ORPHAN_ACK")
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"CONFIRM")
        f.close()
        self.assertEqual(self.open().plan().status,"CANDIDATE_ONLY")

    def test_tampered_witness_phase_denies_open(self):
        f=self.open()
        f.close()
        with sqlite3.connect(self.witness) as db:
            db.execute("UPDATE checkpoint SET phase='PREPARE' WHERE seq=2")
        with self.assertRaises(ActivationRejected):
            self.open()


if __name__=="__main__":
    unittest.main()
