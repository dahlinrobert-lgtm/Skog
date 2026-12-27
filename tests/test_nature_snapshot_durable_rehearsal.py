import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts.nature_snapshot_continuity_rehearsal import Intent, SOURCES
from scripts.nature_snapshot_durable_rehearsal import (
    NAME, IntegrityHold, commit_fixture, create_fixture, read_fixture,
)


PROJECT, DIARY = SOURCES


def incoming(source, revision, day, records, *, complete=True, expected=None):
    stamp = f"2026-01-{day:02d}T12:00:00Z"
    run = f"synthetic-run-{day}"
    raw = json.dumps({
        "schema": 1, "source": source, "run_id": run, "observed_at": stamp,
        "complete": complete, "expected_count": len(records) if expected is None else expected,
        "records": [{"id": f"synthetic-{k}", "value": f"synthetic-{v}"} for k, v in records],
    }, sort_keys=True).encode()
    return Intent(source, run, stamp, hashlib.sha256(raw).hexdigest(), revision), raw


def crash_worker(path, intent, raw, phase):
    def hook(point):
        if point == phase:
            os._exit(73)
    commit_fixture(path, intent, raw, _test_hook=hook)
    os._exit(74)


def concurrent_worker(path, intent, raw, queue, start, inside=None, release=None, locked=None):
    try:
        if not start.wait(8):
            raise RuntimeError("start timeout")
        def hook(point):
            if inside is not None and point == "after_receipt":
                inside.set()
                if not release.wait(8):
                    raise RuntimeError("release timeout")
        if locked is not None:
            # Direct, zero-wait lock observation in this disposable database.
            # No transaction is committed by this diagnostic.
            probe = sqlite3.connect(path, timeout=0, isolation_level=None)
            try:
                try:
                    probe.execute("BEGIN IMMEDIATE")
                except sqlite3.OperationalError as error:
                    if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                        raise
                    locked.set()
                else:
                    probe.rollback()
                    raise RuntimeError("expected competing writer lock")
            finally:
                probe.close()
        result = commit_fixture(path, intent, raw, _test_hook=hook)
        queue.put(("decision", result.code))
    except Exception as e:
        queue.put(("error", type(e).__name__))


class DurableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="synthetic-nature-")
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name).resolve()
        self.ctx = multiprocessing.get_context("spawn")

    def baseline(self, source=PROJECT, subdir=None):
        directory = self.dir if subdir is None else self.dir / subdir
        if subdir is not None:
            directory.mkdir()
        path = create_fixture(directory, source)
        decision = commit_fixture(path, *incoming(source, 0, 1, [("a", "old"), ("b", "same")]))
        self.assertEqual(decision.code, "BASELINE")
        self.assertEqual(decision.new_transitions, ())
        return path, decision.ledger

    def join_worker(self, proc):
        proc.join(12)
        if proc.is_alive():
            proc.terminate()
            proc.join(3)
            self.fail("worker did not exit within bound")

    def test_persistent_observations_and_transitions(self):
        path = create_fixture(self.dir, PROJECT)
        baseline = [(f"item-{i}", "old") for i in range(20)]
        changed = [(f"item-{i}", "new" if i < 11 else "old") for i in range(17)]
        changed.extend((f"item-{i}", "added") for i in range(20, 23))
        first = commit_fixture(path, *incoming(PROJECT, 0, 1, baseline))
        self.assertEqual(first.code, "BASELINE")
        self.assertEqual(first.new_transitions, ())
        self.assertEqual(read_fixture(path), first.ledger)
        for day in range(2, 27):
            d = commit_fixture(path, *incoming(PROJECT, day - 1, day, changed))
            self.assertEqual(len(d.new_transitions), 17 if day == 2 else 0)
        ledger = read_fixture(path)
        self.assertEqual(len(ledger.observations), 26)
        self.assertEqual(len(ledger.transitions), 17)
        self.assertEqual(ledger.revision, 26)
        self.assertEqual(ledger, d.ledger)

    def test_quarantine_persists_receipt_not_change(self):
        path, first = self.baseline()
        d = commit_fixture(path, *incoming(PROJECT, 1, 2, [("a", "bad")], complete=False))
        self.assertEqual(d.code, "QUARANTINED_INCOMPLETE")
        read = read_fixture(path)
        self.assertEqual(read.state, first.state)
        self.assertEqual(read.transitions, ())
        self.assertEqual(read.observations[-1].disposition, d.code)
        self.assertEqual(read.revision, 2)

    def test_diary_absence_does_not_remove_after_reopen(self):
        path, first = self.baseline(DIARY)
        d = commit_fixture(path, *incoming(DIARY, 1, 2, []))
        self.assertEqual(d.code, "OBSERVED")
        self.assertEqual(read_fixture(path).state, first.state)
        self.assertFalse(d.new_transitions)

    def test_stale_replay_and_conflict_do_not_mutate(self):
        path, first = self.baseline()
        intent, raw = incoming(PROJECT, 1, 2, [("a", "new")])
        d = commit_fixture(path, intent, raw)
        self.assertEqual(commit_fixture(path, intent, raw).code, "REPLAY")
        self.assertEqual(commit_fixture(path, *incoming(PROJECT, 2, 2, [("a", "other")])).code,
                         "HOLD_RUN_CONFLICT")
        self.assertEqual(commit_fixture(path, *incoming(PROJECT, 1, 3, [("a", "third")])).code,
                         "HOLD_STALE_REVISION")
        self.assertEqual(read_fixture(path), d.ledger)

    def test_failed_write_rolls_back_all_tables(self):
        path, first = self.baseline()
        def injected(point):
            if point == "after_transitions":
                raise OSError("synthetic write failure")
        with self.assertRaises(OSError):
            commit_fixture(path, *incoming(PROJECT, 1, 2, [("a", "new")]), _test_hook=injected)
        self.assertEqual(read_fixture(path), first)

    def test_abrupt_process_exit_at_each_precommit_boundary(self):
        for phase in ("before_receipt", "after_receipt", "after_state", "after_transitions", "before_commit"):
            with self.subTest(phase=phase):
                path, first = self.baseline(subdir=phase)
                intent, raw = incoming(PROJECT, 1, 2, [("a", "new")])
                proc = self.ctx.Process(target=crash_worker, args=(path, intent, raw, phase))
                proc.start()
                self.join_worker(proc)
                self.assertEqual(proc.exitcode, 73)
                self.assertEqual(read_fixture(path), first)
                self.assertEqual(commit_fixture(path, intent, raw).code, "OBSERVED")
                self.assertEqual(read_fixture(path).revision, 2)

    def test_abrupt_exit_after_commit_replay_no_duplicate_events(self):
        path, _ = self.baseline()
        intent, raw = incoming(PROJECT, 1, 2, [("a", "new")])
        proc = self.ctx.Process(target=crash_worker, args=(path, intent, raw, "after_commit"))
        proc.start()
        self.join_worker(proc)
        self.assertEqual(proc.exitcode, 73)
        accepted = read_fixture(path)
        self.assertEqual(accepted.revision, 2)
        self.assertEqual(len(accepted.transitions), 2)
        self.assertEqual(commit_fixture(path, intent, raw).code, "REPLAY")
        self.assertEqual(read_fixture(path), accepted)

    def test_two_processes_same_revision_one_commit_one_stale(self):
        path, first = self.baseline()
        i1, r1 = incoming(PROJECT, 1, 2, [("a", "new")])
        i2, r2 = incoming(PROJECT, 1, 3, [("a", "other")])
        q = self.ctx.Queue()
        self.addCleanup(q.close)
        start, inside, release, locked = (self.ctx.Event() for _ in range(4))
        a = self.ctx.Process(target=concurrent_worker, args=(path, i1, r1, q, start, inside, release))
        b = self.ctx.Process(target=concurrent_worker, args=(path, i2, r2, q, start, None, None, locked))
        a.start()
        try:
            start.set()
            self.assertTrue(inside.wait(8))
            self.assertEqual(read_fixture(path), first)
            b.start()
            self.assertTrue(locked.wait(8))
            # Observed SQLITE_BUSY while the first writer was uncommitted.
            release.set()
            self.join_worker(b)
        finally:
            release.set()
            self.join_worker(a)
            if b.pid is not None and b.is_alive():
                b.terminate()
                b.join(3)
        self.assertEqual(a.exitcode, 0)
        self.assertEqual(b.exitcode, 0)
        self.assertCountEqual([q.get(timeout=3), q.get(timeout=3)],
                              [("decision", "OBSERVED"), ("decision", "HOLD_STALE_REVISION")])
        ledger = read_fixture(path)
        self.assertEqual(ledger.revision, 2)
        self.assertEqual(ledger.observations[-1].intent, i1)

    def test_invalid_materializations_fail_closed(self):
        attacks = [
            "UPDATE current_state SET value='synthetic-wrong'",
            "DELETE FROM transitions",
            "UPDATE meta SET revision=99",
            "UPDATE receipts SET raw=X'7b7d' WHERE revision=2",
            "UPDATE receipts SET disposition='BASELINE' WHERE revision=2",
        ]
        for k, statement in enumerate(attacks):
            with self.subTest(statement=statement):
                path, _ = self.baseline(subdir=f"tamper-{k}")
                commit_fixture(path, *incoming(PROJECT, 1, 2, [("a", "new")]))
                with sqlite3.connect(path) as db:
                    db.execute(statement)
                with self.assertRaises(IntegrityHold):
                    read_fixture(path)
                with self.assertRaises(IntegrityHold):
                    commit_fixture(path, *incoming(PROJECT, 2, 3, [("a", "again")]))

    def test_two_processes_same_exact_receipt_one_commit_one_replay(self):
        path, _ = self.baseline()
        intent, raw = incoming(PROJECT, 1, 2, [("a", "new")])
        q = self.ctx.Queue()
        self.addCleanup(q.close)
        start = self.ctx.Event()
        workers = [self.ctx.Process(target=concurrent_worker, args=(path, intent, raw, q, start))
                   for _ in range(2)]
        for proc in workers:
            proc.start()
        start.set()
        try:
            for proc in workers:
                self.join_worker(proc)
                self.assertEqual(proc.exitcode, 0)
        finally:
            for proc in workers:
                if proc.is_alive():
                    proc.terminate()
                    proc.join(3)
        self.assertCountEqual([q.get(timeout=3), q.get(timeout=3)],
                              [("decision", "OBSERVED"), ("decision", "REPLAY")])
        ledger = read_fixture(path)
        self.assertEqual(ledger.revision, 2)
        self.assertEqual(len(ledger.observations), 2)
        self.assertEqual(len(ledger.transitions), 2)

    def test_capacity_limit_is_hold_not_pruning(self):
        path, _ = self.baseline()
        with patch("scripts.nature_snapshot_durable_rehearsal.MAX_RECEIPTS", 2):
            d = commit_fixture(path, *incoming(PROJECT, 1, 2, [("a", "new")]))
            result = commit_fixture(path, *incoming(PROJECT, 2, 3, [("a", "other")]))
            self.assertEqual(result.code, "HOLD_CAPACITY")
            self.assertEqual(read_fixture(path), d.ledger)

    def test_existing_file_not_overwritten_wrong_format_and_source_rejected(self):
        path, first = self.baseline()
        with self.assertRaises(FileExistsError):
            create_fixture(self.dir, PROJECT)
        self.assertEqual(read_fixture(path), first)
        with self.assertRaises(ValueError):
            create_fixture(self.dir, "real-source")
        with self.assertRaises(ValueError):
            read_fixture(self.dir / "anything.sqlite3")
        bad_dir = self.dir / "bad"
        bad_dir.mkdir()
        bad = bad_dir / NAME
        with sqlite3.connect(bad) as db:
            db.execute("CREATE TABLE unrelated(a)")
        with self.assertRaises(IntegrityHold):
            read_fixture(bad)


if __name__ == "__main__":
    unittest.main()
