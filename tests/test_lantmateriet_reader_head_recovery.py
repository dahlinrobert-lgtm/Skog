"""Actual split-commit process death and signed exact AFTER-only reconciliation."""
from dataclasses import replace
from pathlib import Path
import multiprocessing as mp
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_durable_reader_fence import (
    DurableReaderFence, provision_reader_journal, provision_reader_head_witness,
)
from scripts.lantmateriet_head_recovery_intent import HeadRecoveryIntent, recovery_bytes
from scripts.lantmateriet_reader_head_recovery import observe_pending_head, resolve_pending_head
from scripts.lantmateriet_reader_head_witness import HeadWitness
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor, _canonical, _json
from scripts.lantmateriet_signed_activation import provision, request_bytes
from scripts.lantmateriet_version_retention_plan import Census, Delivery
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke
from tests.test_lantmateriet_activation_resolution import resolution_pub
from tests.test_lantmateriet_durable_reader_fence import REG, ROLES
from tests.test_lantmateriet_reader_orphan_resolution import orphan_pub
from tests.test_lantmateriet_reader_head_witness import WIT


def recovery_key():
    return Ed25519PrivateKey.from_private_bytes(b"\x04"*32)


def recovery_pub():
    return recovery_key().public_key().public_bytes_raw()


def config(reader,ledger,witness):
    return dict(reader_path=reader,path=ledger,head_witness_path=witness,registry_id=REG,
                ledger_id=ID,trusted_key=pub(),orphan_resolution_key=orphan_pub(),
                head_witness_id=WIT,head_recovery_key=recovery_pub())


def crash(store,census,reader,ledger,witness,when):
    if when=="start":
        HeadWitness.confirm=lambda *_:os._exit(84)
    f=DurableReaderFence(store,census,clock=lambda:NOW,grace_seconds=10,**config(reader,ledger,witness))
    if when=="release":
        with f.read(census.active):
            f._witness.confirm=lambda *_:os._exit(83)
        os._exit(98)
    store.override=lambda *_:os._exit(99)
    if when=="before":
        step=f._witness.prepare
        def fail(before,after):
            step(before,after)
            os._exit(81)
        f._witness.prepare=fail
    else:
        f._witness.confirm=lambda *_:os._exit(82)
    with f.read(census.active):
        os._exit(98)


@unittest.skipUnless(sys.platform=="linux","local Linux recovery fixture")
class HeadRecoveryTests(unittest.TestCase):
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
        common=dict(registry_id=REG,ledger_id=ID,trusted_key=pub(),orphan_resolution_key=orphan_pub(),
                    head_witness_id=WIT,head_recovery_key=recovery_pub())
        provision_reader_journal(self.reader,self.census,**common)
        provision_reader_head_witness(self.witness,self.census,**common)
        self.kw=config(self.reader,self.ledger,self.witness)
        self.now=NOW

    def open(self):
        f=DurableReaderFence(self.store,self.census,clock=lambda:self.now,grace_seconds=10,**self.kw)
        self.addCleanup(f.close)
        return f

    def crash(self,when="after"):
        p=mp.get_context("spawn").Process(target=crash,args=(
            self.store,self.census,self.reader,self.ledger,self.witness,when))
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,{"before":81,"after":82,"release":83,"start":84}[when])
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def rows(self,path,table):
        with sqlite3.connect(path) as db:
            return db.execute(f"SELECT * FROM {table} ORDER BY seq").fetchall()

    def observe(self):
        return observe_pending_head(self.census,**self.kw)

    def intent(self,obs=None,nonce="9"*32):
        return HeadRecoveryIntent(obs or self.observe(),nonce,NOW-1,NOW+30)

    def resolve(self,intent,signature=None):
        return resolve_pending_head(self.census,intent,signature if signature is not None
                else recovery_key().sign(recovery_bytes(intent)),clock=lambda:self.now,**self.kw)

    def rotate(self,f,pin,name,nonce):
        a=prepare(self.store,name,Predecessor(pin.approval.activation.delivery_id,
                                                pin.pointer_sha256,pin.pointer_etag))
        f.stage(Delivery(a))
        r=request(a,nonce*32)
        return f.rotate(r,key().sign(request_bytes(self.store,r)))

    def test_exact_after_admit_keeps_orphan_across_signed_recovery_and_two_rotations(self):
        self.crash()
        original=self.rows(self.reader,"event")
        witness=self.rows(self.witness,"checkpoint")
        obs=self.observe()
        self.assertEqual(obs.status,"EXACT_AFTER_SAFE")
        self.assertEqual(obs.event_kind,"ADMIT")
        self.assertEqual(self.rows(self.reader,"event"),original)
        self.assertEqual(self.rows(self.witness,"checkpoint"),witness)
        receipt=self.resolve(self.intent(obs))
        self.assertTrue(receipt.witness_confirmed)
        self.assertFalse(receipt.reader_released)
        self.assertFalse(receipt.deletion_authorized)
        self.assertEqual(self.rows(self.reader,"event"),original)
        self.assertEqual(self.rows(self.witness,"checkpoint")[:-1],witness)
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"RECOVER")
        f=self.open()
        p2=self.rotate(f,self.pin,"v2","2")
        self.rotate(f,p2,"v3","3")
        self.now+=20
        self.assertIn(self.pin.approval.package,f.plan().retained_packages)
        self.assertNotIn(self.pin.approval.package,f.plan().candidates)

    def test_exact_after_start_can_recover_without_reader_release(self):
        self.crash("start")
        obs=self.observe()
        self.assertEqual((obs.status,obs.event_kind),("EXACT_AFTER_SAFE","START"))
        self.resolve(self.intent(obs))
        self.assertEqual(self.open().plan().status,"CANDIDATE_ONLY")

    def test_before_never_confirms_even_when_old_journal_valid(self):
        self.crash("before")
        obs=self.observe()
        self.assertEqual(obs.status,"BEFORE_HOLD")
        with self.assertRaises(ActivationRejected):
            recovery_bytes(self.intent(obs))
        fake=replace(obs,observed_rev=obs.after_rev,observed_head=obs.after_head,
                     event_kind="ADMIT",status="EXACT_AFTER_SAFE")
        with self.assertRaises(ActivationRejected):
            self.resolve(self.intent(fake))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_release_after_is_not_recoverable(self):
        self.crash("release")
        obs=self.observe()
        self.assertEqual((obs.status,obs.event_kind),("AFTER_UNSAFE_HOLD","RELEASE"))
        with self.assertRaises(ActivationRejected):
            recovery_bytes(self.intent(obs))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_wrong_signer_expired_and_mutated_observation_denied(self):
        self.crash()
        intent=self.intent()
        original=self.rows(self.witness,"checkpoint")
        with self.assertRaises(ActivationRejected):
            self.resolve(intent,key().sign(recovery_bytes(intent)))
        bad=replace(intent,observation=replace(intent.observation,payload_sha256="0"*64))
        with self.assertRaises(ActivationRejected):
            self.resolve(bad)
        self.now+=31
        with self.assertRaises(ActivationRejected):
            self.resolve(intent)
        self.assertEqual(self.rows(self.witness,"checkpoint"),original)

    def test_replay_and_tampered_persisted_recovery_denied(self):
        self.crash()
        intent=self.intent()
        self.resolve(intent)
        with self.assertRaises(ActivationRejected):
            self.resolve(intent)
        with sqlite3.connect(self.witness) as db:
            seq,raw=db.execute("SELECT seq,payload FROM recovery").fetchone()
            envelope=_json(raw)
            envelope["signature"]="0"*128
            db.execute("UPDATE recovery SET payload=? WHERE seq=?",(_canonical(envelope),seq))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_divergence_after_observation_prevents_recovery(self):
        self.crash()
        intent=self.intent()
        with sqlite3.connect(self.reader) as db:
            seq=db.execute("SELECT max(seq) FROM event").fetchone()[0]
            db.execute("UPDATE event SET kind='START',session=?,token=0,payload=X'' WHERE seq=?",(seq,seq))
        self.assertEqual(self.observe().status,"MISMATCH_HOLD")
        with self.assertRaises(ActivationRejected):
            self.resolve(intent)

    def test_missing_authority_or_witness_and_active_lock_denied(self):
        f=self.open()
        with self.assertRaises((BlockingIOError,ActivationRejected)):
            self.observe()
        f.close()
        with self.assertRaises(ActivationRejected):
            observe_pending_head(self.census,**dict(self.kw,head_recovery_key=orphan_pub()))
        self.witness.unlink()
        with self.assertRaises(FileNotFoundError):
            self.observe()
        self.assertFalse(self.witness.exists())

    def test_uncertain_recovery_append_leaves_pending_and_no_reader_change(self):
        from unittest.mock import patch
        self.crash()
        intent=self.intent()
        original=self.rows(self.reader,"event")
        with patch.object(HeadWitness,"_recover",side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(sqlite3.OperationalError):
                self.resolve(intent)
        self.assertEqual(self.rows(self.reader,"event"),original)
        self.assertEqual(self.rows(self.witness,"checkpoint")[-1][1],"PREPARE")
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_older_valid_backup_after_prepare_is_not_treated_as_rollback_proof(self):
        f=self.open()
        old=self.root/"backup.sqlite"
        with sqlite3.connect(self.reader) as src,sqlite3.connect(old) as dst:
            src.backup(dst)
        f.close()
        self.crash()
        shutil.copyfile(old,self.reader)
        self.assertEqual(self.observe().status,"MISMATCH_HOLD")
        with self.assertRaises(ActivationRejected):
            self.open()


if __name__=="__main__":
    unittest.main()
