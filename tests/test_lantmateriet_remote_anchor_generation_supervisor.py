"""Cooperating local generation supervisor admission, crash and diagnostic tests."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash
from scripts.lantmateriet_remote_head_anchor import _frame,_own
from scripts.lantmateriet_remote_anchor_generation_supervisor import (
    GenerationSupervisor,provision,verify_observation,OBSERVATION,
)
from scripts.lantmateriet_remote_anchor_supervisor_journal import SupervisorJournal
from tests.test_lantmateriet_remote_anchor_writer_rotation import (
    OLD,NEW,FENCER,SERVICE,SID,NOW,service,make,provision as provider_provision,
)

OBSERVER = Ed25519PrivateKey.from_private_bytes(b"\x76"*32)
LEDGER,ANCHOR = "2"*64,"3"*64


def journal(base):
    return GenerationSupervisor(base/"supervisor",LEDGER,base/"witness",ANCHOR,
                                provider=service(base/"provider"),observer=_own(OBSERVER))


def crash(base,request,after):
    j = journal(base)
    original = j.provider.dispatch
    def dispatch(raw):
        if after:
            original(raw)
        os._exit(81)
    j.provider.dispatch = dispatch
    j.run(request)
    os._exit(99)


class GenerationSupervisorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.provider_path = self.base/"provider"
        provider_provision(self.provider_path,service_id=SID,writer_key=_own(OLD),
                           fence_key=_own(FENCER),service_key=_own(SERVICE))
        self.s = service(self.provider_path)
        provision(self.base/"supervisor",LEDGER,self.base/"witness",ANCHOR,
                  scope=self.s.scope,observer=_own(OBSERVER))
        self.raw = make(self.s,"CAS","a"*32)

    def open(self):
        j = journal(self.base)
        self.addCleanup(j.close)
        return j

    def challenge(self,j,**kw):
        q = {"journal":_hash(j.binding),"scope":self.s.scope,"nonce":"b"*32,
             "request_sha256":_hash(self.raw),"issued":NOW,"expires":NOW+20}
        q.update(kw)
        return q

    def observe(self,j,**kw):
        q = self.challenge(j,**kw)
        raw = j.observe(q,observer_key=OBSERVER,clock=lambda:NOW)
        b = verify_observation(q,raw,binding=j.binding,scope=self.s.scope,
                               observer=_own(OBSERVER),now=NOW)
        self.assertTrue(b["hold"])
        self.assertFalse(b["release"])
        return b

    def rotate(self):
        self.s.dispatch(make(self.s,"ROTATE","c"*32))

    def test_receipt_then_rotation_diagnostic(self):
        j = self.open()
        result = j.run(self.raw)
        self.assertEqual(result.state,"RECEIPT_KEEP_HOLD")
        self.assertFalse(result.cleanup_confirmed)
        self.rotate()
        b = self.observe(j)
        self.assertEqual((b["generation"],b["admitted_generation"]),(2,1))
        self.assertEqual(b["writer"],_hash(_own(NEW)))
        self.assertEqual(b["classification"],"EXACT_RECEIPT_KEEP_HOLD")
        self.assertEqual(j.status(),result)
        j.close()
        j = self.open()
        self.assertEqual(j.status(),result)
        with self.assertRaises(ActivationRejected):
            j.run(make(self.s,"CAS","d"*32,writer=NEW))

    def test_rotation_between_admission_and_dispatch(self):
        j = self.open()
        original = j.provider.dispatch
        def dispatch(raw):
            self.rotate()
            return original(raw)
        with patch.object(j.provider,"dispatch",side_effect=dispatch) as send:
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
            self.assertEqual(send.call_count,1)
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
        b = self.observe(j)
        self.assertEqual(b["classification"],"NO_EXACT_RECEIPT_KEEP_HOLD")
        self.assertEqual(b["generation"],2)
        with self.assertRaises(ActivationRejected):
            j.run(make(self.s,"CAS","d"*32,writer=NEW))

    def test_stale_admission_denied_before_dispatch(self):
        self.rotate()
        j = self.open()
        with patch.object(j.provider,"dispatch") as send:
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
            send.assert_not_called()
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")

    def actual_crash(self,after):
        p = mp.get_context("spawn").Process(target=crash,args=(self.base,self.raw,after))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,81)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        j = self.open()
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
        self.rotate()
        b = self.observe(j)
        self.assertEqual(b["classification"],"EXACT_RECEIPT_KEEP_HOLD" if after else "NO_EXACT_RECEIPT_KEEP_HOLD")
        with self.assertRaises(ActivationRejected):
            j.run(make(self.s,"CAS","d"*32,writer=NEW))
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")

    def test_real_death_after_admission_before_dispatch(self):
        self.actual_crash(False)

    def test_real_death_after_provider_commit_before_outcome(self):
        self.actual_crash(True)

    def test_outcome_survives_provider_rollback_but_observation_denied(self):
        backup = self.base/"old"
        with sqlite3.connect(self.provider_path) as db,sqlite3.connect(backup) as dest:
            db.backup(dest)
        j = self.open()
        j.run(self.raw)
        j.close()
        os.replace(backup,self.provider_path)
        j = self.open()
        self.assertEqual(j.status().state,"RECEIPT_KEEP_HOLD")
        with self.assertRaises(ActivationRejected):
            self.observe(j)  # witness retains exact outcome, provider does not

    def test_witness_rollback_denied(self):
        backup = self.base/"old"
        with sqlite3.connect(self.base/"witness") as db,sqlite3.connect(backup) as dest:
            db.backup(dest)
        j = self.open()
        j.run(self.raw)
        j.close()
        os.replace(backup,self.base/"witness")
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_challenge_wrong_scope_request_or_expiry(self):
        j = self.open()
        j.run(self.raw)
        for kw in ({"scope":"f"*64},{"journal":"f"*64},{"request_sha256":"f"*64},
                   {"expires":NOW},{"nonce":"bad"}):
            with self.subTest(kw=kw),self.assertRaises(ActivationRejected):
                self.observe(j,**kw)
        with self.assertRaises(ActivationRejected):
            j.observe(self.challenge(j),observer_key=OLD,clock=lambda:NOW)

    def test_observation_tampering_and_signed_semantics(self):
        j = self.open()
        j.run(self.raw)
        q = self.challenge(j)
        def verify(raw,**kw):
            return verify_observation(q,raw,binding=j.binding,scope=self.s.scope,
                                      observer=_own(OBSERVER),now=kw.get("now",NOW))
        raw = j.observe(q,observer_key=OBSERVER,clock=lambda:NOW)
        b = verify(raw)
        for kw in ({"release":True},{"generation":2},{"witness":[1,"a"*64]},
                   {"receipt_sha256":None},{"request_sha256":"f"*64}):
            with self.subTest(kw=kw),self.assertRaises(ActivationRejected):
                verify(_frame(dict(b,**kw),OBSERVER,OBSERVATION))
        with self.assertRaises(ActivationRejected):
            verify(_frame(b,OLD,OBSERVATION))
        with self.assertRaises(ActivationRejected):
            verify(raw,now=NOW+20)

    def test_observer_cannot_be_writer(self):
        self.s.dispatch(make(self.s,"ROTATE","c"*32,new=OBSERVER))
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_legacy_cannot_adopt_generation_journal(self):
        with self.assertRaises(ActivationRejected):
            SupervisorJournal(self.base/"supervisor",LEDGER)

    def test_wrong_service_receipt_leaves_pending(self):
        j = self.open()
        with patch.object(j.provider,"dispatch",return_value=b"not receipt"):
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
        self.assertEqual(self.observe(j)["classification"],"NO_EXACT_RECEIPT_KEEP_HOLD")

    def test_overlapping_supervisor_denied(self):
        j = self.open()
        with self.assertRaises((ActivationRejected,BlockingIOError)):
            self.open()
        j.run(self.raw)

    def test_new_generation_admission_and_readonly_diagnostic(self):
        self.rotate()
        self.raw = make(self.s,"CAS","a"*32,writer=NEW)
        j = self.open()
        j.run(self.raw)
        files = [self.provider_path,self.base/"supervisor"/"supervisor.sqlite",self.base/"witness"]
        before = [p.read_bytes() for p in files]
        b = self.observe(j)
        self.assertEqual((b["generation"],b["admitted_generation"]),(2,2))
        self.assertEqual(before,[p.read_bytes() for p in files])

    def test_pending_admitted_generation_rollback_denied(self):
        backup = self.base/"old"
        with sqlite3.connect(self.provider_path) as db,sqlite3.connect(backup) as dest:
            db.backup(dest)
        self.rotate()
        self.raw = make(self.s,"CAS","a"*32,writer=NEW)
        j = self.open()
        with patch.object(j.provider,"dispatch",side_effect=ActivationRejected("uncertain")):
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
        j.close()
        os.replace(backup,self.provider_path)
        j = self.open()
        with self.assertRaises(ActivationRejected):
            self.observe(j)

    def test_empty_observation_denied(self):
        j = self.open()
        with self.assertRaises(ActivationRejected):
            self.observe(j)
