"""Separate signed assessment: durable evidence, never automatic release."""
from dataclasses import replace
from pathlib import Path
import tempfile
import multiprocessing as mp
import os
import sqlite3
import sys
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_reader_head_anchor import HeadAnchor,provision_anchor,witness_genesis
from scripts.lantmateriet_durable_remote_anchor import (
    DurableAnchorClient,DurableSyntheticAnchorService,provision_remote_journal,
)
from scripts.lantmateriet_remote_head_anchor import AnchorClient
from scripts.lantmateriet_remote_anchor_observation import ObservationChallenge,observe_pending
from scripts.lantmateriet_remote_anchor_reconciliation import (
    AssessmentLedger,ReconciliationIntent,intent_bytes,provision_assessment,
)
from tests.test_lantmateriet_remote_head_anchor import WRITER,SERVER,OTHER,pub,NOW
from tests.test_lantmateriet_durable_remote_anchor import CID,SID,crash

DECISION=Ed25519PrivateKey.from_private_bytes(b"\x08"*32)
LID="3"*64


def identity(binding):
    return dict(ledger_id=LID,scope=_hash(binding),client_id=CID,service_id=SID,
                client_key=pub(WRITER),server_key=pub(SERVER),
                observer_key=pub(OTHER),decision_key=pub(DECISION))


def config(root,binding,clock):
    return dict(binding=binding,client_path=root/"client.sqlite",service_path=root/"service.sqlite",
                anchor_path=root/"anchor.sqlite",observer_key=OTHER,clock=clock)


def crash_assessment(root,binding,i,sig,q,original,fresh_q,when):
    ledger=AssessmentLedger(root/"assessment.sqlite",**identity(binding))
    original_append=ledger._append
    def fail(raw):
        if when=="after":
            original_append(raw)
        os._exit(91 if when=="before" else 92)
    ledger._append=fail
    ledger.assess(i,sig,q,original,fresh_q,**config(root,binding,lambda:NOW+1))
    os._exit(99)


@unittest.skipUnless(sys.platform=="linux","local SQLite reconciliation fixture")
class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.binding=_canonical({"head_anchor_id":"e"*64,"registry_id":"d"*64})
        self.scope=_hash(self.binding)
        self.anchor=self.root/"anchor.sqlite"
        self.cp=self.root/"client.sqlite"
        self.sp=self.root/"service.sqlite"
        self.ap=self.root/"assessment.sqlite"
        provision_anchor(self.anchor,self.binding)
        common=dict(scope=self.scope,client_key=pub(WRITER),server_key=pub(SERVER))
        provision_remote_journal(self.cp,role="CLIENT",journal_id=CID,**common)
        provision_remote_journal(self.sp,role="SERVICE",journal_id=SID,**common)
        provision_assessment(self.ap,**identity(self.binding))
        self.now=NOW+1

    def process(self,target,args,code):
        p=mp.get_context("spawn").Process(target=target,args=args)
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,code)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def prepare(self,when="client_after",code=84):
        self.process(crash,(self.root,self.binding,when),code)
        with sqlite3.connect(self.cp.resolve().as_uri()+"?mode=ro",uri=True) as db:
            request=db.execute("SELECT frame FROM event WHERE phase='REQUEST' ORDER BY seq DESC LIMIT 1").fetchone()[0]
        q=ObservationChallenge(self.scope,CID,SID,_hash(request),"c"*32,self.now,self.now+20)
        original=observe_pending(q,client_key=pub(WRITER),server_key=pub(SERVER),
                                 **config(self.root,self.binding,lambda:self.now))
        i=ReconciliationIntent(LID,self.scope,q.request_sha256,_hash(original),"d"*32,self.now,self.now+20)
        f=replace(q,nonce="e"*32)
        return i,DECISION.sign(intent_bytes(i)),q,original,f

    def ledger(self,**kwargs):
        l=AssessmentLedger(self.ap,**dict(identity(self.binding),**kwargs))
        self.addCleanup(l.close)
        return l

    def rows(self):
        with sqlite3.connect(self.ap) as db:
            return db.execute("SELECT * FROM assessment ORDER BY seq").fetchall()

    def assess(self,l,args,**overrides):
        return l.assess(*args,**dict(config(self.root,self.binding,lambda:self.now),**overrides))

    def fail(self,l,args,**overrides):
        with self.assertRaises(ActivationRejected):
            self.assess(l,args,**overrides)

    def test_exact_applied_assessment_only_and_data_byte_identical(self):
        args=self.prepare()
        before=[p.read_bytes() for p in (self.cp,self.sp,self.anchor)]
        l=self.ledger()
        r=self.assess(l,args)
        self.assertTrue(r.assessment_recorded)
        self.assertTrue(r.hold)
        self.assertFalse(r.release_authorized)
        self.assertFalse(r.deletion_authorized)
        self.assertEqual(before,[p.read_bytes() for p in (self.cp,self.sp,self.anchor)])
        self.assertEqual(r.record_sha256,_hash(self.rows()[0][1]))
        with self.assertRaises(ActivationRejected):
            DurableAnchorClient(journal_path=self.cp,journal_id=CID,scope=self.scope,client_key=WRITER,
                                 server_key=pub(SERVER),clock=lambda:self.now,transport=lambda _:None)

    def test_replay_same_decision_and_distinct_nonce_for_same_request_after_restart(self):
        args=self.prepare()
        l=self.ledger()
        self.assess(l,args)
        l.close()
        l=self.ledger()
        self.fail(l,args)
        i,_,q,original,f=args
        i=replace(i,nonce="1"*32)
        self.fail(l,(i,DECISION.sign(intent_bytes(i)),q,original,replace(f,nonce="2"*32)))
        self.assertEqual(len(self.rows()),1)

    def test_no_service_record_cannot_be_assessed_as_applied(self):
        args=self.prepare("client_before",83)
        self.fail(self.ledger(),args)
        self.assertEqual(self.rows(),[])

    def test_before_pending_service_cannot_be_assessed(self):
        args=self.prepare("service_before",81)
        self.fail(self.ledger(),args)

    def test_after_without_receipt_cannot_be_assessed(self):
        args=self.prepare("service_after",82)
        self.fail(self.ledger(),args)
        self.assertEqual(self.rows(),[])

    def test_wrong_signer_and_modified_intent(self):
        i,sig,q,original,f=self.prepare()
        l=self.ledger()
        self.fail(l,(i,OTHER.sign(intent_bytes(i)),q,original,f))
        self.fail(l,(replace(i,nonce="a"*32),sig,q,original,f))
        self.fail(l,(i,sig,q,original,f),observer_key=WRITER)
        self.assertEqual(self.rows(),[])

    def test_expired_decision_and_future_or_regressed_clock(self):
        args=self.prepare()
        l=self.ledger()
        self.now+=20
        self.fail(l,args)
        self.now-=21
        self.fail(l,args)

    def test_original_or_fresh_nonce_reuse_denied(self):
        i,sig,q,original,f=self.prepare()
        l=self.ledger()
        self.fail(l,(i,sig,q,original,replace(f,nonce=q.nonce)))
        self.fail(l,(i,sig,q,original,replace(f,nonce=i.nonce)))
        self.fail(l,(i,sig,q,original,replace(f,issued_at=i.issued_at-1)))
        self.assertEqual(self.rows(),[])

    def test_fresh_service_history_changed_even_when_anchor_unchanged(self):
        args=self.prepare()
        b=HeadAnchor(self.anchor,self.binding)
        s=DurableSyntheticAnchorService(b,journal_path=self.sp,journal_id=SID,
                       client_key=pub(WRITER),server_key=SERVER,clock=lambda:self.now)
        try:
            c=AnchorClient(scope=self.scope,client_key=WRITER,server_key=pub(SERVER),
                           clock=lambda:self.now,transport=s.dispatch)
            c.verify((1,"a"*64))
        finally:
            s.close()
            b.close()
        self.fail(self.ledger(),args)
        self.assertEqual(self.rows(),[])

    def test_anchor_advanced_after_original_observation(self):
        args=self.prepare()
        a=HeadAnchor(self.anchor,self.binding)
        try:
            a.advance((1,"a"*64),(2,"b"*64))
        finally:
            a.close()
        self.fail(self.ledger(),args)

    def test_active_cooperating_writer_prevents_assessment(self):
        args=self.prepare()
        l=self.ledger()
        a=HeadAnchor(self.anchor,self.binding)
        try:
            with self.assertRaises(BlockingIOError):
                self.assess(l,args)
        finally:
            a.close()
        self.assertEqual(self.rows(),[])

    def test_all_three_locks_held_during_append(self):
        args=self.prepare()
        l=self.ledger()
        original=l._append
        def verify(raw):
            with self.assertRaises(BlockingIOError):
                HeadAnchor(self.anchor,self.binding)
            from scripts.lantmateriet_durable_remote_anchor import RemoteJournal
            for path,role,jid in ((self.cp,"CLIENT",CID),(self.sp,"SERVICE",SID)):
                with self.assertRaises(BlockingIOError):
                    RemoteJournal(path,role=role,journal_id=jid,scope=self.scope,
                                  client_key=pub(WRITER),server_key=pub(SERVER))
            original(raw)
        with patch.object(l,"_append",side_effect=verify):
            self.assess(l,args)

    def test_actual_death_before_assessment_append_no_record(self):
        args=self.prepare()
        self.process(crash_assessment,(self.root,self.binding,*args,"before"),91)
        self.assertEqual(self.rows(),[])
        # Pure assessment can be explicitly resubmitted; no transaction replay.
        self.assess(self.ledger(),args)

    def test_actual_death_after_assessment_commit_replay_denied(self):
        args=self.prepare()
        self.process(crash_assessment,(self.root,self.binding,*args,"after"),92)
        self.assertEqual(len(self.rows()),1)
        self.fail(self.ledger(),args)

    def test_persisted_evidence_tamper_detected_on_reopen(self):
        args=self.prepare()
        l=self.ledger()
        self.assess(l,args)
        l.close()
        with sqlite3.connect(self.ap) as db:
            raw=db.execute("SELECT payload FROM assessment").fetchone()[0]
            r=_json(raw)
            r["signature"]="0"*128
            db.execute("UPDATE assessment SET payload=?",(_canonical(r),))
        with self.assertRaises(ActivationRejected):
            self.ledger()

    def test_independent_authority_and_store_identity(self):
        with self.assertRaises(ActivationRejected):
            self.ledger(decision_key=pub(OTHER))
        l=self.ledger()
        with self.assertRaises(BlockingIOError):
            self.ledger()
        l.close()
        with self.assertRaises(ActivationRejected):
            self.ledger(ledger_id="b"*64)
        self.ap.unlink()
        with self.assertRaises(FileNotFoundError):
            self.ledger()
        self.assertFalse(self.ap.exists())

    def test_append_failure_no_changes_to_pending_stores(self):
        args=self.prepare()
        before=[p.read_bytes() for p in (self.cp,self.sp,self.anchor)]
        l=self.ledger()
        with patch.object(l,"_append",side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(sqlite3.OperationalError):
                self.assess(l,args)
        self.assertEqual(before,[p.read_bytes() for p in (self.cp,self.sp,self.anchor)])
        self.assertEqual(self.rows(),[])

    def test_stale_signed_observation_bytes_not_substitutable(self):
        i,sig,q,original,f=self.prepare()
        l=self.ledger()
        other_q=replace(q,nonce="a"*32)
        other=observe_pending(other_q,client_key=pub(WRITER),server_key=pub(SERVER),
                              **config(self.root,self.binding,lambda:self.now))
        self.fail(l,(i,sig,other_q,other,f))

    def test_capacity_denies_append(self):
        args=self.prepare()
        with patch("scripts.lantmateriet_remote_anchor_reconciliation.MAX_RECORDS",0):
            self.fail(self.ledger(),args)
        self.assertEqual(self.rows(),[])


if __name__=="__main__":
    unittest.main()
