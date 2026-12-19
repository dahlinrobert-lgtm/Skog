"""Actual process-death, restart and durable replay tests; no network."""
from pathlib import Path
import tempfile
import multiprocessing as mp
import os
import shutil
import sqlite3
import sys
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_reader_head_anchor import HeadAnchor,provision_anchor,witness_genesis
from scripts.lantmateriet_durable_remote_anchor import (
    DurableAnchorClient,DurableSyntheticAnchorService,RemoteJournal,provision_remote_journal,
)
from tests.test_lantmateriet_remote_head_anchor import WRITER,SERVER,OTHER,pub,NOW

CID="1"*64
SID="2"*64


def crash(root,binding,when):
    backend=HeadAnchor(root/"anchor.sqlite",binding)
    service=DurableSyntheticAnchorService(backend,journal_path=root/"service.sqlite",journal_id=SID,
                                          client_key=pub(WRITER),server_key=SERVER,clock=lambda:NOW)
    if when=="service_before":
        # REQUEST persisted but provider action not attempted.
        original=service._before_action
        def fail(raw,now):
            original(raw,now)
            os._exit(81)
        service._before_action=fail
    if when=="service_after":
        service._after_action=lambda *_:os._exit(82)
    def transport(raw):
        if when=="client_before":
            os._exit(83)
        response=service.dispatch(raw)
        if when=="client_after":
            os._exit(84)
        return response
    client=DurableAnchorClient(journal_path=root/"client.sqlite",journal_id=CID,scope=_hash(binding),
                               client_key=WRITER,server_key=pub(SERVER),clock=lambda:NOW,
                               transport=transport)
    client.advance((0,witness_genesis(binding)),(1,"a"*64))
    os._exit(99)


@unittest.skipUnless(sys.platform=="linux","local SQLite durable protocol fixture")
class DurableRemoteTests(unittest.TestCase):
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
        self.now=NOW
        self.calls=[]

    def backend(self):
        b=HeadAnchor(self.anchor,self.binding)
        self.addCleanup(b.close)
        return b

    def service(self,b,**overrides):
        config=dict(journal_path=self.sp,journal_id=SID,client_key=pub(WRITER),
                    server_key=SERVER,clock=lambda:self.now)
        s=DurableSyntheticAnchorService(b,**dict(config,**overrides))
        self.addCleanup(s.close)
        return s

    def client(self,s,**overrides):
        def transport(raw):
            self.calls.append(raw)
            return s.dispatch(raw)
        config=dict(journal_path=self.cp,journal_id=CID,scope=self.scope,client_key=WRITER,
                    server_key=pub(SERVER),clock=lambda:self.now,transport=transport)
        c=DurableAnchorClient(**dict(config,**overrides))
        self.addCleanup(c.close)
        return c

    def rows(self,path):
        with sqlite3.connect(path) as db:
            return db.execute("SELECT seq,phase,frame,observed FROM event ORDER BY seq").fetchall()

    def current(self,b):
        with b.transaction() as db:
            return b.scan(db)

    def fork_crash(self,when,code):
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

    def test_normal_durable_order_and_restart(self):
        b=self.backend()
        s=self.service(b)
        def transport(raw):
            self.assertEqual(self.rows(self.cp)[-1][1],"REQUEST")
            reply=s.dispatch(raw)
            self.assertEqual(self.rows(self.sp)[-1][1],"RECEIPT")
            return reply
        c=self.client(s,transport=transport)
        c.advance(self.before,self.after)
        self.assertEqual(self.rows(self.cp)[-1][1],"RECEIPT")
        c.close()
        s.close()
        b.close()
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        c.verify(self.after)
        c.advance(self.after,(2,"b"*64))
        self.assertEqual(self.current(b),(2,"b"*64))
        self.assertEqual(len(self.rows(self.cp)),6)
        self.assertEqual(len(self.rows(self.sp)),6)

    def test_actual_death_after_client_intent_before_dispatch(self):
        self.fork_crash("client_before",83)
        b=self.backend()
        s=self.service(b)
        self.assertEqual(self.current(b),self.before)
        self.assertEqual([x[1] for x in self.rows(self.cp)],["REQUEST"])
        self.assertEqual(self.rows(self.sp),[])
        with self.assertRaises(ActivationRejected):
            self.client(s)
        self.assertEqual(self.calls,[])

    def test_actual_death_after_service_reservation_before_action(self):
        self.fork_crash("service_before",81)
        b=self.backend()
        self.assertEqual(self.current(b),self.before)
        self.assertEqual([x[1] for x in self.rows(self.sp)],["REQUEST"])
        with self.assertRaises(ActivationRejected):
            self.service(b)
        with self.assertRaises(ActivationRejected):
            self.client(None)

    def test_actual_death_after_provider_commit_before_service_receipt(self):
        self.fork_crash("service_after",82)
        b=self.backend()
        self.assertEqual(self.current(b),self.after)
        self.assertEqual([x[1] for x in self.rows(self.sp)],["REQUEST"])
        with self.assertRaises(ActivationRejected):
            self.service(b)
        with self.assertRaises(ActivationRejected):
            self.client(None)

    def test_actual_death_after_service_receipt_before_client_confirmation(self):
        self.fork_crash("client_after",84)
        b=self.backend()
        self.assertEqual(self.current(b),self.after)
        s=self.service(b)
        self.assertEqual([x[1] for x in self.rows(self.sp)],["REQUEST","RECEIPT"])
        with self.assertRaises(ActivationRejected):
            self.client(s)
        self.assertEqual([x[1] for x in self.rows(self.cp)],["REQUEST"])

    def test_timeout_unknown_never_cleared_by_new_client(self):
        b=self.backend()
        s=self.service(b)
        def dropped(raw):
            s.dispatch(raw)
            raise TimeoutError("receipt lost")
        c=self.client(s,transport=dropped)
        with self.assertRaises(ActivationRejected):
            c.advance(self.before,self.after)
        self.assertTrue(c.held)
        c.close()
        with self.assertRaises(ActivationRejected):
            self.client(s)

    def test_replay_of_verify_and_cas_after_service_restart(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        c.verify(self.before)
        c.advance(self.before,self.after)
        c.close()
        s.close()
        s=self.service(b)
        for raw in self.calls:
            with self.assertRaises(ActivationRejected):
                s.dispatch(raw)
        self.assertEqual(self.current(b),self.after)
        self.assertEqual(len(self.rows(self.sp)),4)

    def test_client_nonce_reuse_after_restart_never_dispatches(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s,nonce=lambda:"f"*32)
        c.verify(self.before)
        c.close()
        c=self.client(s,nonce=lambda:"f"*32)
        with self.assertRaises(ActivationRejected):
            c.advance(self.before,self.after)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.current(b),self.before)

    def test_clock_regression_after_restart_rejected_by_both(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        c.verify(self.before)
        c.close()
        s.close()
        self.now-=1
        s=self.service(b)
        c=self.client(s)
        with self.assertRaises(ActivationRejected):
            c.verify(self.before)
        # A freshly signed request with new nonce and older clock is also denied server-side.
        from scripts.lantmateriet_remote_head_anchor import AnchorClient
        volatile=AnchorClient(scope=self.scope,client_key=WRITER,server_key=pub(SERVER),
                              clock=lambda:self.now,transport=s.dispatch)
        with self.assertRaises(ActivationRejected):
            volatile.verify(self.before)
        self.assertEqual(len(self.rows(self.sp)),2)

    def test_signed_conflict_service_durable_client_pending(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        c.advance(self.before,self.after)
        with self.assertRaises(ActivationRejected):
            c.advance(self.before,(1,"b"*64))
        self.assertEqual(_json(self.rows(self.sp)[-1][2])["body"]["result"],"CONFLICT")
        c.close()
        s.close()
        self.service(b)
        with self.assertRaises(ActivationRejected):
            self.client(None)

    def test_receipt_tampering_and_missing_journal_denied(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        c.verify(self.before)
        c.close()
        with sqlite3.connect(self.cp) as db:
            raw=db.execute("SELECT frame FROM event WHERE seq=2").fetchone()[0]
            data=_json(raw)
            data["body"]["issued"]=NOW-1
            db.execute("UPDATE event SET frame=? WHERE seq=2",(_canonical(data),))
        with self.assertRaises(ActivationRejected):
            self.client(s)
        self.cp.unlink()
        with self.assertRaises(FileNotFoundError):
            self.client(s)
        self.assertFalse(self.cp.exists())

    def test_role_identity_alias_and_exclusive_lock(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        with self.assertRaises((BlockingIOError,ActivationRejected)):
            self.client(s)
        c.close()
        with self.assertRaises(ActivationRejected):
            self.client(s,journal_id=SID)
        with self.assertRaises(BlockingIOError):
            self.client(s,journal_path=self.sp)
        s.close()
        with self.assertRaises(ActivationRejected):
            self.client(s,journal_path=self.sp)
        with self.assertRaises(ActivationRejected):
            self.service(b,journal_path=self.anchor)
        with self.assertRaises(ActivationRejected):
            self.client(s,server_key=pub(OTHER))

    def test_service_backend_rollback_denied_on_restart(self):
        b=self.backend()
        old=self.root/"old.sqlite"
        with sqlite3.connect(self.anchor) as src,sqlite3.connect(old) as dst:
            src.backup(dst)
        s=self.service(b)
        c=self.client(s)
        c.advance(self.before,self.after)
        c.close()
        s.close()
        b.close()
        shutil.copyfile(old,self.anchor)
        b=self.backend()
        with self.assertRaises(ActivationRejected):
            self.service(b)

    def test_service_older_ledger_or_empty_replacement_denied(self):
        old=self.root/"old.sqlite"
        with sqlite3.connect(self.sp) as src,sqlite3.connect(old) as dst:
            src.backup(dst)
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        c.advance(self.before,self.after)
        s.close()
        shutil.copyfile(old,self.sp)
        with self.assertRaises(ActivationRejected):
            self.service(b)

    def test_in_process_service_journal_pending_blocks_second_nonce(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        with patch.object(s.journal,"finish",side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(ActivationRejected):
                c.advance(self.before,self.after)
        self.assertEqual(self.current(b),self.after)
        from scripts.lantmateriet_remote_head_anchor import AnchorClient
        other=AnchorClient(scope=self.scope,client_key=WRITER,server_key=pub(SERVER),
                           clock=lambda:self.now,transport=s.dispatch)
        with self.assertRaises(ActivationRejected):
            other.advance(self.after,(2,"b"*64))
        self.assertEqual(self.current(b),self.after)
        self.assertEqual([x[1] for x in self.rows(self.sp)],["REQUEST"])

    def test_journal_replacement_inode_and_hardlink_rejected(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        copied=self.root/"copied.sqlite"
        shutil.copyfile(self.cp,copied)
        os.replace(copied,self.cp)
        with self.assertRaises(ActivationRejected):
            c.advance(self.before,self.after)
        self.assertEqual(self.calls,[])
        alias=self.root/"alias.sqlite"
        os.link(self.anchor,alias)
        with self.assertRaises(ActivationRejected):
            self.service(b,journal_path=alias)

    def test_capacity_stops_before_transport(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        with patch("scripts.lantmateriet_durable_remote_anchor.MAX_JOURNAL_CALLS",1):
            c.verify(self.before)
            with self.assertRaises(ActivationRejected):
                c.advance(self.before,self.after)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.current(b),self.before)

    def test_failed_client_receipt_persistence_leaves_pending(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        with patch.object(c.journal,"finish",side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(ActivationRejected):
                c.advance(self.before,self.after)
        self.assertEqual(self.current(b),self.after)
        c.close()
        with self.assertRaises(ActivationRejected):
            self.client(s)

    def test_failed_service_intent_persistence_prevents_provider_write(self):
        b=self.backend()
        s=self.service(b)
        c=self.client(s)
        with patch.object(s.journal,"reserve",side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(ActivationRejected):
                c.advance(self.before,self.after)
        self.assertEqual(self.current(b),self.before)
        self.assertEqual(self.rows(self.sp),[])
        self.assertEqual([x[1] for x in self.rows(self.cp)],["REQUEST"])


if __name__=="__main__":
    unittest.main()
