"""Third-store high-water anchor: actual paired restore and split commits."""
from pathlib import Path
import multiprocessing as mp
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_reader_head_anchor import HeadAnchor
from scripts.lantmateriet_durable_reader_fence import (
    DurableReaderFence, provision_reader_journal, provision_reader_head_witness,
    provision_reader_head_anchor,
)
from scripts.lantmateriet_reader_head_witness import HeadWitness
from scripts.lantmateriet_head_recovery_intent import HeadRecoveryIntent, recovery_bytes
from scripts.lantmateriet_reader_head_recovery import observe_pending_head, resolve_pending_head
from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor, _canonical, _json
from scripts.lantmateriet_signed_activation import provision, request_bytes
from scripts.lantmateriet_version_retention_plan import Census, Delivery
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE
from tests.test_lantmateriet_signed_activation import ID, NOW, pub, request, invoke, key
from tests.test_lantmateriet_activation_resolution import resolution_pub
from tests.test_lantmateriet_durable_reader_fence import REG, ROLES
from tests.test_lantmateriet_reader_orphan_resolution import orphan_pub
from tests.test_lantmateriet_reader_head_witness import WIT
from tests.test_lantmateriet_reader_head_recovery import recovery_key, recovery_pub

ANCHOR = "e"*64


def crash(store, census, kw, when):
    if when == "anchor_ahead":
        original = HeadAnchor.advance
        def fail(self, before, after):
            original(self, before, after)
            os._exit(81)
        HeadAnchor.advance = fail
    if when == "before_anchor":
        HeadAnchor.advance = lambda *_: os._exit(82)
    f = DurableReaderFence(store,census,clock=lambda:NOW,grace_seconds=10,**kw)
    if when == "pending":
        f._witness.confirm = lambda *_: os._exit(83)
    if when == "admitted":
        store.override = lambda *_: os._exit(84)
    with f.read(census.active):
        os._exit(99)


@unittest.skipUnless(sys.platform=="linux","local third-store synthetic fixture")
class AnchorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.reader=self.root/"reader.sqlite"
        self.witness=self.root/"head.sqlite"
        self.anchor=self.root/"anchor.sqlite"
        self.ledger=self.root/"activation.sqlite"
        self.store=VersionStore()
        provision(self.ledger,ledger_id=ID,trusted_key=pub(),resolution_key=resolution_pub())
        a=prepare(self.store,"v1")
        result=invoke(self.store,request(a),self.ledger)
        self.pin=ActiveReadPin(a,result["pointer_sha256"],result["committed_etag"])
        self.old=prepare(self.store,"v0")
        self.census=Census(SCOPE,CODE,1,NOW,self.pin,(Delivery(self.old,NOW-1000),Delivery(a)),
                           (),ROLES,True,True)
        common=dict(registry_id=REG,ledger_id=ID,trusted_key=pub(),
                    orphan_resolution_key=orphan_pub(),head_witness_id=WIT,
                    head_recovery_key=recovery_pub(),head_anchor_id=ANCHOR)
        provision_reader_journal(self.reader,self.census,**common)
        provision_reader_head_witness(self.witness,self.census,**common)
        provision_reader_head_anchor(self.anchor,self.census,**common)
        self.now=NOW
        self.kw=dict(common,reader_path=self.reader,head_witness_path=self.witness,
                     head_anchor_path=self.anchor,path=self.ledger)

    def open(self, **overrides):
        f=DurableReaderFence(self.store,self.census,clock=lambda:self.now,grace_seconds=10,
                             **dict(self.kw,**overrides))
        self.addCleanup(f.close)
        return f

    def rows(self,path,table):
        with sqlite3.connect(path) as db:
            return db.execute(f"SELECT * FROM {table} ORDER BY seq").fetchall()

    def backup(self,path,label):
        dst=self.root/(label+".sqlite")
        with sqlite3.connect(path) as src,sqlite3.connect(dst) as target:
            src.backup(target)
        return dst

    def crash(self,when):
        p=mp.get_context("spawn").Process(target=crash,args=(self.store,self.census,self.kw,when))
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,{"anchor_ahead":81,"before_anchor":82,
                                         "pending":83,"admitted":84}[when])
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def resolve(self):
        obs=observe_pending_head(self.census,**self.kw)
        intent=HeadRecoveryIntent(obs,"a"*32,NOW-1,NOW+30)
        return resolve_pending_head(self.census,intent,recovery_key().sign(recovery_bytes(intent)),
                                    clock=lambda:NOW,**self.kw)

    def test_normal_advance_before_body_and_reopen(self):
        f=self.open()
        def verify(name,value):
            a=self.rows(self.anchor,"anchor")
            w=self.rows(self.witness,"checkpoint")
            self.assertEqual(len(a),len(w))
            self.assertEqual(w[-1][1],"CONFIRM")
            return value
        self.store.override=verify
        with f.read(self.pin):
            self.assertEqual(f.plan().status,"CANDIDATE_ONLY")
        self.assertEqual(len(self.rows(self.anchor,"anchor")),6)
        f.close()
        self.assertEqual(self.open().plan().status,"CANDIDATE_ONLY")

    def test_actual_coordinated_restore_loses_orphan_but_anchor_blocks(self):
        f=self.open()
        r=self.backup(self.reader,"oldreader")
        w=self.backup(self.witness,"oldwitness")
        f.close()
        self.crash("admitted")
        self.assertEqual(self.rows(self.reader,"event")[-1][2],"ADMIT")
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"CONFIRM")
        anchor=self.rows(self.anchor,"anchor")
        shutil.copyfile(r,self.reader)
        shutil.copyfile(w,self.witness)
        old=self.rows(self.reader,"event")
        self.assertEqual(old[-1][2],"START")
        with self.assertRaises(ActivationRejected):
            self.open()
        self.assertEqual(self.rows(self.reader,"event"),old)
        self.assertEqual(self.rows(self.anchor,"anchor"),anchor)

    def test_same_revision_divergent_valid_pair_is_rejected(self):
        # Construct two independently valid histories from the same genesis.
        # The retained trusted anchor of A must reject the entire B pair.
        paths=(self.reader,self.witness,self.anchor)
        backups=[self.backup(p,"genesis"+str(i)) for i,p in enumerate(paths)]
        f=self.open()
        a=prepare(self.store,"v2",Predecessor("v1",self.pin.pointer_sha256,self.pin.pointer_etag))
        f.stage(Delivery(a))
        f.close()
        retained=self.backup(self.anchor,"retained_a")
        self.assertEqual(len(self.rows(self.witness,"checkpoint")),4)
        for backup,path in zip(backups,paths):
            shutil.copyfile(backup,path)
        self.crash("admitted")
        self.assertEqual(len(self.rows(self.witness,"checkpoint")),4)
        self.assertEqual(self.rows(self.reader,"event")[-1][2],"ADMIT")
        shutil.copyfile(retained,self.anchor)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_anchor_only_rollback_denied(self):
        f=self.open()
        old=self.backup(self.anchor,"oldanchor")
        with f.read(self.pin):
            pass
        f.close()
        shutil.copyfile(old,self.anchor)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_anchor_split_commit_actual_process_death_fails_closed(self):
        self.crash("anchor_ahead")
        self.assertEqual(len(self.rows(self.anchor,"anchor")),1)
        self.assertEqual(self.rows(self.witness,"checkpoint"),[])
        self.assertEqual(self.rows(self.reader,"event"),[])
        with self.assertRaises(ActivationRejected):
            self.open()
        with self.assertRaises(ActivationRejected):
            observe_pending_head(self.census,**self.kw)

    def test_death_before_anchor_durable_write_all_empty_safe_reopen(self):
        self.crash("before_anchor")
        self.assertEqual(self.rows(self.anchor,"anchor"),[])
        self.assertEqual(self.rows(self.witness,"checkpoint"),[])
        self.assertEqual(self.rows(self.reader,"event"),[])
        self.assertEqual(self.open().plan().status,"CANDIDATE_ONLY")

    def test_signed_pending_recovery_is_also_anchored(self):
        self.crash("pending")
        events=self.rows(self.reader,"event")
        a=self.rows(self.anchor,"anchor")
        receipt=self.resolve()
        self.assertFalse(receipt.reader_released)
        self.assertEqual(self.rows(self.reader,"event"),events)
        self.assertEqual(self.rows(self.anchor,"anchor")[:-1],a)
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"RECOVER")
        f=self.open()
        self.assertEqual(len(f._journal.inspect()[3]),1)
        pin=self.pin
        for name,nonce in (("v2","2"),("v3","3")):
            a=prepare(self.store,name,Predecessor(pin.approval.activation.delivery_id,
                                                pin.pointer_sha256,pin.pointer_etag))
            f.stage(Delivery(a))
            r=request(a,nonce*32)
            pin=f.rotate(r,key().sign(request_bytes(self.store,r)))
        self.now+=20
        self.assertIn(self.pin.approval.package,f.plan().retained_packages)
        self.assertNotIn(self.pin.approval.package,f.plan().candidates)

    def test_valid_signed_record_with_changed_receipt_time_is_rejected_by_anchor(self):
        self.crash("pending")
        self.resolve()
        with sqlite3.connect(self.witness) as db:
            seq,raw=db.execute("SELECT seq,payload FROM recovery").fetchone()
            obj=_json(raw)
            obj["resolved_at"]=NOW+1  # still within signed interval, signature still valid
            db.execute("UPDATE recovery SET payload=? WHERE seq=?",(_canonical(obj),seq))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_missing_wrong_identity_alias_and_downgrade(self):
        with self.assertRaises(ActivationRejected):
            self.open(head_anchor_id=WIT)
        with self.assertRaises(ActivationRejected):
            self.open(head_anchor_path=None,head_anchor_id=None)
        with self.assertRaises(ActivationRejected):
            self.open(head_anchor_path=self.reader)
        alias=self.root/"alias.sqlite"
        os.link(self.anchor,alias)
        with self.assertRaises(ActivationRejected):
            self.open(head_anchor_path=alias,reader_path=self.anchor)
        self.anchor.unlink()
        with self.assertRaises(FileNotFoundError):
            self.open()
        self.assertFalse(self.anchor.exists())

    def test_anchor_corruption_and_lock_contention(self):
        f=self.open()
        with self.assertRaises((BlockingIOError,ActivationRejected)):
            self.open()
        f.close()
        with sqlite3.connect(self.anchor) as db:
            db.execute("UPDATE anchor SET previous=? WHERE seq=1",("0"*64,))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_in_process_rollback_blocks_plan_and_read(self):
        f=self.open()
        old=self.backup(self.anchor,"oldanchor")
        with f.read(self.pin):
            pass
        shutil.copyfile(old,self.anchor)
        self.assertEqual(f.plan().status,"HOLD")
        with self.assertRaises(ActivationRejected):
            with f.read(self.pin):
                self.fail("body must not be delivered")

    def test_anchor_unavailable_during_prepare_cannot_admit(self):
        f=self.open()
        original=self.rows(self.reader,"event")
        with patch.object(HeadAnchor,"advance",side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(sqlite3.OperationalError):
                with f.read(self.pin):
                    self.fail("body must not be delivered")
        self.assertEqual(self.rows(self.reader,"event"),original)
        self.assertEqual(len(self.rows(self.anchor,"anchor")),2)

    def test_same_revision_anchor_digest_mismatch_denied(self):
        f=self.open()
        f.close()
        with sqlite3.connect(self.anchor) as db:
            db.execute("UPDATE anchor SET digest=? WHERE seq=(SELECT max(seq) FROM anchor)",("f"*64,))
        with self.assertRaises(ActivationRejected):
            self.open()


if __name__=="__main__":
    unittest.main()
