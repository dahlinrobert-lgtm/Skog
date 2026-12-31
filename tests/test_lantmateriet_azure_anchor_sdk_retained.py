"""Scoped SDK retained checkpoint: real rollback, commit gaps and child calls."""
from contextlib import contextmanager
from dataclasses import dataclass
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected
from scripts.lantmateriet_azure_anchor_sdk_retained import (
    RetainedScopeSdkJournal,provision_retained_scope,
)
from tests.test_lantmateriet_azure_anchor_sdk_scope import cfg
from tests.test_lantmateriet_azure_anchor_sdk_generation import plan
from tests.test_lantmateriet_azure_anchor_sdk_deadline import Factory
from tests.test_lantmateriet_azure_anchor_sdk_journal import backup


@dataclass(frozen=True)
class RetainedFactory:
    trace: Path
    retained: Path

    @contextmanager
    def __call__(self,provider,case):
        with sqlite3.connect(self.retained.as_uri()+"?mode=ro",uri=True) as db:
            if db.execute("SELECT COUNT(*) FROM anchor").fetchone()!=(1,):
                raise AssertionError("independent retained admission missing before SDK")
        with Factory(self.trace)(provider,case) as session:
            yield session


def crash(parent,other,trace,seq):
    j=RetainedScopeSdkJournal(parent,other,**cfg())
    advance=j._journal._advance_retained
    def stop(before,after):
        advance(before,after)
        if after[0]==seq:
            os._exit(84+seq)
    j._journal._advance_retained=stop
    j.run(plan(j.provider,ledger=j.ledger),RetainedFactory(trace,j.retained.path))
    os._exit(99)


def race(parent,other,barrier,output,nonce):
    j=None
    try:
        barrier.wait(15)
        j=RetainedScopeSdkJournal(parent,other,**cfg())
        trace=parent/nonce
        r=j.run(plan(j.provider,ledger=j.ledger,nonce=nonce),RetainedFactory(trace,j.retained.path))
        output.put((r.snapshot.state,len(trace.read_text().splitlines())))
    except (ActivationRejected,BlockingIOError):
        output.put(("DENIED",0))
    finally:
        if j is not None:
            j.close()


@unittest.skipUnless(sys.platform=="linux","Linux retained fixture")
class RetainedScopeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.parent,self.other=self.base/"local",self.base/"separate"
        self.parent.mkdir()
        self.other.mkdir()
        provision_retained_scope(self.parent,self.other,**cfg())
        j=self.open()
        self.root,self.provider_path,self.provider_witness,self.journal,self.witness=j.paths
        self.db=self.journal/"supervisor.sqlite"
        self.retained=j.retained.path
        self.trace=self.base/"trace"
        j.close()

    def open(self):
        j=RetainedScopeSdkJournal(self.parent,self.other,**cfg())
        self.addCleanup(j.close)
        return j

    def attempt(self,j,case="ok",**kw):
        return j.run(plan(j.provider,ledger=j.ledger,**kw),
                     RetainedFactory(self.trace,self.retained),case)

    def calls(self):
        return len(self.trace.read_text().splitlines()) if self.trace.exists() else 0

    def paths(self):
        return (self.db,self.witness,self.provider_path,self.provider_witness,self.retained)

    def copies(self,paths):
        result=[]
        for i,path in enumerate(paths):
            dest=self.base/("backup-"+str(i))
            backup(path,dest)
            result.append((path,dest))
        return result

    def restore(self,copies):
        for path,source in copies:
            backup(source,path)

    def count(self,path,table):
        with sqlite3.connect(path) as db:
            return db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]

    def counts(self):
        return tuple(self.count(p,t) for p,t in zip(self.paths(),("event","anchor","event","anchor","anchor")))

    def no_reprovision(self):
        with self.assertRaises((ActivationRejected,FileExistsError)):
            provision_retained_scope(self.parent,self.other,**cfg())

    def denied(self):
        with self.assertRaises((ActivationRejected,FileNotFoundError)):
            self.open()

    def test_exact_cas_and_retained_restart(self):
        j=self.open()
        result=self.attempt(j)
        self.assertTrue(result.snapshot.cleanup_confirmed)
        self.assertTrue(result.snapshot.hold)
        self.assertFalse(result.snapshot.release_authorized)
        self.assertEqual(self.counts(),(2,2,1,1,2))
        self.assertEqual(self.calls(),7)
        j.close()
        k=self.open()
        self.assertEqual(k.status(),result.snapshot)
        with self.assertRaises(ActivationRejected):
            self.attempt(k,nonce="c"*32)
        self.assertEqual(self.calls(),7)

    def test_legacy_journals_cannot_open_even_fresh_protected_scope(self):
        from scripts.lantmateriet_azure_anchor_sdk_scope import ScopeSdkJournal,provision_scope
        from scripts.lantmateriet_azure_anchor_sdk_deadline import DeadlineScopeSdkJournal
        for kind in (ScopeSdkJournal,DeadlineScopeSdkJournal):
            with self.subTest(kind=kind),self.assertRaises(ActivationRejected):
                kind(self.parent,**cfg())
        with self.assertRaises(ActivationRejected):
            provision_scope(self.parent,**cfg())
        self.assertEqual(self.counts(),(0,0,0,0,0))
        self.assertEqual(self.open().status().state,"EMPTY_KEEP_HOLD")

    def test_existing_legacy_scope_not_adopted(self):
        from scripts.lantmateriet_azure_anchor_sdk_scope import provision_scope
        with tempfile.TemporaryDirectory() as tmp:
            local,other=Path(tmp)/"local",Path(tmp)/"retained"
            local.mkdir()
            other.mkdir()
            provision_scope(local,**cfg())
            with self.assertRaises(ActivationRejected):
                provision_retained_scope(local,other,**cfg())
            self.assertEqual(list(other.iterdir()),[])

    def test_exact_rotation(self):
        j=self.open()
        self.assertTrue(self.attempt(j,op="ROTATE").snapshot.cleanup_confirmed)
        self.assertEqual(j.provider.status().generation,2)
        self.assertEqual(self.counts(),(2,2,1,1,2))

    def test_lost_control_response_both_journal_copies_rollback(self):
        copies=self.copies((self.db,self.witness))
        j=self.open()
        self.assertEqual(self.attempt(j,"lost-control").snapshot.state,"PENDING_KEEP_HOLD")
        self.assertEqual(self.counts(),(1,1,0,0,1))
        j.close()
        self.restore(copies)
        self.assertEqual(self.counts(),(0,0,0,0,1))
        self.denied()
        self.no_reprovision()
        self.assertEqual(self.calls(),4)

    def test_all_four_local_stores_rollback_after_completion(self):
        copies=self.copies(self.paths()[:4])
        j=self.open()
        self.attempt(j)
        j.close()
        self.restore(copies)
        self.assertEqual(self.counts(),(0,0,0,0,2))
        self.denied()
        self.assertEqual(self.calls(),7)

    def test_retained_store_rollback_with_local_pair_intact(self):
        copies=self.copies((self.retained,))
        j=self.open()
        self.attempt(j)
        j.close()
        self.restore(copies)
        self.assertEqual(self.counts(),(2,2,1,1,0))
        self.denied()

    def test_same_count_retained_fork_rejected(self):
        j=self.open()
        self.attempt(j,"lost-control")
        j.close()
        with sqlite3.connect(self.retained) as db:
            db.execute("UPDATE anchor SET digest=? WHERE seq=1",("f"*64,))
        self.assertEqual(self.counts(),(1,1,0,0,1))
        self.denied()

    def test_retained_missing_no_automatic_recreation(self):
        self.retained.unlink()
        self.denied()
        self.no_reprovision()
        self.assertFalse(self.retained.exists())

    def test_entire_local_scope_deleted_no_reprovision(self):
        j=self.open()
        self.attempt(j,"lost-control")
        j.close()
        shutil.rmtree(self.root)
        self.denied()
        self.no_reprovision()
        self.assertFalse(self.root.exists())
        self.assertEqual(self.count(self.retained,"anchor"),1)

    def test_retained_symlink_rejected(self):
        path=self.other/"moved"
        self.retained.rename(path)
        self.retained.symlink_to(path)
        self.denied()

    def test_retained_hardlink_rejected(self):
        os.link(self.retained,self.other/"alias")
        self.denied()

    def test_external_inode_replaced_while_open(self):
        j=self.open()
        replacement=self.other/"replacement"
        backup(self.retained,replacement)
        os.replace(replacement,self.retained)
        with self.assertRaises(ActivationRejected):
            self.attempt(j)
        self.assertEqual(self.calls(),0)

    def test_same_or_nested_roots_rejected(self):
        sub=self.parent/"nested"
        sub.mkdir()
        for relation, other in (("same", self.parent), ("nested", sub), ("ancestor", self.base)):
            with self.subTest(relation=relation),self.assertRaises(ActivationRejected):
                provision_retained_scope(self.parent,other,**cfg())

    def test_partial_provision_reservation_never_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            local,other=Path(tmp)/"local",Path(tmp)/"retained"
            local.mkdir()
            other.mkdir()
            with patch("scripts.lantmateriet_azure_anchor_sdk_retained._provision_layout",
                       side_effect=OSError("synthetic provision failure")):
                with self.assertRaises(OSError):
                    provision_retained_scope(local,other,**cfg())
            self.assertEqual(len(list(other.iterdir())),1)
            with self.assertRaises(ActivationRejected):
                provision_retained_scope(local,other,**cfg())
            with self.assertRaises(FileNotFoundError):
                RetainedScopeSdkJournal(local,other,**cfg())

    def process_death(self,seq,calls):
        ctx=mp.get_context("spawn")
        p=ctx.Process(target=crash,args=(self.parent,self.other,self.trace,seq))
        p.start()
        try:
            p.join(20)
            self.assertEqual(p.exitcode,84+seq)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        self.assertEqual(self.calls(),calls)
        self.denied()

    def test_parent_death_after_retained_admission_before_primary_commit(self):
        copies=self.copies((self.db,self.witness))
        self.process_death(1,0)
        self.restore(copies)
        self.assertEqual(self.counts(),(0,0,0,0,1))
        self.denied()

    def test_parent_death_after_retained_outcome_before_primary_commit(self):
        self.process_death(2,7)
        self.assertEqual(self.counts(),(1,2,1,1,2))

    def test_actual_concurrent_processes_at_most_one_dispatch(self):
        ctx=mp.get_context("spawn")
        barrier,output=ctx.Barrier(2),ctx.Queue()
        ps=[ctx.Process(target=race,args=(self.parent,self.other,barrier,output,n*32)) for n in ("a","b")]
        try:
            for p in ps: p.start()
            for p in ps:
                p.join(25)
                self.assertEqual(p.exitcode,0)
            self.assertEqual(sorted(output.get(timeout=3) for _ in ps),
                             [("DENIED",0),("READBACK_VERIFIED_KEEP_HOLD",7)])
        finally:
            for p in ps:
                if p.is_alive():
                    p.kill()
                    p.join(5)
                p.close()
            output.close()
        self.assertEqual(self.counts(),(2,2,1,1,2))

    def test_all_copies_rollback_negative_control(self):
        # Even five stores cannot prove retention if all five are restored.
        copies=self.copies(self.paths())
        j=self.open()
        self.attempt(j,"lost-control")
        j.close()
        self.restore(copies)
        self.assertEqual(self.open().status().state,"EMPTY_KEEP_HOLD")
        self.assertEqual(self.calls(),4)  # No redispatch in negative control.


if __name__=="__main__":
    unittest.main()
