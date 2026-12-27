import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from scripts import nature_snapshot_admission_rehearsal as b4
from scripts import nature_snapshot_durable_rehearsal as b2
from scripts.nature_snapshot_continuity_rehearsal import Intent
from scripts.nature_snapshot_coverage_rehearsal import PROJECT, DIARY, Plan, Unit, Page, plan_bytes


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True).encode()


def rows(items):
    return [{"id": "synthetic-" + k, "value": "synthetic-" + v} for k, v in items]


def fixture(rev=0, day=1, *, source=PROJECT, missing=False, count=2,
            changed=False, run=None):
    vals = [("a", "new" if changed else "old"), ("b", "same")][:count]
    county, query = "synthetic-project", "synthetic-layer"
    if source == DIARY:
        county, query = "synthetic-county", "synthetic-query"
    n = 2 if missing else 1
    total = 2 if missing else len(vals)
    plan = Plan(source, run or f"synthetic-run-{day}", f"2026-01-{day:02d}T12:00:00Z",
                rev, (county,), (query,), (Unit(county, query, n, total),), total)
    pin = digest(plan_bytes(plan))
    if missing:
        vals = vals[:1]
    obs = encode({"schema": 1, "source": source, "run_id": plan.run_id,
                  "observed_at": plan.observed_at, "complete": True,
                  "expected_count": total, "records": rows(vals)})
    intent = Intent(source, plan.run_id, plan.observed_at, digest(obs), rev)
    raw = encode({"schema": 1, "source": source, "run_id": plan.run_id,
                  "observed_at": plan.observed_at, "plan_sha256": pin,
                  "observation_sha256": intent.sha256, "county": county, "query": query,
                  "page": 1, "pages": n, "total": total, "request_ok": True,
                  "terminal": n == 1, "records": rows(vals)})
    return intent, obs, plan, pin, (Page(digest(raw), raw),)


def crash(path, args, phase):
    def hook(point):
        if point == phase:
            os._exit(73)
    b4.commit_fixture(path, *args, _test_hook=hook)
    os._exit(74)


def writer(path, args, start, queue, inside=None, release=None, locked=None):
    try:
        if not start.wait(8):
            raise RuntimeError("start timeout")
        if locked is not None:
            with sqlite3.connect(path, timeout=0, isolation_level=None) as db:
                try:
                    db.execute("BEGIN IMMEDIATE")
                except sqlite3.OperationalError as e:
                    if e.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                        raise
                    locked.set()
                else:
                    db.rollback()
                    raise RuntimeError("writer lock not held")
        def hook(point):
            if inside is not None and point == "after_evidence":
                inside.set()
                if not release.wait(8):
                    raise RuntimeError("release timeout")
        queue.put(b4.commit_fixture(path, *args, _test_hook=hook).code)
    except Exception as e:
        queue.put(type(e).__name__)


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name).resolve()
        self.path = b4.create_fixture(self.directory, PROJECT)
        self.ctx = multiprocessing.get_context("spawn")

    def commit(self, *args):
        return b4.commit_fixture(self.path, *args)

    def read(self):
        return b4.read_fixture(self.path)

    def baseline(self):
        result = self.commit(*fixture())
        self.assertEqual(result.code, "BASELINE")
        self.assertEqual(result.snapshot.ledger.transitions, ())
        return result.snapshot

    def join(self, process):
        process.join(12)
        if process.is_alive():
            process.terminate()
            process.join(3)
            self.fail("child timeout")

    def test_exact_persisted_evidence_and_events(self):
        self.baseline()
        args = fixture(1, 2, count=1, changed=True)
        result = self.commit(*args)
        self.assertEqual(result.code, "OBSERVED")
        self.assertEqual(self.read(), result.snapshot)
        self.assertEqual(b4._unpack(result.snapshot.receipts[-1].payload), args)
        self.assertEqual([t.kind for t in result.snapshot.ledger.transitions],
                         ["updated", "removed_from_source"])

    def test_quarantine_before_baseline_and_exact_replay_after_baseline(self):
        args = fixture(missing=True)
        q = self.commit(*args)
        self.assertEqual(q.code, "QUARANTINE_COVERAGE")
        self.assertEqual(q.snapshot.ledger.revision, 0)
        self.assertFalse(q.snapshot.ledger.baseline_exists)
        self.assertEqual(b4._unpack(self.read().receipts[0].payload), args)
        full = self.commit(*fixture(0, 2))
        self.assertEqual(full.code, "BASELINE")
        self.assertEqual(full.snapshot.ledger.transitions, ())
        self.assertEqual(self.commit(*args).code, "REPLAY")
        self.assertEqual(self.read(), full.snapshot)

    def test_quarantine_after_baseline_preserves_state_and_revision(self):
        old = self.baseline()
        q = self.commit(*fixture(1, 2, missing=True, changed=True))
        self.assertEqual(q.snapshot.ledger, old.ledger)
        self.assertEqual(len(q.snapshot.receipts), 2)
        self.assertEqual(self.read(), q.snapshot)
        next_run = self.commit(*fixture(1, 3, changed=True))
        self.assertEqual(next_run.snapshot.ledger.revision, 2)
        self.assertEqual(len(next_run.snapshot.ledger.transitions), 1)

    def test_quarantine_count_mismatch(self):
        args = fixture(missing=True)
        i, obs, plan, pin, pages = args
        # A complete one-page response that contains only one of two expected rows.
        plan = replace(plan, units=(replace(plan.units[0], pages=1),))
        pin = digest(plan_bytes(plan))
        p = json.loads(pages[0].raw)
        p.update(plan_sha256=pin, pages=1, terminal=True)
        raw = encode(p)
        q = self.commit(i, obs, plan, pin, (Page(digest(raw), raw),))
        self.assertEqual(q.code, "QUARANTINE_COUNTS")
        self.assertEqual(self.read().ledger.revision, 0)

    def test_quarantined_run_cannot_be_promoted(self):
        self.commit(*fixture(missing=True))
        old = self.read()
        self.assertEqual(self.commit(*fixture()).code, "HOLD_RUN_CONFLICT")
        self.assertEqual(self.read(), old)

    def test_stale_and_late_quarantine_hold(self):
        self.baseline()
        old = self.read()
        self.assertEqual(self.commit(*fixture(0, 2, missing=True)).code, "HOLD_STALE_REVISION")
        self.assertEqual(self.commit(*fixture(1, 1, missing=True, run="synthetic-other")).code,
                         "HOLD_LATE_OBSERVATION")
        self.assertEqual(self.read(), old)
        self.commit(*fixture(1, 3, missing=True))
        self.assertEqual(self.commit(*fixture(1, 2)).code, "HOLD_LATE_OBSERVATION")

    def test_invalid_evidence_never_persisted(self):
        old = self.baseline()
        i, obs, plan, pin, pages = fixture(1, 2)
        for args in [(i, obs, plan, "0" * 64, pages),
                     (i, obs + b" ", plan, pin, pages),
                     (i, obs, plan, pin, (replace(pages[0], sha256="0" * 64),)),
                     (i, obs, plan, pin, pages * 2)]:
            self.assertEqual(self.commit(*args).code, "HOLD_EVIDENCE")
            self.assertEqual(self.read(), old)

    def test_same_observation_different_coverage_bytes_not_replay(self):
        args = fixture()
        self.commit(*args)
        old = self.read()
        i, obs, plan, pin, pages = args
        # JSON whitespace changes exact page bytes but not the represented rows.
        raw = pages[0].raw + b" "
        self.assertEqual(self.commit(i, obs, plan, pin, (Page(digest(raw), raw),)).code,
                         "HOLD_RUN_CONFLICT")
        self.assertEqual(self.commit(*args).code, "REPLAY")
        self.assertEqual(self.read(), old)

    def test_page_order_replay(self):
        # A multi-page complete fixture from the existing B3 test contract.
        i, obs, plan, pin, pages = fixture()
        plan = replace(plan, units=(replace(plan.units[0], pages=2),))
        pin = digest(plan_bytes(plan))
        body = json.loads(pages[0].raw)
        ps = []
        for n, row in enumerate(body["records"], 1):
            raw = encode(dict(body, plan_sha256=pin, page=n, pages=2,
                              terminal=n == 2, records=[row]))
            ps.append(Page(digest(raw), raw))
        self.assertEqual(self.commit(i, obs, plan, pin, tuple(ps)).code, "BASELINE")
        self.assertEqual(self.commit(i, obs, plan, pin, tuple(reversed(ps))).code, "REPLAY")

    def test_old_b2_entry_point_and_format_cannot_bypass(self):
        args = fixture()
        with self.assertRaises((ValueError, b2.IntegrityHold)):
            b2.commit_fixture(self.path, *args[:2])
        # Copy only this disposable B4 file under the old filename.
        legacy = self.directory / b2.NAME
        legacy.write_bytes(self.path.read_bytes())
        with self.assertRaises(b2.IntegrityHold):
            b2.commit_fixture(legacy, *args[:2])
        legacy.unlink()
        legacy = b2.create_fixture(self.directory, PROJECT)
        other = self.directory / "other"
        other.mkdir()
        impostor = other / b4.NAME
        impostor.write_bytes(legacy.read_bytes())
        with self.assertRaises(b4.IntegrityHold):
            b4.commit_fixture(impostor, *args)
        self.assertEqual(self.read().receipts, ())
        with self.assertRaises(TypeError):
            b4.commit_fixture(self.path, *args[:2])

    def test_diary_absence_never_removal(self):
        d = self.directory / "diary"
        d.mkdir()
        path = b4.create_fixture(d, DIARY)
        b4.commit_fixture(path, *fixture(source=DIARY))
        result = b4.commit_fixture(path, *fixture(1, 2, source=DIARY, count=1))
        self.assertEqual(len(result.snapshot.ledger.state), 2)
        self.assertEqual(result.snapshot.ledger.transitions, ())

    def test_corruption_and_deleted_evidence_hold_without_repair(self):
        for sql in [
            "UPDATE evidence SET payload=CAST(payload || ' ' AS BLOB)",
            "UPDATE evidence SET digest='bad'",
            "UPDATE evidence SET disposition='BASELINE' WHERE seq=2",
            "DELETE FROM evidence WHERE seq=2",
            "UPDATE meta SET revision=0",
            "UPDATE current_state SET value='synthetic-wrong'",
            "DELETE FROM transitions",
        ]:
            with self.subTest(sql=sql):
                d = tempfile.TemporaryDirectory(dir=self.directory)
                with d:
                    path = b4.create_fixture(Path(d.name), PROJECT)
                    b4.commit_fixture(path, *fixture())
                    b4.commit_fixture(path, *fixture(1, 2, changed=True))
                    with sqlite3.connect(path) as db:
                        db.execute(sql)
                    with self.assertRaises(b4.IntegrityHold):
                        b4.read_fixture(path)
                    with self.assertRaises(b4.IntegrityHold):
                        b4.commit_fixture(path, *fixture(2, 3))
                    with sqlite3.connect(path) as db:
                        # No auto-repair: except for the deleted-evidence case, both rows remain.
                        self.assertEqual(db.execute("SELECT count(*) FROM evidence").fetchone()[0],
                                         1 if sql.startswith("DELETE FROM evidence") else 2)

    def test_digest_recomputed_but_invalid_coverage_still_holds(self):
        old = self.baseline()
        body = json.loads(old.receipts[0].payload)
        body["pages"] = []
        payload = b4._json(body)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE evidence SET digest=?,payload=?", (digest(payload), payload))
        with self.assertRaises(b4.IntegrityHold):
            self.read()
        with self.assertRaises(b4.IntegrityHold):
            self.commit(*fixture(1, 2))

    def test_concurrent_quarantine_exact_replay(self):
        old = self.baseline()
        args = fixture(1, 2, missing=True)
        start, inside, release, locked = (self.ctx.Event() for _ in range(4))
        queue = self.ctx.Queue()
        first = self.ctx.Process(target=writer, args=(self.path, args, start, queue, inside, release))
        second = self.ctx.Process(target=writer, args=(self.path, args, start, queue, None, None, locked))
        first.start()
        start.set()
        try:
            self.assertTrue(inside.wait(8))
            second.start()
            self.assertTrue(locked.wait(8))
            self.assertEqual(self.read(), old)
        finally:
            release.set()
            self.join(first)
            if second.pid is not None:
                self.join(second)
        self.assertEqual(sorted([queue.get(timeout=3), queue.get(timeout=3)]),
                         ["QUARANTINE_COVERAGE", "REPLAY"])
        new = self.read()
        self.assertEqual(new.ledger, old.ledger)
        self.assertEqual(len(new.receipts), 2)
        queue.close()
        queue.join_thread()

    def test_capacity_holds_without_pruning(self):
        old = self.baseline()
        with patch.object(b4, "MAX_RECEIPTS", 1):
            self.assertEqual(self.commit(*fixture(1, 2, missing=True)).code, "HOLD_CAPACITY")
        with patch.object(b4, "MAX_JOURNAL", len(old.receipts[0].payload)):
            self.assertEqual(self.commit(*fixture(1, 2)).code, "HOLD_CAPACITY")
        self.assertEqual(self.read(), old)

    def test_process_crash_complete_and_quarantine(self):
        for missing, phases in [
            (False, ("before_evidence", "after_evidence", "after_state",
                     "after_transitions", "before_commit", "after_commit")),
            (True, ("after_evidence", "before_commit", "after_commit")),
        ]:
            for phase in phases:
                with self.subTest(missing=missing, phase=phase):
                    with tempfile.TemporaryDirectory(dir=self.directory) as d:
                        path = b4.create_fixture(Path(d), PROJECT)
                        old = b4.commit_fixture(path, *fixture()).snapshot
                        args = fixture(1, 2, changed=True, missing=missing)
                        proc = self.ctx.Process(target=crash, args=(path, args, phase))
                        proc.start()
                        self.join(proc)
                        self.assertEqual(proc.exitcode, 73)
                        if phase == "after_commit":
                            new = b4.read_fixture(path)
                            self.assertEqual(len(new.receipts), 2)
                            self.assertEqual(b4.commit_fixture(path, *args).code, "REPLAY")
                            self.assertEqual(b4.read_fixture(path), new)
                        else:
                            self.assertEqual(b4.read_fixture(path), old)
                            code = b4.commit_fixture(path, *args).code
                            self.assertEqual(code, "QUARANTINE_COVERAGE" if missing else "OBSERVED")
                        end = b4.read_fixture(path)
                        self.assertEqual(end.ledger.revision, 1 if missing else 2)
                        self.assertEqual(len(end.ledger.transitions), 0 if missing else 1)

    def test_concurrent_exact_or_competing_admission(self):
        for identical in (True, False):
            with self.subTest(identical=identical):
                with tempfile.TemporaryDirectory(dir=self.directory) as d:
                    path = b4.create_fixture(Path(d), PROJECT)
                    old = b4.commit_fixture(path, *fixture()).snapshot
                    a = fixture(1, 2, changed=True)
                    b = a if identical else fixture(1, 3, count=1)
                    start, inside, release, locked = (self.ctx.Event() for _ in range(4))
                    queue = self.ctx.Queue()
                    first = self.ctx.Process(target=writer, args=(path, a, start, queue, inside, release))
                    second = self.ctx.Process(target=writer, args=(path, b, start, queue, None, None, locked))
                    first.start()
                    start.set()
                    try:
                        self.assertTrue(inside.wait(8))
                        second.start()
                        self.assertTrue(locked.wait(8))
                        self.assertEqual(b4.read_fixture(path), old)
                    finally:
                        release.set()
                        self.join(first)
                        if second.pid is not None:
                            self.join(second)
                    self.assertEqual(sorted([queue.get(timeout=3), queue.get(timeout=3)]),
                                     sorted(["OBSERVED", "REPLAY" if identical else "HOLD_STALE_REVISION"]))
                    self.assertEqual(len(b4.read_fixture(path).receipts), 2)
                    queue.close()
                    queue.join_thread()


if __name__ == "__main__":
    unittest.main()
