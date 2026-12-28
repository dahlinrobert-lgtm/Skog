"""Invented fixture storage, no source/personal data."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase, mock
import shutil
import hashlib
import sqlite3

from scripts import shared_privacy_durable_head_rehearsal as store
from scripts import shared_privacy_lifecycle_rehearsal as lifecycle
from scripts import lansstyrelsen_production_field_register as p1b
from scripts import shared_field_privacy_rehearsal as p01

ROOT = Path(__file__).resolve().parents[1]
P0 = ROOT / "docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json"


def digest(label):
    return hashlib.sha256(("invented-lifecycle:" + label).encode()).hexdigest()


def target(source=p01.PROFILES[0], view="diary_state", field="status",
           cls="scoped_context", alias="synthetic-item-a"):
    return lifecycle.Target(p01.UseKey(source, p01.FIXTURE_VERSION, view, field,
                               p01.CLASSES[cls][0], "persist", p01.FIXTURE_SURFACE), alias)


def lanes(revision):
    return tuple((lane, digest(f"{revision}:{lane}")) for lane in lifecycle.LANES)


def state(t=None):
    return lifecycle.Fence(t or target(), 1, "active", lanes(1), digest("decision-1"), 1, 30, 25, False)


def action(s, kind="correct", tick=10):
    return lifecycle.Action(s.target, s.generation, s.generation + 1, s.decision_receipt,
                    digest(f"decision-{s.generation+1}"), kind, tick, tick + 10,
                    lanes(s.generation + 1) if kind == "correct" else ())


def copy(s, lane):
    return lifecycle.Copy(s.target, s.generation, lane, dict(s.lane_digests).get(lane, digest("absent")))



YES = {"confirm_synthetic": True}


class DurableHeadTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.sqlite"
        self.policy, self.inherited = P0.read_bytes(), p1b.REGISTER.read_bytes()
        self.s = state()
        store.initialize(self.path, self.policy, self.inherited, self.s, 1, **YES)

    def advance(self, s, a, tick=10, path=None):
        return store.advance(path or self.path, self.policy, self.inherited, s, a, a, tick, **YES)

    def admit(self, s, c, tick=10, path=None):
        return store.admit(path or self.path, self.policy, self.inherited, s, c, tick, **YES)

    def read(self, s, tick=10, path=None):
        return store.admitted_lanes(path or self.path, self.policy, self.inherited, s, tick, **YES)

    def fill(self):
        for lane in lifecycle.LANES:
            r = self.admit(self.s, copy(self.s, lane))
            self.assertTrue(r.fixture_copy_consistent)
            self.assertEqual(r.gate.decision, "HOLD")

    def test_create_only_and_missing_open(self):
        with self.assertRaises(FileExistsError):
            store.initialize(self.path, self.policy, self.inherited, self.s, 1, **YES)
        missing = self.path.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            self.read(self.s, path=missing)
        self.assertFalse(missing.exists())

    def test_confirmation_required(self):
        with self.assertRaises(store.Hold):
            store.admitted_lanes(self.path, self.policy, self.inherited, self.s, 10,
                                 confirm_synthetic=False)

    def test_reopen_and_idempotent_marker(self):
        self.fill()
        self.admit(self.s, copy(self.s, "backup"))
        self.assertEqual(self.read(self.s), tuple(sorted(lifecycle.LANES)))

    def test_correction_atomic_invalidation_all_lanes(self):
        self.fill()
        n = self.advance(self.s, action(self.s)).state
        self.assertEqual(self.read(n), ())
        for lane in lifecycle.LANES:
            with self.assertRaises(store.Hold):
                self.admit(self.s, copy(self.s, lane))
            with self.assertRaises(store.Hold):
                self.admit(n, copy(self.s, lane))
            self.admit(n, copy(n, lane))
        self.assertEqual(self.read(n), tuple(sorted(lifecycle.LANES)))

    def test_relabelled_backup_rejected(self):
        n = self.advance(self.s, action(self.s)).state
        with self.assertRaises(store.Hold):
            self.admit(n, replace(copy(self.s, "backup"), generation=n.generation))

    def test_erasure_and_restriction(self):
        self.fill()
        n = self.advance(self.s, action(self.s, "restrict")).state
        self.assertEqual(self.read(n), ())
        with self.assertRaises(store.Hold):
            self.admit(n, copy(self.s, "backup"))
        e = self.advance(n, action(n, "erase", 11), 11).state
        self.assertEqual(self.read(e, 11), ())
        with self.assertRaises(store.Hold):
            self.advance(e, action(e, tick=12), 12)

    def test_expiry_hides_without_deleting_markers(self):
        self.fill()
        self.assertEqual(self.read(self.s, 25), ())
        with sqlite3.connect(self.path) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM markers").fetchone(), (6,))
        with self.assertRaises(store.Hold):
            self.admit(self.s, copy(self.s, "backup"), 25)

    def test_old_db_restore_rejects_independent_current_head(self):
        self.fill()
        old = self.path.with_name("old.sqlite")
        shutil.copyfile(self.path, old)
        n = self.advance(self.s, action(self.s)).state
        with self.assertRaises(store.Hold):
            self.read(n, path=old)
        # Explicit limitation: both old DB and old external expectation match.
        self.assertEqual(self.read(self.s, path=old), tuple(sorted(lifecycle.LANES)))

    def test_precommit_exception_preserves_head_and_markers(self):
        self.fill()
        with mock.patch.object(store, "_commit", side_effect=RuntimeError("before commit")):
            with self.assertRaises(RuntimeError):
                self.advance(self.s, action(self.s))
        self.assertEqual(self.read(self.s), tuple(sorted(lifecycle.LANES)))

    def test_postcommit_ambiguity_needs_predicted_next_head(self):
        a = action(self.s)
        predicted = lifecycle.propose(self.policy, self.inherited, self.s, self.s, a, a, 10).state
        def committed_then_failed(conn):
            conn.commit()
            raise RuntimeError("after commit")
        with mock.patch.object(store, "_commit", side_effect=committed_then_failed):
            with self.assertRaises(RuntimeError):
                self.advance(self.s, a)
        with self.assertRaises(store.Hold):
            self.read(self.s)
        self.assertEqual(self.read(predicted), ())

    def test_concurrent_writers_one_wins(self):
        barrier = Barrier(2)
        def writer(a):
            barrier.wait(timeout=5)
            try:
                return self.advance(self.s, a).state
            except store.Hold:
                return None
        a = action(self.s)
        b = replace(a, decision_receipt=digest("other-action"))
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(writer, [a, b]))
        winners = [v for v in outcomes if v is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.read(winners[0]), ())

    def test_concurrent_old_admission_never_survives_correction(self):
        barrier = Barrier(2)
        def writer():
            barrier.wait(timeout=5)
            return self.advance(self.s, action(self.s)).state
        def reader():
            barrier.wait(timeout=5)
            try:
                self.admit(self.s, copy(self.s, "backup"))
            except store.Hold:
                pass
        with ThreadPoolExecutor(max_workers=2) as pool:
            w, r = pool.submit(writer), pool.submit(reader)
            n = w.result(timeout=8)
            r.result(timeout=8)
        self.assertEqual(self.read(n), ())

    def test_wrong_scope_and_marker_corruption(self):
        with self.assertRaises(store.Hold):
            self.read(replace(self.s, target=target(alias="synthetic-other")))
        self.fill()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE markers SET digest=? WHERE lane='backup'", (digest("bad"),))
        with self.assertRaises(store.Hold):
            self.read(self.s)
        with self.assertRaises(store.Hold):
            self.advance(self.s, action(self.s))

    def test_raw_log_never_admitted(self):
        for lane in lifecycle.DENIED_LANES:
            with self.assertRaises(store.Hold):
                self.admit(self.s, copy(self.s, lane))
        self.assertEqual(self.read(self.s), ())
