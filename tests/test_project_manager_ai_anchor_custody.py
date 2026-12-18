import os
import sqlite3
import sys
import tempfile
import unittest
from dataclasses import replace
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_manager_ai_activation as a
import project_manager_ai_coordination as c
from project_manager_ai_evidence import LedgerError
from project_manager_ai_readiness_custody import Custody
from project_manager_ai_anchor_custody import AnchorCustody, Witness, MAX_ROW
from test_project_manager_ai_readiness_custody import make_fixture
from test_project_manager_ai_comparison import digest


def worker(anchor_path, ledger_path, witness, event, stage):
    t = make_fixture()

    class CrashAnchor(AnchorCustody):
        def _checkpoint(self, observed):
            if observed == stage:
                os._exit(73)

    class CrashLedger(Custody):
        def _checkpoint(self, observed):
            if observed == stage:
                os._exit(73)

    db = CrashLedger(ledger_path, t.m, a.manifest_sha256(t.m), t.rehearsal)
    anchor = CrashAnchor(anchor_path, db, a.manifest_sha256(t.m))
    if event is None:
        anchor.commit(witness)
    elif event == "ack":
        anchor.acknowledge(witness)
    else:
        anchor.stage(witness, event)
    os._exit(74)


def compete(anchor_path, ledger_path, witness, event, barrier, queue):
    t = make_fixture()
    db = Custody(ledger_path, t.m, a.manifest_sha256(t.m), t.rehearsal)
    anchor = AnchorCustody(anchor_path, db, a.manifest_sha256(t.m))
    barrier.wait(timeout=10)
    try:
        queue.put(("accepted", anchor.stage(witness, event)))
    except LedgerError:
        queue.put(("rejected", None))


class AnchorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ledger_path = self.root / "readiness.sqlite"
        self.anchor_path = self.root / "anchor.sqlite"
        self.t = make_fixture()
        self.pin = a.manifest_sha256(self.t.m)
        self.db = self.open_ledger()
        self.db.initialize()
        self.anchor = self.open_anchor()
        self.witness = self.anchor.initialize()

    def open_ledger(self, path=None):
        return Custody(path or self.ledger_path, self.t.m, self.pin, self.t.rehearsal)

    def open_anchor(self, path=None, db=None):
        return AnchorCustody(path or self.anchor_path, db or self.open_ledger(), self.pin)

    def append(self, event, now=None):
        self.witness = self.anchor.stage(self.witness,event,now=now)
        self.assertEqual(self.anchor.assess(self.witness,self.t.now).status,"pending_hold")
        self.anchor.commit(self.witness)
        self.witness = self.anchor.acknowledge(self.witness)

    def fill(self):
        for kind in a.REQUIRED:
            self.append(self.t.att(kind))
            self.t.f.append(self.t.head(),self.t.att(kind))
        self.append(self.t.decision(),self.t.now)

    def revoke(self):
        return a.Revocation(self.pin,self.t.m.owner_id,digest("revocation"))

    def copy(self, source, target):
        with sqlite3.connect(source) as s, sqlite3.connect(target) as t:
            s.backup(t)

    def assert_inert(self,r):
        self.assertFalse(r.execution_allowed)
        self.assertFalse(r.grant_allowed)
        self.assertFalse(r.promotion_evidence)

    def crash(self, witness, event, stage):
        ctx = get_context("spawn")
        p = ctx.Process(target=worker,args=(self.anchor_path,self.ledger_path,witness,event,stage))
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join()
            self.fail("worker timeout")
        self.assertEqual(p.exitcode,73)

    def test_roundtrip_and_restart_revocation(self):
        self.fill()
        self.assertEqual(self.witness.generation,16)
        snapshot = self.open_anchor().inspect(self.witness)
        self.assertEqual(snapshot.stable_head.count,8)
        r = self.open_anchor().assess(self.witness,self.t.now)
        self.assertTrue(r.simulated_ready)
        self.assert_inert(r)
        self.append(self.revoke())
        self.assertEqual(self.witness.generation,18)
        after = self.open_anchor().inspect(self.witness)
        self.assertEqual(after.records[:-2],snapshot.records)
        self.assertEqual(self.open_anchor().assess(self.witness,self.t.now).status,"revoked_hold")
        self.assertEqual(self.open_anchor().assess(snapshot.witness,self.t.now).status,"anchor_hold")

    def test_pending_restart_requires_explicit_ack(self):
        old = self.witness
        self.witness = self.anchor.stage(old,self.t.att(a.REQUIRED[0]))
        reopened = self.open_anchor()
        self.assertIsNotNone(reopened.inspect(self.witness).pending)
        self.assertEqual(reopened.assess(old,self.t.now).status,"anchor_hold")
        self.assertEqual(reopened.assess(self.witness,self.t.now).status,"pending_hold")
        with self.assertRaises(LedgerError):
            reopened.acknowledge(self.witness)
        reopened.commit(self.witness)
        self.assertEqual(self.open_anchor().assess(self.witness,self.t.now).status,"pending_hold")
        with self.assertRaises(LedgerError):
            reopened.commit(self.witness)
        stable = reopened.acknowledge(self.witness)
        self.assertEqual(stable.generation,2)
        self.assertIsNone(self.open_anchor().inspect(stable).pending)

    def test_pending_cannot_be_overwritten_or_acknowledged_twice(self):
        p = self.anchor.stage(self.witness,self.t.att(a.REQUIRED[0]))
        for w in (self.witness,p):
            with self.assertRaises(LedgerError):
                self.anchor.stage(w,self.t.att(a.REQUIRED[1]))
        self.anchor.commit(p)
        w = self.anchor.acknowledge(p)
        for candidate in (p,w):
            with self.assertRaises(LedgerError):
                self.anchor.acknowledge(candidate)

    def test_crash_before_readiness_commit_preserves_pending(self):
        self.fill()
        p = self.anchor.stage(self.witness,self.revoke())
        self.crash(p,None,"before_commit")
        reopened = self.open_anchor()
        self.assertEqual(reopened.assess(p,self.t.now).status,"pending_hold")
        with self.assertRaises(LedgerError):
            reopened.acknowledge(p)
        reopened.commit(p)
        w = reopened.acknowledge(p)
        self.assertEqual(reopened.assess(w,self.t.now).status,"revoked_hold")

    def test_crash_after_readiness_commit_preserves_pending(self):
        self.fill()
        p = self.anchor.stage(self.witness,self.revoke())
        self.crash(p,None,"after_commit")
        reopened = self.open_anchor()
        self.assertEqual(reopened.assess(p,self.t.now).status,"pending_hold")
        with self.assertRaises(LedgerError):
            reopened.commit(p)
        self.assertEqual(reopened.assess(reopened.acknowledge(p),self.t.now).status,"revoked_hold")

    def test_crash_before_anchor_commit_keeps_exact_old_state(self):
        self.crash(self.witness,self.t.att(a.REQUIRED[0]),"before_anchor_commit")
        reopened = self.open_anchor()
        # Explicit retry using stable witness: SQLite rolls back the incomplete write.
        p = reopened.stage(self.witness,self.t.att(a.REQUIRED[0]))
        self.assertEqual(p.generation,1)
        self.assertEqual(reopened.assess(p,self.t.now).status,"pending_hold")

    def test_crash_after_anchor_commit_before_witness_retention_holds(self):
        self.crash(self.witness,self.t.att(a.REQUIRED[0]),"after_anchor_commit")
        reopened = self.open_anchor()
        self.assertEqual(reopened.assess(self.witness,self.t.now).status,"anchor_hold")
        with self.assertRaises(LedgerError):
            reopened.stage(self.witness,self.t.att(a.REQUIRED[0]))
        with self.assertRaises(LedgerError):
            reopened.inspect(self.witness)

    def test_crash_before_ack_commit_keeps_pending(self):
        p = self.anchor.stage(self.witness,self.t.att(a.REQUIRED[0]))
        self.anchor.commit(p)
        self.crash(p,"ack","before_anchor_commit")
        reopened = self.open_anchor()
        self.assertEqual(reopened.assess(p,self.t.now).status,"pending_hold")
        w = reopened.acknowledge(p)
        self.assertEqual(w.generation,2)

    def test_crash_after_ack_commit_without_new_witness_holds(self):
        p = self.anchor.stage(self.witness,self.t.att(a.REQUIRED[0]))
        self.anchor.commit(p)
        self.crash(p,"ack","after_anchor_commit")
        reopened = self.open_anchor()
        self.assertEqual(reopened.assess(p,self.t.now).status,"anchor_hold")
        with self.assertRaises(LedgerError):
            reopened.acknowledge(p)

    def test_two_processes_same_witness_exactly_one_stage(self):
        ctx = get_context("spawn")
        bar, q = ctx.Barrier(2), ctx.Queue()
        ps = [ctx.Process(target=compete,args=(self.anchor_path,self.ledger_path,self.witness,
                          self.t.att(k),bar,q)) for k in a.REQUIRED[:2]]
        try:
            for p in ps:
                p.start()
            for p in ps:
                p.join(15)
                self.assertEqual(p.exitcode,0)
            results = [q.get(timeout=5) for _ in ps]
            self.assertEqual(sorted(r[0] for r in results),["accepted","rejected"])
            winner = next(w for status,w in results if status=="accepted")
            self.assertIsNotNone(self.open_anchor().inspect(winner).pending)
        finally:
            for p in ps:
                if p.is_alive():
                    p.kill()
                    p.join()
            q.close()
            q.join_thread()

    def test_both_local_files_rolled_back_current_witness_rejects(self):
        self.fill()
        old = self.witness
        old_db, old_anchor = self.root/"old-db",self.root/"old-anchor"
        self.copy(self.ledger_path,old_db)
        self.copy(self.anchor_path,old_anchor)
        self.append(self.revoke())
        restored = self.open_anchor(old_anchor,self.open_ledger(old_db))
        self.assertEqual(restored.assess(self.witness,self.t.now).status,"anchor_hold")
        # Triple rollback (including external witness) is outside the trust boundary.
        self.assertTrue(restored.assess(old,self.t.now).simulated_ready)

    def test_readiness_only_rollback_current_anchor_rejects(self):
        self.fill()
        copy = self.root/"old-db"
        self.copy(self.ledger_path,copy)
        self.append(self.revoke())
        restored = self.open_anchor(db=self.open_ledger(copy))
        self.assertEqual(restored.assess(self.witness,self.t.now).status,"custody_hold")

    def test_missing_anchor_and_witness_fail_without_creation(self):
        missing = self.root/"missing"
        db = self.open_anchor(missing)
        self.assertEqual(db.assess(self.witness,self.t.now).status,"anchor_hold")
        self.assertFalse(missing.exists())
        for w in (None,Witness(True,self.witness.sha256),Witness(0,digest("wrong"))):
            self.assertEqual(self.anchor.assess(w,self.t.now).status,"anchor_hold")
        with self.assertRaises(LedgerError):
            self.anchor.initialize()
        with self.assertRaises(LedgerError):
            self.open_anchor(self.ledger_path)

    def test_anchor_tamper_delete_reorder_oversize(self):
        self.append(self.t.att(a.REQUIRED[0]))
        for i, sql in enumerate((
            "UPDATE records SET payload=CAST(payload || ' ' AS BLOB) WHERE generation=1",
            "DELETE FROM records WHERE generation=2",
            "UPDATE records SET generation=99 WHERE generation=1",
            f"UPDATE records SET payload=zeroblob({MAX_ROW+1}) WHERE generation=1",
            "UPDATE metadata SET manifest_sha256='wrong'",
        )):
            copy = self.root/f"tamper-{i}"
            self.copy(self.anchor_path,copy)
            with sqlite3.connect(copy) as con:
                con.execute(sql)
            self.assertEqual(self.open_anchor(copy).assess(self.witness,self.t.now).status,"anchor_hold")

    def test_owner_expiry_and_late_coordination_incident_survive_reopen(self):
        self.fill()
        self.assertEqual(self.open_anchor().assess(self.witness,self.t.decision().expires_at).status,
                         "owner_hold")
        self.t.rehearsal.incident(c.Incident(self.t.m.coordination_plan_sha256,"root",
                                             self.t.m.owner_id,digest("late")))
        self.assertEqual(self.open_anchor().assess(self.witness,self.t.now).status,"coordination_hold")
        self.append(self.revoke())
        self.assertEqual(self.open_anchor().assess(self.witness,self.t.now).status,"revoked_hold")

    def test_anchor_cannot_initialize_on_nonempty_readiness(self):
        self.append(self.t.att(a.REQUIRED[0]))
        missing = self.root/"alternate"
        with self.assertRaises(LedgerError):
            self.open_anchor(missing).initialize()
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
