"""Invented graph and independent custody protocol regression tests."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase, mock
import shutil
import hashlib
import sqlite3

from scripts import shared_privacy_checkpoint_graph_rehearsal as g
from scripts import shared_privacy_durable_head_rehearsal as durable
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


class GraphCustodyTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name) / "primary.sqlite"
        self.c = Path(temp.name) / "custody.sqlite"
        self.policy, self.inherited = P0.read_bytes(), p1b.REGISTER.read_bytes()
        targets = (target(), target(field="source_date", alias="synthetic-item-b"),
                   target(p01.PROFILES[1], p01.FIXTURE_GROUP_VIEW, p01.GROUPS[0][2][0],
                          alias="synthetic-item-c"),
                   target(alias="synthetic-unrelated"))
        self.graph = g.Graph(targets, ((0, 1), (1, 2)))
        self.heads = tuple(state(t) for t in targets)
        self.init()
        self.actions = (action(self.heads[0]), action(self.heads[1], "restrict"),
                        action(self.heads[2], "restrict"))

    def init(self):
        g.initialize(self.p, self.c, self.policy, self.inherited, self.graph,
                     self.heads, 1, **YES)

    def plan(self, func, actions=None, candidates=None, graph=None, root=0, tick=10,
             primary=None, custody=None, prior=None):
        a = self.actions if actions is None else actions
        return func(primary or self.p, custody or self.c, self.policy, self.inherited,
                    graph or self.graph, self.heads if prior is None else prior,
                    root, a, a if candidates is None else candidates, tick, **YES)

    def stage(self, i=0, heads=None, lane="backup", tick=10, graph=None, p=None, c=None):
        heads = self.heads if heads is None else heads
        return g.stage(p or self.p, c or self.c, self.policy, self.inherited,
                       graph or self.graph, heads, copy(heads[i], lane), tick, **YES)

    def check(self, ticket, heads=None, i=0, lane="backup", tick=10):
        heads = self.heads if heads is None else heads
        return g.recheck(self.p, self.c, self.policy, self.inherited, self.graph,
                         heads, copy(heads[i], lane), tick, ticket, **YES)

    def finish(self):
        expected = self.plan(g.prepare)
        self.assertEqual(self.plan(g.apply), expected)
        return self.plan(g.reconcile)

    def test_roundtrip_fanout_and_unrelated(self):
        tickets = [self.stage(i) for i in range(4)]
        n = self.finish()
        self.assertEqual([(h.generation, h.status) for h in n],
                         [(2, "active"), (2, "restricted"), (2, "restricted"), (1, "active")])
        self.assertEqual(n[3], self.heads[3])
        for i in range(4):
            with self.assertRaises(g.Hold):
                self.check(tickets[i], n, i)
        for i in (0, 3):
            r = self.check(self.stage(i, n), n, i)
            self.assertTrue(r.fixture_copy_consistent)
            self.assertEqual(r.gate.decision, "HOLD")
        for i in (1, 2):
            for lane in lifecycle.LANES:
                with self.assertRaises(g.Hold):
                    self.stage(i, n, lane)

    def test_pending_suppresses_everything_even_unrelated(self):
        ticket = self.stage(3)
        self.plan(g.prepare)
        self.assertIsNone(self.plan(g.reconcile))
        for i in range(4):
            with self.assertRaises(g.Hold):
                self.stage(i)
        with self.assertRaises(g.Hold):
            self.check(ticket, i=3)
        self.plan(g.apply)
        with self.assertRaises(g.Hold):
            self.stage(3)
        n = self.plan(g.reconcile)
        self.stage(3, n)

    def test_erase_root_does_not_erase_dependents(self):
        a = (action(self.heads[0], "erase"), *self.actions[1:])
        self.plan(g.prepare, a)
        self.plan(g.apply, a)
        n = self.plan(g.reconcile, a)
        self.assertEqual([x.status for x in n], ["erased", "restricted", "restricted", "active"])

    def test_missing_extra_or_reordered_fanout_rejected(self):
        for a in (self.actions[:-1], (*self.actions, action(self.heads[3])),
                  (self.actions[1], self.actions[0], self.actions[2])):
            with self.assertRaises(g.Hold):
                self.plan(g.prepare, a)
        self.stage()

    def test_dependent_cannot_be_implicitly_erased_or_corrected(self):
        for kind in ("correct", "erase"):
            with self.assertRaises(g.Hold):
                self.plan(g.prepare, (self.actions[0], action(self.heads[1], kind), self.actions[2]))
        self.stage()

    def test_graph_roster_and_edge_tampering(self):
        for edges in ((), ((0, 1),), ((1, 0),), ((0, 1), (0, 1)), ((True, 2),)):
            with self.assertRaises(g.Hold):
                self.stage(graph=replace(self.graph, edges=edges))
        with self.assertRaises(g.Hold):
            self.stage(graph=replace(self.graph, targets=tuple(reversed(self.graph.targets))))

    def test_candidate_not_exact_expected(self):
        a = (replace(self.actions[0], decision_receipt=digest("wrong")), *self.actions[1:])
        with self.assertRaises(g.Hold):
            self.plan(g.prepare, candidates=a)
        self.stage()

    def test_different_root_and_plan_rejected_while_pending(self):
        self.plan(g.prepare)
        a = (replace(self.actions[0], decision_receipt=digest("alternate")), *self.actions[1:])
        for func in (g.apply, g.reconcile):
            with self.assertRaises(g.Hold):
                self.plan(func, a)
        with self.assertRaises(g.Hold):
            self.plan(g.prepare, (action(self.heads[3]),), root=3)
        self.plan(g.apply)
        self.plan(g.reconcile)

    def test_replay_and_stale_after_confirmation(self):
        self.finish()
        for func in (g.prepare, g.apply, g.reconcile):
            with self.assertRaises(g.Hold):
                self.plan(func)
        with self.assertRaises(g.Hold):
            self.stage()

    def test_primary_restore_rejected_independent_custody(self):
        old = self.p.with_name("old.sqlite")
        shutil.copyfile(self.p, old)
        n = self.finish()
        with self.assertRaises(g.Hold):
            self.stage(p=old)
        with self.assertRaises(g.Hold):
            self.stage(0, n, p=old)

    def test_both_rolled_back_is_explicit_limitation(self):
        p, c = self.p.with_name("old-p.sqlite"), self.c.with_name("old-c.sqlite")
        shutil.copyfile(self.p, p)
        shutil.copyfile(self.c, c)
        self.finish()
        # Not an authenticated external anchor: both independently restored files pass.
        self.assertIsInstance(self.stage(p=p, c=c), g.Ticket)

    def test_unprepared_primary_is_not_adopted(self):
        self.plan(g.prepare)
        a = (replace(self.actions[0], decision_receipt=digest("alternate")), *self.actions[1:])
        _, _, other, _ = g._plan(self.policy, self.inherited, self.graph, self.heads, 0, a, a, 10)
        with sqlite3.connect(self.p) as conn:
            conn.execute("UPDATE state SET vector=?", (other,))
        with self.assertRaises(g.Hold):
            self.plan(g.reconcile)

    def test_prior_before_commit_fault_stays_pending(self):
        self.plan(g.prepare)
        with mock.patch.object(durable, "_commit", side_effect=RuntimeError("before commit")):
            with self.assertRaises(RuntimeError):
                self.plan(g.apply)
        self.assertIsNone(self.plan(g.reconcile))
        self.plan(g.apply)
        self.plan(g.reconcile)

    def test_postcommit_fault_confirms_only_predicted_successor(self):
        self.plan(g.prepare)
        def fail(conn):
            conn.commit()
            raise RuntimeError("after commit")
        with mock.patch.object(durable, "_commit", side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.plan(g.apply)
        with self.assertRaises(g.Hold):
            self.stage()
        self.assertEqual(self.plan(g.reconcile)[2].status, "restricted")

    def test_confirmation_fault_stays_pending_then_recovers(self):
        self.plan(g.prepare)
        self.plan(g.apply)
        with mock.patch.object(durable, "_commit", side_effect=RuntimeError("before confirm")):
            with self.assertRaises(RuntimeError):
                self.plan(g.reconcile)
        with self.assertRaises(g.Hold):
            self.stage()
        self.assertIsNotNone(self.plan(g.reconcile))

    def test_two_preparers_only_one_pending(self):
        barrier = Barrier(2)
        def worker(a):
            barrier.wait(timeout=5)
            try:
                return self.plan(g.prepare, a)
            except g.Hold:
                return None
        a = (replace(self.actions[0], decision_receipt=digest("competing")), *self.actions[1:])
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(worker, (self.actions, a)))
        self.assertEqual(sum(v is not None for v in outcomes), 1)
        self.assertIsNone(self.plan(g.reconcile, self.actions if outcomes[0] else a))

    def test_stage_ticket_late_or_wrong_copy_rejected(self):
        t = self.stage()
        with self.assertRaises(g.Hold):
            self.check(t, lane="cache")
        with self.assertRaises(g.Hold):
            self.check(t, tick=9)
        with self.assertRaises(g.Hold):
            self.check(t, tick=25)
        n = self.finish()
        with self.assertRaises(g.Hold):
            self.check(t, n)

    def test_upstream_expiry_blocks_dependent_with_longer_deadline(self):
        heads = (replace(self.heads[0], review_until_tick=15), *self.heads[1:])
        p, c = self.p.with_name("expiry-p.sqlite"), self.c.with_name("expiry-c.sqlite")
        g.initialize(p, c, self.policy, self.inherited, self.graph, heads, 1, **YES)
        self.stage(2, heads, tick=14, p=p, c=c)
        with self.assertRaises(g.Hold):
            self.stage(2, heads, tick=15, p=p, c=c)
        self.stage(3, heads, tick=15, p=p, c=c)

    def test_create_only_alias_missing_and_confirmation(self):
        with self.assertRaises(FileExistsError):
            self.init()
        with self.assertRaises(g.Hold):
            self.stage(c=self.p)
        missing = self.c.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            self.stage(c=missing)
        self.assertFalse(missing.exists())
        with self.assertRaises(g.Hold):
            g.stage(self.p, self.c, self.policy, self.inherited, self.graph,
                    self.heads, copy(self.heads[0], "backup"), 10, confirm_synthetic=False)

    def test_raw_log_never_admitted(self):
        for lane in lifecycle.DENIED_LANES:
            with self.assertRaises(g.Hold):
                self.stage(lane=lane)

    def test_unrelated_root_changes_only_its_scope(self):
        a = (action(self.heads[3]),)
        self.plan(g.prepare, a, root=3)
        self.plan(g.apply, a, root=3)
        n = self.plan(g.reconcile, a, root=3)
        self.assertEqual(n[:3], self.heads[:3])
        self.assertEqual(n[3].generation, 2)
        for i in range(4):
            self.stage(i, n)

    def test_post_confirmation_commit_fault_does_not_replay(self):
        self.plan(g.prepare)
        self.plan(g.apply)
        _, _, _, predicted = g._plan(self.policy, self.inherited, self.graph, self.heads,
                                      0, self.actions, self.actions, 10)
        def fail(conn):
            conn.commit()
            raise RuntimeError("after confirmation")
        with mock.patch.object(durable, "_commit", side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.plan(g.reconcile)
        with self.assertRaises(g.Hold):
            self.plan(g.reconcile)
        self.stage(0, predicted)

    def test_corrupt_custody_and_missing_graph_head_block(self):
        with sqlite3.connect(self.c) as conn:
            conn.execute("UPDATE state SET confirmed=?", (digest("bad"),))
        with self.assertRaises(g.Hold):
            self.stage()
        with self.assertRaises(g.Hold):
            self.plan(g.prepare)
