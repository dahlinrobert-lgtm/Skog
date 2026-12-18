import os
import json
import sqlite3
import sys
import tempfile
import unittest
from dataclasses import replace
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import test_project_manager_ai_activation as fixture_tests
from test_project_manager_ai_comparison import digest
import project_manager_ai_activation as a
import project_manager_ai_coordination as c
from project_manager_ai_evidence import LedgerError, MAX_BYTES
from project_manager_ai_readiness_custody import Custody, Head


def make_fixture():
    test = fixture_tests.ActivationTests()
    test.setUpClass()
    test.setUp()
    return test


def crash_commit(path, pending, stage):
    t = make_fixture()

    class Crash(Custody):
        def _checkpoint(self, observed):
            if observed == stage:
                os._exit(73)

    Crash(path, t.m, a.manifest_sha256(t.m), t.rehearsal).commit(pending)
    os._exit(74)


def compete(path, pending, barrier, queue):
    t = make_fixture()
    db = Custody(path, t.m, a.manifest_sha256(t.m), t.rehearsal)
    barrier.wait(timeout=10)
    try:
        db.commit(pending)
        queue.put("accepted")
    except LedgerError:
        queue.put("rejected")


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "readiness.sqlite"
        self.t = make_fixture()
        self.db = self.open()
        self.head = self.db.initialize()

    def open(self, path=None, manifest=None):
        m = manifest or self.t.m
        return Custody(path or self.path, m, a.manifest_sha256(m), self.t.rehearsal)

    def append(self, event, now=None):
        pending = self.db.prepare(self.head, event, now=now)
        # Represents separately retained pending anchor, before disk mutation.
        self.assertEqual(self.db.assess(pending, self.t.now).status,"pending_hold")
        self.db.commit(pending)
        self.head = self.db.finalize(pending)
        return pending

    def fill(self):
        for kind in a.REQUIRED:
            self.append(self.t.att(kind))
            self.t.f.append(self.t.head(),self.t.att(kind))
        self.append(self.t.decision(),self.t.now)

    def revoke(self):
        return a.Revocation(a.manifest_sha256(self.t.m),self.t.m.owner_id,digest("revoked"))

    def copy_db(self,destination):
        with sqlite3.connect(self.path) as source, sqlite3.connect(destination) as target:
            source.backup(target)

    def assert_inert(self,result):
        self.assertFalse(result.execution_allowed)
        self.assertFalse(result.grant_allowed)
        self.assertFalse(result.promotion_evidence)

    def test_roundtrip_reopen_exact_history_and_inert_readiness(self):
        self.fill()
        original = self.db.inspect(self.head)
        self.assertEqual(self.head.count,8)
        reopened = self.open()
        self.assertEqual(reopened.inspect(self.head),original)
        result = reopened.assess(self.head,self.t.now)
        self.assertTrue(result.simulated_ready)
        self.assert_inert(result)
        self.assertEqual(reopened.assess(self.head,original.owner.expires_at).status,"owner_hold")

    def test_revocation_retained_after_restart(self):
        self.fill()
        old = self.head
        before = self.db.inspect(old)
        self.append(self.revoke())
        after = self.open().inspect(self.head)
        self.assertEqual(after.records[:-1],before.records)
        self.assertEqual(after.owner,before.owner)
        self.assertEqual(self.open().assess(self.head,self.t.now).status,"revoked_hold")
        self.assertEqual(self.open().assess(old,self.t.now).status,"custody_hold")
        with self.assertRaises(LedgerError):
            self.db.prepare(self.head,self.revoke())
        with self.assertRaises(LedgerError):
            self.db.prepare(self.head,before.owner,now=self.t.now)

    def test_missing_database_does_not_create(self):
        missing = Path(self.temp.name)/"missing.sqlite"
        db = self.open(missing)
        self.assertEqual(db.assess(self.head,self.t.now).status,"custody_hold")
        self.assertFalse(missing.exists())
        with self.assertRaises(LedgerError):
            db.inspect(self.head)
        with self.assertRaises(LedgerError):
            self.db.initialize()

    def test_rollback_to_pre_revocation_copy_holds(self):
        self.fill()
        backup = Path(self.temp.name)/"old.sqlite"
        self.copy_db(backup)
        old = self.head
        self.append(self.revoke())
        stale = self.open(backup)
        self.assertEqual(stale.assess(self.head,self.t.now).status,"custody_hold")
        # A caller that loses BOTH anchor and DB freshness is outside the guarantee.
        self.assertTrue(stale.assess(old,self.t.now).simulated_ready)

    def test_pending_restart_holds_before_and_after_commit(self):
        event = self.t.att(a.REQUIRED[0])
        pending = self.db.prepare(self.head,event)
        restarted = self.open()
        self.assertEqual(restarted.assess(pending,self.t.now).status,"pending_hold")
        with self.assertRaises(LedgerError):
            restarted.finalize(pending)
        restarted.commit(pending)
        self.assertEqual(self.open().assess(pending,self.t.now).status,"pending_hold")
        self.assertEqual(self.open().assess(self.head,self.t.now).status,"custody_hold")
        final = self.open().finalize(pending)
        self.assertEqual(self.open().inspect(final).head.count,1)

    def test_real_process_exit_before_commit(self):
        self.fill()
        pending = self.db.prepare(self.head,self.revoke())
        ctx = get_context("spawn")
        p = ctx.Process(target=crash_commit,args=(self.path,pending,"before_commit"))
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join()
            self.fail("crash worker timeout")
        self.assertEqual(p.exitcode,73)
        reopened = self.open()
        self.assertEqual(reopened.assess(pending,self.t.now).status,"pending_hold")
        with self.assertRaises(LedgerError):
            reopened.finalize(pending)
        # An explicit retry with the exact pending intent is safe after rollback.
        reopened.commit(pending)
        final = reopened.finalize(pending)
        self.assertEqual(reopened.assess(final,self.t.now).status,"revoked_hold")

    def test_real_process_exit_after_commit(self):
        self.fill()
        pending = self.db.prepare(self.head,self.revoke())
        ctx = get_context("spawn")
        p = ctx.Process(target=crash_commit,args=(self.path,pending,"after_commit"))
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join()
            self.fail("crash worker timeout")
        self.assertEqual(p.exitcode,73)
        db = self.open()
        self.assertEqual(db.assess(pending,self.t.now).status,"pending_hold")
        self.assertEqual(db.assess(self.head,self.t.now).status,"custody_hold")
        with self.assertRaises(LedgerError):
            db.commit(pending)
        self.assertEqual(db.assess(db.finalize(pending),self.t.now).status,"revoked_hold")

    def test_cross_process_exact_successor_cas(self):
        p1 = self.db.prepare(self.head,self.t.att(a.REQUIRED[0]))
        p2 = self.db.prepare(self.head,self.t.att(a.REQUIRED[1]))
        ctx = get_context("spawn")
        barrier, queue = ctx.Barrier(2),ctx.Queue()
        workers = [ctx.Process(target=compete,args=(self.path,p,barrier,queue)) for p in (p1,p2)]
        try:
            for p in workers:
                p.start()
            for p in workers:
                p.join(15)
                self.assertEqual(p.exitcode,0)
            self.assertEqual(sorted(queue.get(timeout=5) for _ in workers),["accepted","rejected"])
        finally:
            for p in workers:
                if p.is_alive():
                    p.kill()
                    p.join()
            queue.close()
            queue.join_thread()
        accepted = []
        for p in (p1,p2):
            try:
                accepted.append(self.open().finalize(p))
            except LedgerError:
                pass
        self.assertEqual(len(accepted),1)
        self.assertEqual(self.db.inspect(accepted[0]).head.count,1)

    def test_exact_intent_tampering_is_rejected(self):
        p = self.db.prepare(self.head,self.t.att(a.REQUIRED[0]))
        for bad in (replace(p,record=p.record+b" "),replace(p,candidate=Head(1,digest("wrong"))),
                    replace(p,previous=Head(0,digest("wrong")))):
            with self.assertRaises(LedgerError):
                self.db.commit(bad)
            with self.assertRaises(LedgerError):
                self.db.finalize(bad)
        self.assertEqual(self.db.inspect(self.head).records,())

    def test_payload_tamper_delete_reorder_and_oversize(self):
        self.fill()
        for i, sql in enumerate((
            "UPDATE records SET payload=CAST(payload || ' ' AS BLOB) WHERE sequence=1",
            "DELETE FROM records WHERE sequence=2",
            "UPDATE records SET sequence=99 WHERE sequence=1",
            f"UPDATE records SET payload=zeroblob({MAX_BYTES+1}) WHERE sequence=1",
            "UPDATE records SET payload='text' WHERE sequence=1",
            "UPDATE metadata SET manifest_sha256='wrong'",
        )):
            backup = Path(self.temp.name)/f"tamper-{i}.sqlite"
            self.copy_db(backup)
            with sqlite3.connect(backup) as con:
                con.execute(sql)
            with self.subTest(sql=sql):
                self.assertEqual(self.open(backup).assess(self.head,self.t.now).status,"custody_hold")

    def test_canonical_rehash_cannot_replace_independent_anchor(self):
        self.append(self.t.att(a.REQUIRED[0]))
        old = self.head
        row = json.loads(self.db.inspect(old).records[0])
        row["payload"]["artifact_sha256"] = digest("substituted-valid-artifact")
        raw = json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
        import hashlib
        forged = Head(1,hashlib.sha256(raw).hexdigest())
        with sqlite3.connect(self.path) as con:
            con.execute("UPDATE records SET payload=? WHERE sequence=1",(raw,))
        self.assertEqual(self.db.assess(old,self.t.now).status,"custody_hold")
        # A hash manufactured from the altered DB is not an independent anchor.
        self.assertNotEqual(forged,old)

    def test_manifest_cross_binding(self):
        self.fill()
        altered = replace(self.t.m,token_limit=self.t.m.token_limit+1)
        db = self.open(manifest=altered)
        self.assertEqual(db.assess(self.head,self.t.now).status,"custody_hold")
        with self.assertRaises(LedgerError):
            db.prepare(self.head,self.t.att(a.REQUIRED[0]))

    def test_owner_requires_complete_fresh_live_evidence(self):
        with self.assertRaises(LedgerError):
            self.db.prepare(self.head,self.t.decision(),now=self.t.now)
        for k in a.REQUIRED:
            self.append(self.t.att(k))
            self.t.f.append(self.t.head(),self.t.att(k))
        for kw in ({"approved":False},{"readiness_head_sha256":digest("wrong")},
                   {"expires_at":self.t.now}):
            with self.assertRaises(LedgerError):
                self.db.prepare(self.head,self.t.decision(**kw),now=self.t.now)
        pending = self.db.prepare(self.head,self.t.decision(),now=self.t.now)
        self.t.rehearsal.incident(c.Incident(self.t.m.coordination_plan_sha256,"root",
                                             self.t.m.owner_id,digest("late")))
        with self.assertRaises(LedgerError):
            self.db.commit(pending)
        self.assertEqual(self.db.inspect(self.head).head.count,7)

    def test_historical_replay_does_not_ignore_late_incident(self):
        self.fill()
        before = self.db.inspect(self.head)
        self.t.rehearsal.incident(c.Incident(self.t.m.coordination_plan_sha256,"root",
                                             self.t.m.owner_id,digest("late")))
        self.assertEqual(self.open().inspect(self.head),before)
        self.assertEqual(self.open().assess(self.head,self.t.now).status,"coordination_hold")
        self.append(self.revoke())
        self.assertEqual(self.db.assess(self.head,self.t.now).status,"revoked_hold")

    def test_stale_head_cannot_append_and_one_owner_only(self):
        old = self.head
        self.fill()
        with self.assertRaises(LedgerError):
            self.db.prepare(old,self.revoke())
        with self.assertRaises(LedgerError):
            self.db.prepare(self.head,self.t.decision(),now=self.t.now)

    def test_revocation_before_completion_blocks_future_evidence(self):
        self.append(self.revoke())
        self.assertEqual(self.db.assess(self.head,self.t.now).status,"revoked_hold")
        with self.assertRaises(LedgerError):
            self.db.prepare(self.head,self.t.att(a.REQUIRED[0]))
        self.assertEqual(self.db.inspect(self.head).head.count,1)


if __name__ == "__main__":
    unittest.main()
