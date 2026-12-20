"""Scope-wide admission through the real offline SDK and retained four stores."""
from contextlib import ExitStack
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_json
from scripts.lantmateriet_remote_head_anchor import _own
from scripts.lantmateriet_azure_anchor_sdk_scope import ScopeSdkJournal,provision_scope
from scripts.lantmateriet_azure_anchor_sdk_wire import CONTROL_NAME,WireHold
from tests.test_lantmateriet_azure_anchor_sdk_generation import plan,wire_for
from tests.test_lantmateriet_azure_anchor_sdk_journal import fixture,backup
from tests.test_lantmateriet_remote_anchor_provider_witness import WID
from tests.test_lantmateriet_remote_anchor_writer_rotation import OLD,FENCER,SERVICE,SID,NOW


def cfg():
    return dict(service_id=SID,witness_id=WID,writer_key=_own(OLD),fence_key=_own(FENCER),
                service_key=SERVICE,clock=lambda:NOW)


def child(parent,trace,where):
    j=ScopeSdkJournal(parent,**cfg())
    with ExitStack() as stack:
        wire=wire_for(j.provider,trace=trace,crash_at=4 if where=="control" else 0)
        s=fixture(stack,wire)
        if where=="before-sdk":
            s.bind_gate=lambda gate:os._exit(78)
        if where=="provider-commit":
            append=j._journal._append
            def stop(db,seq,body):
                if seq==2:
                    os._exit(83)
                append(db,seq,body)
            j._journal._append=stop
        j.run(plan(j.provider,ledger=j.ledger),s)
    os._exit(99)


def race(parent,barrier,output,nonce):
    j=None
    try:
        barrier.wait(15)
        j=ScopeSdkJournal(parent,**cfg())
        with ExitStack() as stack:
            w=wire_for(j.provider)
            s=fixture(stack,w)
            try:
                j.run(plan(j.provider,ledger=j.ledger,nonce=nonce),s)
                output.put(("COMPLETE",len(w.steps)))
            except ActivationRejected:
                output.put(("DENIED",len(w.steps)))
    except (ActivationRejected,BlockingIOError):
        output.put(("DENIED",0))
    finally:
        if j is not None:
            j.close()


@unittest.skipUnless(sys.platform=="linux","Linux scope fixture")
class ScopeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent=Path(tmp.name)
        provision_scope(self.parent,**cfg())
        j=self.open()
        self.root,self.provider_path,self.provider_witness,self.journal,self.witness=j.paths
        self.db=self.journal/"supervisor.sqlite"
        self.trace=self.parent/"trace"
        j.close()

    def open(self):
        j=ScopeSdkJournal(self.parent,**cfg())
        self.addCleanup(j.close)
        return j

    def request(self,j,**kw):
        return plan(j.provider,ledger=j.ledger,**kw)

    def attempt(self,j,request=None,**kw):
        with ExitStack() as stack:
            w=wire_for(j.provider,**kw)
            s=fixture(stack,w)
            return j.run(request or self.request(j),s),w

    def denied(self,j,request=None):
        with ExitStack() as stack:
            w=wire_for(j.provider)
            s=fixture(stack,w)
            with self.assertRaises(ActivationRejected):
                j.run(request or self.request(j,nonce="c"*32),s)
            self.assertEqual(w.steps,[])

    def no_reprovision(self):
        with self.assertRaises(ActivationRejected):
            provision_scope(self.parent,**cfg())

    def test_completed_scope_denies_distinct_request_and_rotation(self):
        j=self.open()
        result,w=self.attempt(j)
        self.assertEqual(len(w.steps),7)
        self.assertTrue(result.hold)
        self.assertFalse(result.release_authorized)
        ids=(j.ledger,j.anchor_id)
        j.close()
        self.no_reprovision()
        k=self.open()
        self.assertEqual(ids,(k.ledger,k.anchor_id))
        self.denied(k)
        self.denied(k,self.request(k,op="ROTATE",nonce="d"*32))
        self.assertEqual(k.status().state,"READBACK_VERIFIED_KEEP_HOLD")

    def test_lost_control_ack_denies_fresh_request_after_restart(self):
        j=self.open()
        with ExitStack() as stack:
            w=wire_for(j.provider,fault_at=4,fault="lost")
            with self.assertRaises(WireHold):
                j.run(self.request(j),fixture(stack,w))
            self.assertEqual(len(w.steps),4)
            self.assertEqual(_json(w.objects[CONTROL_NAME][0])["head"][0],1)
            self.assertEqual(j.provider.status().head[0],0)
        j.close()
        self.no_reprovision()
        k=self.open()
        self.assertEqual(k.status().state,"PENDING_KEEP_HOLD")
        self.denied(k)

    def test_foreign_ledger_request_denied_without_consumption(self):
        j=self.open()
        self.denied(j,plan(j.provider,ledger="3"*64))
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")
        self.assertEqual(len(self.attempt(j)[1].steps),7)

    def test_simultaneous_open_denied_without_alternate_pair(self):
        j=self.open()
        with self.assertRaises((ActivationRejected,BlockingIOError)):
            self.open()
        j.close()
        self.assertEqual(self.open().status().state,"EMPTY_KEEP_HOLD")

    def test_missing_both_journal_stores_never_reprovisioned(self):
        j=self.open()
        self.attempt(j)
        j.close()
        shutil.rmtree(self.journal)
        self.witness.unlink()
        self.no_reprovision()
        with self.assertRaises((ActivationRejected,FileNotFoundError)):
            self.open()
        self.assertFalse(self.journal.exists())
        self.assertFalse(self.witness.exists())

    def test_partial_provision_never_resumed(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            with patch("scripts.lantmateriet_azure_anchor_sdk_scope.provision_journal",
                       side_effect=OSError("synthetic provision failure")):
                with self.assertRaises(OSError):
                    provision_scope(parent,**cfg())
            with self.assertRaises(ActivationRejected):
                provision_scope(parent,**cfg())
            with self.assertRaises((ActivationRejected,FileNotFoundError)):
                ScopeSdkJournal(parent,**cfg())

    def test_wrong_trusted_configuration_does_not_create_scope(self):
        options=cfg()
        options["witness_id"]="8"*64
        before=set(self.parent.iterdir())
        with self.assertRaises(ActivationRejected):
            ScopeSdkJournal(self.parent,**options)
        self.assertEqual(set(self.parent.iterdir()),before)

    def test_fresh_scope_rotation_only_once(self):
        j=self.open()
        result,w=self.attempt(j,self.request(j,op="ROTATE"))
        self.assertEqual(len(w.steps),7)
        self.assertTrue(result.hold)
        self.assertEqual(j.provider.status().generation,2)
        j.close()
        k=self.open()
        self.denied(k,self.request(k,op="ROTATE",nonce="d"*32))

    def test_missing_provider_witness_denies(self):
        self.provider_witness.unlink()
        self.no_reprovision()
        with self.assertRaises((ActivationRejected,FileNotFoundError)):
            self.open()

    def test_symlink_scope_alias_denied(self):
        moved=self.parent/"moved"
        self.root.rename(moved)
        self.root.symlink_to(moved,target_is_directory=True)
        self.no_reprovision()
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_journal_rollback_with_retained_witness_denied(self):
        old=self.parent/"old"
        backup(self.db,old)
        j=self.open()
        self.attempt(j)
        j.close()
        backup(old,self.db)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_witness_rollback_with_retained_journal_denied(self):
        old=self.parent/"old"
        backup(self.witness,old)
        j=self.open()
        self.attempt(j)
        j.close()
        backup(old,self.witness)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_actual_process_death(self):
        for where,code,calls in (("before-sdk",78,0),("control",79,4),("provider-commit",83,7)):
            with self.subTest(where=where),tempfile.TemporaryDirectory() as tmp:
                parent=Path(tmp)
                trace=parent/"trace"
                provision_scope(parent,**cfg())
                p=mp.get_context("spawn").Process(target=child,args=(parent,trace,where))
                p.start()
                try:
                    p.join(20)
                    self.assertEqual(p.exitcode,code)
                finally:
                    if p.is_alive():
                        p.kill()
                        p.join(5)
                    p.close()
                self.assertEqual(len(trace.read_text().splitlines()) if trace.exists() else 0,calls)
                j=ScopeSdkJournal(parent,**cfg())
                try:
                    self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
                    self.denied(j)
                finally:
                    j.close()

    def test_two_processes_only_one_dispatch(self):
        ctx=mp.get_context("spawn")
        barrier,output=ctx.Barrier(2),ctx.Queue()
        ps=[ctx.Process(target=race,args=(self.parent,barrier,output,n*32)) for n in ("a","b")]
        try:
            for p in ps: p.start()
            for p in ps:
                p.join(25)
                self.assertEqual(p.exitcode,0)
            self.assertEqual(sorted(output.get(timeout=3) for _ in ps),[("COMPLETE",7),("DENIED",0)])
        finally:
            for p in ps:
                if p.is_alive():
                    p.kill()
                    p.join(5)
                p.close()
            output.close()
        self.denied(self.open())

    def test_coordinated_rollback_negative_control(self):
        # Both journal stores roll back after a lost response: no provider event
        # exists to detect it. Explicitly document the limit without redispatch.
        old,oldw=self.parent/"old",self.parent/"oldw"
        backup(self.db,old)
        backup(self.witness,oldw)
        j=self.open()
        with self.assertRaises(WireHold):
            self.attempt(j,fault_at=4,fault="lost")
        j.close()
        backup(old,self.db)
        backup(oldw,self.witness)
        self.assertEqual(self.open().status().state,"EMPTY_KEEP_HOLD")


if __name__=="__main__":
    unittest.main()
