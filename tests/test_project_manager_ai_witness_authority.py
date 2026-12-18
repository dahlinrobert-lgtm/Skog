import os
import sqlite3
import sys
import tempfile
import unittest
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import project_manager_ai_activation as a
import project_manager_ai_anchor_custody as ac
from project_manager_ai_readiness_custody import Custody
from project_manager_ai_witness_authority import WitnessAuthority, AuthorityHead, TTL
from project_manager_ai_evidence import LedgerError
from test_project_manager_ai_readiness_custody import make_fixture
from test_project_manager_ai_comparison import digest


def build(paths):
    t=make_fixture()
    pin=a.manifest_sha256(t.m)
    return t,pin,Custody(paths[0],t.m,pin,t.rehearsal)


def crash(paths,head,event,now,point,operation):
    t,pin,db=build(paths)

    class CrashAnchor(ac.AnchorCustody):
        def _checkpoint(self,stage):
            if stage==point:
                os._exit(73)

    class CrashAuthority(WitnessAuthority):
        def _checkpoint(self,stage):
            if stage==point:
                os._exit(73)

    w=CrashAuthority(paths[2],CrashAnchor(paths[1],db,pin),pin)
    if operation=="reserve":
        w.reserve(head,event,now)
    else:
        getattr(w,operation)(head,now)
    os._exit(74)


def compete(paths,head,event,now,bar,q):
    t,pin,db=build(paths)
    w=WitnessAuthority(paths[2],ac.AnchorCustody(paths[1],db,pin),pin)
    bar.wait(timeout=10)
    try:
        q.put(("accepted",w.reserve(head,event,now)))
    except LedgerError:
        q.put(("rejected",None))


class WitnessTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.paths=tuple(self.root/p for p in ("ledger","anchor","witness"))
        self.t,self.pin,self.db=build(self.paths)
        self.db.initialize()
        self.anchor=ac.AnchorCustody(self.paths[1],self.db,self.pin)
        self.anchor.initialize()
        self.w=self.reopen()
        self.head=self.w.initialize()
        self.now=self.t.now

    def reopen(self,paths=None):
        p=paths or self.paths
        db=Custody(p[0],self.t.m,self.pin,self.t.rehearsal)
        return WitnessAuthority(p[2],ac.AnchorCustody(p[1],db,self.pin),self.pin)

    def append(self,event):
        self.head=self.w.reserve(self.head,event,self.now)
        self.assertEqual(self.w.assess(self.head,self.now).status,"authority_pending_hold")
        self.w.stage(self.head,self.now)
        self.w.commit(self.head,self.now)
        self.w.acknowledge(self.head,self.now)
        self.head=self.w.seal(self.head,self.now)

    def fill(self):
        for kind in a.REQUIRED:
            self.append(self.t.att(kind))
            self.t.f.append(self.t.head(),self.t.att(kind))
        self.append(self.t.decision())

    def revocation(self):
        return a.Revocation(self.pin,self.t.m.owner_id,digest("revoked"))

    def assert_inert(self,r):
        self.assertFalse(r.execution_allowed)
        self.assertFalse(r.grant_allowed)
        self.assertFalse(r.promotion_evidence)

    def crash(self,head,event,point,operation):
        ctx=get_context("spawn")
        p=ctx.Process(target=crash,args=(self.paths,head,event,self.now,point,operation))
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join()
            self.fail("worker timeout")
        self.assertEqual(p.exitcode,73)

    def test_roundtrip_revoke_and_all_results_inert(self):
        self.fill()
        self.assertEqual(self.head.generation,16)
        r=self.reopen().assess(self.head,self.now)
        self.assertTrue(r.simulated_ready)
        self.assert_inert(r)
        self.append(self.revocation())
        self.assertEqual(self.head.generation,18)
        r=self.reopen().assess(self.head,self.now)
        self.assertEqual(r.status,"revoked_hold")
        self.assert_inert(r)

    def test_pre_stage_reservation_blocks_old_ready_state(self):
        self.fill()
        old=self.head
        self.head=self.w.reserve(old,self.revocation(),self.now)
        reopened=self.reopen()
        self.assertEqual(reopened.assess(old,self.now).status,"authority_hold")
        self.assertEqual(reopened.assess(self.head,self.now).status,"authority_pending_hold")
        self.assertEqual(reopened.inspect(self.head).reservation.before.generation,16)
        with self.assertRaises(LedgerError):
            reopened.reserve(self.head,self.revocation(),self.now)
        with self.assertRaises(LedgerError):
            reopened.seal(self.head,self.now)

    def test_crash_before_anchor_stage_commit_remains_reserved(self):
        self.fill()
        self.head=self.w.reserve(self.head,self.revocation(),self.now)
        self.crash(self.head,None,"before_anchor_commit","stage")
        w=self.reopen()
        self.assertEqual(w.assess(self.head,self.now).status,"authority_pending_hold")
        w.stage(self.head,self.now)
        w.commit(self.head,self.now)
        w.acknowledge(self.head,self.now)
        self.assertEqual(w.assess(w.seal(self.head,self.now),self.now).status,"revoked_hold")

    def test_crash_after_anchor_stage_lost_ack_recovers_exact_prediction(self):
        self.head=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        self.crash(self.head,None,"after_anchor_commit","stage")
        w=self.reopen()
        self.assertEqual(w.assess(self.head,self.now).status,"authority_pending_hold")
        with self.assertRaises(LedgerError):
            w.stage(self.head,self.now)
        w.commit(self.head,self.now)
        w.acknowledge(self.head,self.now)
        self.assertEqual(w.seal(self.head,self.now).generation,2)

    def test_crash_after_anchor_ack_lost_reply_exact_seal(self):
        self.head=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        self.w.stage(self.head,self.now)
        self.w.commit(self.head,self.now)
        self.crash(self.head,None,"after_anchor_commit","acknowledge")
        w=self.reopen()
        self.assertEqual(w.assess(self.head,self.now).status,"authority_pending_hold")
        with self.assertRaises(LedgerError):
            w.acknowledge(self.head,self.now)
        self.assertEqual(w.seal(self.head,self.now).generation,2)

    def test_crash_after_authority_reserve_lost_head_fails_closed(self):
        self.crash(self.head,self.t.att(a.REQUIRED[0]),"after_authority_commit","reserve")
        w=self.reopen()
        self.assertEqual(w.assess(self.head,self.now).status,"authority_hold")
        with self.assertRaises(LedgerError):
            w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)

    def test_crash_before_authority_seal_exact_retry(self):
        h=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        self.w.stage(h,self.now)
        self.w.commit(h,self.now)
        self.w.acknowledge(h,self.now)
        self.crash(h,None,"before_authority_commit","seal")
        w=self.reopen()
        # Explicit retry against the independently retained reservation pin.
        self.assertEqual(w.seal(h,self.now).generation,2)

    def test_crash_after_authority_seal_lost_pin_holds(self):
        h=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        self.w.stage(h,self.now)
        self.w.commit(h,self.now)
        self.w.acknowledge(h,self.now)
        self.crash(h,None,"after_authority_commit","seal")
        w=self.reopen()
        self.assertEqual(w.assess(h,self.now).status,"authority_hold")
        with self.assertRaises(LedgerError):
            w.seal(h,self.now)

    def test_owner_expiry_between_stage_and_commit_blocks_commit(self):
        for kind in a.REQUIRED:
            self.append(self.t.att(kind))
            self.t.f.append(self.t.head(),self.t.att(kind))
        owner=self.t.decision(expires_at=self.now+2)
        h=self.w.reserve(self.head,owner,self.now)
        self.w.stage(h,self.now)
        with self.assertRaises(LedgerError):
            self.w.commit(h,self.now+2)
        self.assertEqual(self.w.assess(h,self.now+2).status,"authority_pending_hold")

    def test_expired_reservation_no_stage_or_seal(self):
        h=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        for now in (self.now-1,self.now+TTL,True):
            for op in (self.w.stage,self.w.commit,self.w.acknowledge,self.w.seal):
                with self.assertRaises(LedgerError):
                    op(h,now)
        self.assertEqual(self.w.assess(h,self.now+TTL).status,"authority_pending_hold")

    def test_missing_stale_and_clock_rollback(self):
        old=self.head
        self.append(self.t.att(a.REQUIRED[0]))
        self.assertEqual(self.w.assess(old,self.now).status,"authority_hold")
        self.assertEqual(self.w.assess(None,self.now).status,"authority_hold")
        self.assertEqual(self.w.assess(self.head,self.now-1).status,"authority_clock_hold")
        with self.assertRaises(LedgerError):
            self.w.reserve(self.head,self.t.att(a.REQUIRED[1]),self.now-1)
        missing=self.root/"missing"
        w=self.reopen((self.paths[0],self.paths[1],missing))
        self.assertEqual(w.assess(self.head,self.now).status,"authority_hold")
        self.assertFalse(missing.exists())

    def test_exact_intent_cannot_be_substituted(self):
        h=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        r=self.w.inspect(h).reservation
        with self.assertRaises(LedgerError):
            self.anchor.stage(r.before,self.t.att(a.REQUIRED[1]),expected_pending=r.pending)
        # Simulate bypass by untrusted direct local caller; no seal or assessment accepts it.
        self.anchor.stage(r.before,self.t.att(a.REQUIRED[1]))
        for op in (self.w.stage,self.w.commit,self.w.acknowledge,self.w.seal):
            with self.assertRaises(LedgerError):
                op(h,self.now)
        self.assertEqual(self.w.assess(h,self.now).status,"authority_pending_hold")

    def test_two_processes_same_head_one_reservation(self):
        ctx=get_context("spawn")
        bar,q=ctx.Barrier(2),ctx.Queue()
        ps=[ctx.Process(target=compete,args=(self.paths,self.head,self.t.att(k),self.now,bar,q))
            for k in a.REQUIRED[:2]]
        try:
            for p in ps:
                p.start()
            for p in ps:
                p.join(15)
                self.assertEqual(p.exitcode,0)
            results=[q.get(timeout=5) for _ in ps]
            self.assertEqual(sorted(x[0] for x in results),["accepted","rejected"])
            winner=next(h for status,h in results if status=="accepted")
            self.assertIsNotNone(self.reopen().inspect(winner).reservation)
        finally:
            for p in ps:
                if p.is_alive():
                    p.kill()
                    p.join()
            q.close()
            q.join_thread()

    def test_three_local_files_rollback_current_authority_pin_rejects(self):
        self.fill()
        old=self.head
        copies=tuple(self.root/("old-"+p.name) for p in self.paths)
        for source,target in zip(self.paths,copies):
            with sqlite3.connect(source) as s,sqlite3.connect(target) as t:
                s.backup(t)
        self.append(self.revocation())
        restored=self.reopen(copies)
        self.assertEqual(restored.assess(self.head,self.now).status,"authority_hold")
        self.assertTrue(restored.assess(old,self.now).simulated_ready)

    def test_authority_tamper_and_invalid_bootstrap(self):
        self.append(self.t.att(a.REQUIRED[0]))
        with self.assertRaises(LedgerError):
            self.w.initialize()
        with self.assertRaises(LedgerError):
            WitnessAuthority(self.paths[1],self.anchor,self.pin)
        with sqlite3.connect(self.paths[2]) as db:
            db.execute("UPDATE records SET payload=CAST(payload || ' ' AS BLOB) WHERE generation=1")
        self.assertEqual(self.w.assess(self.head,self.now).status,"authority_hold")

    def test_wrong_order_cannot_advance(self):
        h=self.w.reserve(self.head,self.t.att(a.REQUIRED[0]),self.now)
        for op in (self.w.commit,self.w.acknowledge,self.w.seal):
            with self.assertRaises(LedgerError):
                op(h,self.now)
        self.w.stage(h,self.now)
        with self.assertRaises(LedgerError):
            self.w.acknowledge(h,self.now)
        self.w.commit(h,self.now)
        with self.assertRaises(LedgerError):
            self.w.seal(h,self.now)
        self.w.acknowledge(h,self.now)
        stable=self.w.seal(h,self.now)
        with self.assertRaises(LedgerError):
            self.w.seal(stable,self.now)


if __name__=="__main__":
    unittest.main()
