"""Actual spawned SDK workers with scope admission and confirmed reaping."""
from contextlib import contextmanager,ExitStack
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected
from scripts.lantmateriet_remote_anchor_supervisor_journal import _unseal
from scripts.lantmateriet_remote_head_anchor import _open
from scripts.lantmateriet_pinned_worker_supervisor import _block
from scripts.lantmateriet_azure_anchor_sdk_deadline import (
    DeadlineScopeSdkJournal,_CLEANUP,DOMAIN,_check_cleanup,
)
from scripts.lantmateriet_azure_anchor_sdk_scope import ScopeSdkJournal,provision_scope
from tests.test_lantmateriet_azure_anchor_sdk_scope import cfg
from tests.test_lantmateriet_azure_anchor_sdk_generation import plan,wire_for
from tests.test_lantmateriet_azure_anchor_sdk_journal import fixture


@dataclass(frozen=True)
class Factory:
    trace: Path

    @contextmanager
    def __call__(self,provider,case):
        # The child independently sees the committed admission and witness
        # before creating the actual terminal SDK clients.
        root=provider.path.parent
        for path,table in ((root/"journal"/"supervisor.sqlite","event"),
                           (root/"journal-witness","anchor")):
            with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
                if db.execute("SELECT COUNT(*) FROM "+table).fetchone()!=(1,):
                    raise AssertionError("durable admission missing before SDK")
        with ExitStack() as stack:
            w=wire_for(provider,trace=self.trace,fault_at=4 if case=="lost-control" else 0,
                       fault="lost" if case=="lost-control" else None)
            send=w.send
            def wrapped(*args,**kwargs):
                result=send(*args,**kwargs)
                if (case=="blocked-control" and len(w.steps)==4
                        or case=="blocked-readback" and len(w.steps)==5):
                    _block()
                return result
            w.send=wrapped
            yield fixture(stack,w)


@unittest.skipUnless(sys.platform=="linux","Linux direct child")
class DeadlineScopeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent=Path(tmp.name)
        provision_scope(self.parent,**cfg())
        self.trace=self.parent/"trace"
        self.factory=Factory(self.trace)

    def open(self,kind=DeadlineScopeSdkJournal):
        j=kind(self.parent,**cfg())
        self.addCleanup(j.close)
        return j

    def request(self,j,**kw):
        return plan(j.provider,ledger=j.ledger,**kw)

    def calls(self):
        return len(self.trace.read_text().splitlines()) if self.trace.exists() else 0

    def admission(self,j):
        with sqlite3.connect(j.paths[3]/"supervisor.sqlite") as db:
            return db.execute("SELECT payload FROM event WHERE seq=1").fetchone()[0]

    def assert_pending(self,j,r,calls,*,status=None,code=None):
        self.assertEqual(r.snapshot.state,"PENDING_KEEP_HOLD")
        self.assertFalse(r.snapshot.cleanup_confirmed)
        self.assertEqual(self.calls(),calls)
        a=self.admission(j)
        b=_check_cleanup(a,_unseal(a),None,r.cleanup)
        self.assertTrue(b["direct_child_reaped"])
        if status:
            self.assertEqual(b["status"],status)
        if code is not None:
            self.assertEqual(b["exit_code"],code)
        with sqlite3.connect(j.paths[3]/"supervisor.sqlite") as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM event").fetchone(),(1,))
        j.close()
        k=self.open()
        self.assertEqual(k.status().state,"PENDING_KEEP_HOLD")
        with self.assertRaises(ActivationRejected):
            k.run(self.request(k,nonce="c"*32),self.factory)
        self.assertEqual(self.calls(),calls)

    def test_exact_cas_and_reopen(self):
        j=self.open()
        r=j.run(self.request(j),self.factory)
        self.assertEqual(r.snapshot.state,"READBACK_VERIFIED_KEEP_HOLD")
        self.assertTrue(r.snapshot.cleanup_confirmed)
        self.assertTrue(r.snapshot.hold)
        self.assertFalse(r.snapshot.release_authorized)
        self.assertEqual(self.calls(),7)
        b=_open(r.cleanup,_CLEANUP.public_key(),DOMAIN)
        self.assertEqual(b["status"],"VERIFIED_KEEP_HOLD")
        self.assertEqual(b["exit_code"],0)
        self.assertLess(b["elapsed_ms"],b["deadline_ms"])
        self.assertEqual(j.provider.status().head[0],1)
        j.close()
        k=self.open()
        self.assertEqual(k.status(),r.snapshot)
        with self.assertRaises(ActivationRejected):
            k.run(self.request(k,nonce="c"*32),self.factory)
        self.assertEqual(self.calls(),7)

    def test_exact_rotation(self):
        j=self.open()
        r=j.run(self.request(j,op="ROTATE"),self.factory)
        self.assertTrue(r.snapshot.cleanup_confirmed)
        self.assertEqual(j.provider.status().generation,2)
        self.assertEqual(self.calls(),7)

    def test_legacy_scope_cannot_reopen_deadline_admission(self):
        j=self.open()
        j.run(self.request(j),self.factory)
        j.close()
        with self.assertRaises(ActivationRejected):
            self.open(ScopeSdkJournal)

    def test_invalid_budget_denied_before_admission(self):
        j=self.open()
        with self.assertRaises(ActivationRejected):
            j.run(self.request(j),self.factory,deadline_ms=True)
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")
        self.assertEqual(self.calls(),0)

    def test_foreign_request_denied_before_spawn(self):
        j=self.open()
        with self.assertRaises(ActivationRejected):
            j.run(plan(j.provider,ledger="3"*64),self.factory)
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")
        self.assertEqual(self.calls(),0)

    def failure(self,case,calls,status,*,budget=2500,code=None):
        j=self.open()
        r=j.run(self.request(j),self.factory,case,deadline_ms=budget)
        self.assert_pending(j,r,calls,status=status,code=code)

    def test_before_sdk_deadline(self):
        self.failure("before",0,"DEADLINE",budget=1200)

    def test_ignore_term_escalates_to_kill(self):
        self.failure("ignore-term",0,"DEADLINE",budget=1200,code=-9)

    def test_blocked_actual_control_put(self):
        self.failure("blocked-control",4,"DEADLINE",budget=1600)

    def test_blocked_actual_readback(self):
        self.failure("blocked-readback",5,"DEADLINE",budget=1600)

    def test_lost_control_response(self):
        self.failure("lost-control",4,"REJECTED")

    def test_after_provider_commit(self):
        self.failure("after-commit",7,"DEADLINE",budget=1600)

    def test_after_result_before_exit(self):
        self.failure("after-result",7,"DEADLINE",budget=1600)

    def test_missing_result(self):
        self.failure("missing-result",7,"REJECTED")

    def test_partial_result(self):
        self.failure("partial-result",7,"REJECTED")

    def test_bad_result(self):
        self.failure("bad-result",7,"REJECTED")

    def test_crash_after_result(self):
        self.failure("crash-result",7,"REJECTED",code=76)

    def test_witness_ahead_crash_denies_reopen(self):
        j=self.open()
        r=j.run(self.request(j),self.factory,"after-witness",deadline_ms=1600)
        self.assertEqual(r.snapshot.state,"PENDING_KEEP_HOLD")
        self.assertEqual(self.calls(),7)
        self.assertEqual(_open(r.cleanup,_CLEANUP.public_key(),DOMAIN)["status"],"DEADLINE")
        j.close()
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_no_outcome_if_cleanup_unconfirmed(self):
        j=self.open()
        # Real child exits normally; deliberately withhold cleanup confirmation.
        # This verifies the parent branch, not an actual unreapable OS process.
        from scripts.lantmateriet_pinned_worker_supervisor import _reap
        def unconfirmed(child):
            self.assertTrue(_reap(child))
            child.close()
            return False
        with patch("scripts.lantmateriet_azure_anchor_sdk_deadline._reap",side_effect=unconfirmed):
            r=j.run(self.request(j),self.factory)
        self.assertIsNone(r.cleanup)
        self.assertEqual(r.snapshot.state,"PENDING_KEEP_HOLD")
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
        self.assertEqual(self.calls(),7)

    def test_cleanup_tamper_rejected(self):
        j=self.open()
        r=j.run(self.request(j),self.factory)
        a_raw=self.admission(j)
        with sqlite3.connect(j.paths[3]/"supervisor.sqlite") as db:
            worker=bytes.fromhex(_unseal(db.execute("SELECT payload FROM event WHERE seq=2").fetchone()[0])["worker"])
        tampered=r.cleanup[:-2]+b"xx"
        with self.assertRaises(ActivationRejected):
            _check_cleanup(a_raw,_unseal(a_raw),worker,tampered)


if __name__=="__main__":
    unittest.main()
