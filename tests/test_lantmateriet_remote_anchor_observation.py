"""Read-only independent diagnostics; real process death at durable boundaries."""
from dataclasses import replace
from pathlib import Path
import tempfile
import multiprocessing as mp
import os
import sqlite3
import sys
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_reader_head_anchor import HeadAnchor,provision_anchor,witness_genesis
from scripts.lantmateriet_durable_remote_anchor import (
    RemoteJournal,DurableAnchorClient,DurableSyntheticAnchorService,provision_remote_journal,
)
from scripts.lantmateriet_remote_head_anchor import AnchorClient,REQUEST,_frame
from scripts.lantmateriet_remote_anchor_observation import (
    ObservationChallenge,ObservationVerifier,observe_pending,DOMAIN,
)
from tests.test_lantmateriet_remote_head_anchor import WRITER,SERVER,OTHER,pub,NOW
from tests.test_lantmateriet_durable_remote_anchor import CID,SID,crash


@unittest.skipUnless(sys.platform=="linux","local SQLite observation fixture")
class ObservationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.binding=_canonical({"head_anchor_id":"e"*64,"registry_id":"d"*64})
        self.scope=_hash(self.binding)
        self.anchor=self.root/"anchor.sqlite"
        self.cp=self.root/"client.sqlite"
        self.sp=self.root/"service.sqlite"
        provision_anchor(self.anchor,self.binding)
        self.common=dict(scope=self.scope,client_key=pub(WRITER),server_key=pub(SERVER))
        provision_remote_journal(self.cp,role="CLIENT",journal_id=CID,**self.common)
        provision_remote_journal(self.sp,role="SERVICE",journal_id=SID,**self.common)
        self.before=(0,witness_genesis(self.binding))
        self.after=(1,"a"*64)
        self.now=NOW+1

    def crash(self,when,code):
        p=mp.get_context("spawn").Process(target=crash,args=(self.root,self.binding,when))
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,code)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def request(self):
        with sqlite3.connect(self.cp.resolve().as_uri()+"?mode=ro",uri=True) as db:
            return db.execute("SELECT frame FROM event WHERE phase='REQUEST' ORDER BY seq DESC LIMIT 1").fetchone()[0]

    def challenge(self,nonce="c"*32):
        return ObservationChallenge(self.scope,CID,SID,_hash(self.request()),nonce,self.now,self.now+20)

    def observe(self,q=None,**overrides):
        config=dict(binding=self.binding,client_path=self.cp,service_path=self.sp,anchor_path=self.anchor,
                    client_key=pub(WRITER),server_key=pub(SERVER),observer_key=OTHER,clock=lambda:self.now)
        return observe_pending(q or self.challenge(),**dict(config,**overrides))

    def verifier(self,**kwargs):
        config=dict(observer_key=pub(OTHER),client_key=pub(WRITER),server_key=pub(SERVER),clock=lambda:self.now)
        return ObservationVerifier(**dict(config,**kwargs))

    def files(self):
        return {p.name:p.read_bytes() for p in self.root.iterdir()}

    def check(self,classification):
        before=self.files()
        q=self.challenge()
        result=self.verifier().verify(q,self.observe(q))
        self.assertEqual(result["classification"],classification)
        self.assertIs(result["hold"],True)
        self.assertIs(result["release_authorized"],False)
        self.assertIs(result["deletion_authorized"],False)
        self.assertEqual(self.files(),before)
        return result

    def open_service(self):
        b=HeadAnchor(self.anchor,self.binding)
        self.addCleanup(b.close)
        s=DurableSyntheticAnchorService(b,journal_path=self.sp,journal_id=SID,
                                          client_key=pub(WRITER),server_key=SERVER,clock=lambda:self.now)
        self.addCleanup(s.close)
        return b,s

    def pending_client(self,s,op="CAS",conflict=False):
        def dropped(raw):
            s.dispatch(raw)
            raise TimeoutError("receipt lost")
        c=DurableAnchorClient(journal_path=self.cp,journal_id=CID,scope=self.scope,client_key=WRITER,
                               server_key=pub(SERVER),clock=lambda:self.now,transport=dropped)
        try:
            with self.assertRaises(ActivationRejected):
                if op=="VERIFY":
                    c.verify(self.before)
                else:
                    c.advance(self.before,(1,"b"*64) if conflict else self.after)
        finally:
            c.close()

    def test_actual_death_before_dispatch_no_service_record(self):
        self.crash("client_before",83)
        r=self.check("NO_SERVICE_RECORD_HOLD")
        self.assertEqual(r["anchor"],list(self.before))
        self.assertIsNone(r["service_receipt_sha256"])

    def test_actual_death_at_service_before_action(self):
        self.crash("service_before",81)
        self.check("BEFORE_UNCERTAIN_HOLD")

    def test_actual_death_after_provider_commit_without_receipt(self):
        self.crash("service_after",82)
        r=self.check("AFTER_WITHOUT_RECEIPT_HOLD")
        self.assertEqual(r["anchor"],list(self.after))
        self.assertIsNone(r["service_receipt_sha256"])

    def test_actual_death_after_service_receipt(self):
        self.crash("client_after",84)
        r=self.check("APPLIED_RECEIPT_HOLD")
        self.assertEqual(r["anchor"],list(self.after))
        self.assertIsNotNone(r["service_receipt_sha256"])
        b,s=self.open_service()
        with self.assertRaises(ActivationRejected):
            DurableAnchorClient(journal_path=self.cp,journal_id=CID,scope=self.scope,client_key=WRITER,
                                 server_key=pub(SERVER),clock=lambda:self.now,transport=s.dispatch)
        s.close()
        b.close()

    def test_match_receipt_is_not_write_authority(self):
        b,s=self.open_service()
        self.pending_client(s,op="VERIFY")
        s.close()
        b.close()
        self.check("MATCH_RECEIPT_HOLD")

    def test_conflict_receipt_is_not_success(self):
        b,s=self.open_service()
        client=AnchorClient(scope=self.scope,client_key=WRITER,server_key=pub(SERVER),
                            clock=lambda:self.now,transport=s.dispatch)
        client.advance(self.before,self.after)
        self.pending_client(s,conflict=True)
        s.close()
        b.close()
        self.check("CONFLICT_RECEIPT_HOLD")

    def test_historical_receipt_after_later_distinct_transition(self):
        self.crash("client_after",84)
        b,s=self.open_service()
        client=AnchorClient(scope=self.scope,client_key=WRITER,server_key=pub(SERVER),
                            clock=lambda:self.now,transport=s.dispatch)
        client.advance(self.after,(2,"b"*64))
        s.close()
        b.close()
        r=self.check("HISTORICAL_RECEIPT_HOLD")
        self.assertEqual(r["anchor"],[2,"b"*64])

    def test_same_nonce_different_authenticated_request(self):
        self.crash("client_before",83)
        b,s=self.open_service()
        body=_json(self.request())["body"]
        body["after"]=[1,"b"*64]
        s.dispatch(_frame(body,WRITER,REQUEST))
        s.close()
        b.close()
        self.check("NONCE_MISMATCH_HOLD")

    def test_unrelated_pending_service_action(self):
        self.crash("client_before",83)
        body=_json(self.request())["body"]
        body["nonce"]="d"*32
        j=RemoteJournal(self.sp,role="SERVICE",journal_id=SID,**self.common)
        try:
            j.reserve(_frame(body,WRITER,REQUEST),self.now)
        finally:
            j.close()
        self.check("UNRELATED_PENDING_HOLD")

    def test_divergent_anchor_does_not_infer_commit(self):
        self.crash("service_before",81)
        a=HeadAnchor(self.anchor,self.binding)
        try:
            a.advance(self.before,(1,"b"*64))
        finally:
            a.close()
        self.check("DIVERGENT_HOLD")

    def test_exact_after_without_service_record_never_success(self):
        self.crash("client_before",83)
        a=HeadAnchor(self.anchor,self.binding)
        try:
            a.advance(self.before,self.after)
        finally:
            a.close()
        self.check("DIVERGENT_HOLD")

    def test_challenge_exact_request_scope_and_identity(self):
        self.crash("client_before",83)
        q=self.challenge()
        for bad in (replace(q,request_sha256="b"*64),replace(q,scope="b"*64),
                    replace(q,service_journal_id="b"*64),replace(q,client_journal_id=SID),
                    replace(q,expires_at=q.issued_at+31)):
            with self.assertRaises(ActivationRejected):
                self.observe(bad)

    def test_receipt_replay_and_wrong_challenge(self):
        self.crash("client_after",84)
        q=self.challenge()
        raw=self.observe(q)
        verifier=self.verifier()
        verifier.verify(q,raw)
        with self.assertRaises(ActivationRejected):
            verifier.verify(q,raw)
        with self.assertRaises(ActivationRejected):
            self.verifier().verify(replace(q,nonce="b"*32),raw)
        self.now+=21
        with self.assertRaises(ActivationRejected):
            self.verifier().verify(q,raw)

    def test_independent_authority_and_tampered_signed_proof(self):
        self.crash("client_before",83)
        q=self.challenge()
        with self.assertRaises(ActivationRejected):
            self.observe(q,observer_key=SERVER)
        with self.assertRaises(ActivationRejected):
            self.verifier(observer_key=pub(WRITER))
        raw=self.observe(q)
        frame=_json(raw)
        frame["body"]["classification"]="APPLIED_RECEIPT_HOLD"
        with self.assertRaises(ActivationRejected):
            self.verifier().verify(q,_canonical(frame))
        for field,value in (("hold",False),("release_authorized",True),("deletion_authorized",True),
                            ("classification","APPLIED_RECEIPT_HOLD"),("classification",[]),
                            ("client_history_sha256","bad")):
            body=_json(raw)["body"]
            body[field]=value
            with self.assertRaises(ActivationRejected):
                self.verifier().verify(q,_frame(body,OTHER,DOMAIN))

    def test_lock_alias_missing_corrupt_or_hot_journal_rejected(self):
        self.crash("client_before",83)
        q=self.challenge()
        a=HeadAnchor(self.anchor,self.binding)
        try:
            with self.assertRaises(BlockingIOError):
                self.observe(q)
        finally:
            a.close()
        alias=self.root/"alias.sqlite"
        os.link(self.anchor,alias)
        with self.assertRaises(ActivationRejected):
            self.observe(q,client_path=alias)
        with self.assertRaises(FileNotFoundError):
            self.observe(q,service_path=self.root/"missing.sqlite")
        sidecar=Path(str(self.sp)+"-journal")
        sidecar.write_bytes(b"fixture")
        before=self.files()
        with self.assertRaises(ActivationRejected):
            self.observe(q)
        self.assertEqual(self.files(),before)
        sidecar.unlink()
        with sqlite3.connect(self.sp) as db:
            db.execute("CREATE TABLE unexpected (x INTEGER)")
        with self.assertRaises(ActivationRejected):
            self.observe(q)

    def test_readonly_entry_points_reject_mutations(self):
        self.crash("client_before",83)
        before=self.files()
        a=HeadAnchor(self.anchor,self.binding,observation_only=True)
        j=RemoteJournal(self.cp,role="CLIENT",journal_id=CID,observation_only=True,**self.common)
        try:
            with self.assertRaises(ActivationRejected):
                a.advance(self.before,self.after)
            with self.assertRaises(ActivationRejected):
                j.finish(b"invalid",self.now)
            with self.assertRaises(sqlite3.OperationalError):
                with a.transaction() as db:
                    db.execute("DELETE FROM anchor")
        finally:
            a.close()
            j.close()
        self.assertEqual(self.files(),before)

    def test_observation_clock_regression_and_expiry(self):
        self.crash("client_before",83)
        q=self.challenge()
        times=iter([self.now,self.now-1])
        with self.assertRaises(ActivationRejected):
            self.observe(q,clock=lambda:next(times))
        times=iter([self.now,self.now+21])
        with self.assertRaises(ActivationRejected):
            self.observe(q,clock=lambda:next(times))

    def test_bounded_verifier_cache_without_eviction(self):
        self.crash("client_before",83)
        q=self.challenge()
        verifier=self.verifier()
        with patch("scripts.lantmateriet_remote_anchor_observation.MAX_OBSERVATIONS",1):
            verifier.verify(q,self.observe(q))
            second=self.challenge("d"*32)
            with self.assertRaises(ActivationRejected):
                verifier.verify(second,self.observe(second))


if __name__=="__main__":
    unittest.main()
