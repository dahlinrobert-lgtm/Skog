"""Disposable D1.4c fixture integration; no actual restoration or grants."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import os
import sqlite3
import unittest

from scripts import diary_delta_privacy_fence_rehearsal as s
from scripts import diary_delta_contention_rehearsal as a
from scripts import diary_delta_durable_compaction_rehearsal as d
from scripts import diary_delta_capacity_rehearsal as c
from scripts import shared_privacy_checkpoint_graph_rehearsal as g
from scripts import shared_privacy_lifecycle_rehearsal as l
from test_shared_privacy_checkpoint_graph_rehearsal import P0, p1b, target, state, action, copy

YES = {"confirm_synthetic": True}


@unittest.skipUnless(os.name == "posix", "POSIX archive fixture")
class DiaryPrivacyFenceTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "archive"
        self.root.mkdir()
        self.p, self.c = base / "primary.sqlite", base / "custody.sqlite"
        self.anchor = d.create_fixture(self.root)
        self.pin = a.observe(self.root, self.anchor)["pin"]
        self.orig = [c.archive_pins(self.root/n) for n in ("full", "delta7")]
        self.policy, self.inherited = P0.read_bytes(), p1b.REGISTER.read_bytes()
        states = (state(target(alias="synthetic-upstream")), state(target(field="source_date",
                  alias="synthetic-diary-archive")))
        self.roster = g.Graph(tuple(h.target for h in states), ((0, 1),))
        h = states[1]
        bound = tuple((lane, s.lane_binding(self.anchor, self.pin, h.target, h.generation, lane))
                      for lane in l.LANES)
        self.heads = (states[0], replace(h, lane_digests=bound))
        g.initialize(self.p, self.c, self.policy, self.inherited, self.roster, self.heads, 1, **YES)

    def args(self, lane="backup", heads=None, pin=None, now=10, candidate=None):
        h = self.heads if heads is None else heads
        return (self.root, self.p, self.c, self.policy, self.inherited, self.roster, h,
                self.anchor, self.pin if pin is None else pin,
                candidate or copy(h[1], lane), now)

    def stages(self, **kw):
        return s.stage(*self.args(**kw), **YES)

    def transition(self, func, tick=10):
        actions = (action(self.heads[0], "restrict", tick), action(self.heads[1], "restrict", tick))
        return func(self.p, self.c, self.policy, self.inherited, self.roster, self.heads,
                    0, actions, actions, tick, **YES)

    def assert_hold(self, r):
        self.assertEqual(r.status, "HOLD")
        self.assertIsNone(r.ticket)
        self.assertFalse(r.fixture_rechecked)

    def test_six_lanes_readonly_and_raw_log_denied(self):
        old = [p.read_bytes() for p in (self.p, self.c, self.root/d.DB)]
        for lane in l.LANES:
            r = self.stages(lane=lane)
            self.assertEqual(r.status, "METADATA_STAGED")
            result = s.recheck(*self.args(lane=lane), r.ticket, **YES)
            self.assertTrue(result.fixture_rechecked)
            for x in (r, result):
                self.assertEqual(x.decision, "HOLD")
                self.assertFalse(x.restore_allowed or x.deletion_allowed or x.production_allowed)
        for lane in l.DENIED_LANES:
            self.assert_hold(self.stages(lane=lane))
        self.assertEqual(old, [p.read_bytes() for p in (self.p, self.c, self.root/d.DB)])
        self.assertEqual(self.orig, [c.archive_pins(self.root/n) for n in ("full", "delta7")])
        self.assertEqual(d.inventory(self.root)[0], 0)

    def test_archive_advance_blocks_old_ticket_and_unbound_new_pin(self):
        t = self.stages().ticket
        new = a.attempt(self.root, self.anchor, self.pin)
        self.assertEqual(new["status"], "PUBLISHED")
        self.assert_hold(s.recheck(*self.args(), t, **YES))
        self.assert_hold(self.stages(pin=new["observed_head"]["pin"]))
        self.assertEqual(self.orig, [c.archive_pins(self.root/n) for n in ("full", "delta7")])

    def test_explicit_new_fence_binding_after_archive_advance(self):
        old = self.stages().ticket
        new_pin = a.attempt(self.root, self.anchor, self.pin)["observed_head"]["pin"]
        h = self.heads[1]
        bound = tuple((lane, s.lane_binding(self.anchor, new_pin, h.target, h.generation+1, lane))
                      for lane in l.LANES)
        act = (replace(action(h, "correct"), replacement_digests=bound),)
        args = (self.p, self.c, self.policy, self.inherited, self.roster, self.heads,
                1, act, act, 10)
        g.prepare(*args, **YES)
        g.apply(*args, **YES)
        next_heads = g.reconcile(*args, **YES)
        self.assert_hold(s.recheck(*self.args(heads=next_heads, pin=new_pin), old, **YES))
        new = self.stages(heads=next_heads, pin=new_pin)
        self.assertEqual(new.status, "METADATA_STAGED")
        self.assertTrue(s.recheck(*self.args(heads=next_heads, pin=new_pin), new.ticket, **YES).fixture_rechecked)

    def test_pending_and_restricted_fanout(self):
        t = self.stages().ticket
        self.transition(g.prepare)
        self.assert_hold(self.stages())
        self.assert_hold(s.recheck(*self.args(), t, **YES))
        self.transition(g.apply)
        self.assert_hold(self.stages())
        new = self.transition(g.reconcile)
        self.assertEqual(new[1].status, "restricted")
        self.assert_hold(self.stages(heads=new))

    def test_expired_and_false_confirmation(self):
        self.assert_hold(self.stages(now=25))
        self.assert_hold(s.stage(*self.args(), confirm_synthetic=False))

    def test_contention_and_no_repin(self):
        with a.locked(self.root):
            self.assert_hold(self.stages())
        self.assert_hold(self.stages(pin="0"*64))
        self.assertIsNotNone(self.stages().ticket)

    def test_reservation_spans_archive_audit(self):
        old = a._head_locked
        def audit(root, anchor):
            self.assertEqual(a.attempt(root, anchor, self.pin)["status"], "BUSY_HOLD")
            for path in (self.c, self.p):
                conn = sqlite3.connect(path, timeout=0, isolation_level=None)
                try:
                    with self.assertRaises(sqlite3.OperationalError):
                        conn.execute("BEGIN IMMEDIATE")
                finally:
                    conn.close()
            return old(root, anchor)
        with mock.patch.object(a, "_head_locked", side_effect=audit):
            self.assertIsNotNone(self.stages().ticket)
        self.assertEqual(d.inventory(self.root)[0], 0)

    def test_tampered_ticket_and_copy(self):
        t = self.stages().ticket
        self.assert_hold(s.recheck(*self.args(), replace(t, staged_tick=11), **YES))
        self.assert_hold(s.recheck(*self.args(), replace(t, catalog_pin="0"*64), **YES))
        self.assert_hold(self.stages(candidate=replace(copy(self.heads[1], "backup"), digest="0"*64)))

    def test_same_archive_with_integrity_only_not_fence(self):
        t = self.stages().ticket
        self.transition(g.prepare)
        self.transition(g.apply)
        self.transition(g.reconcile)
        self.assertEqual(a.observe(self.root, self.anchor)["pin"], self.pin)
        self.assert_hold(s.recheck(*self.args(), t, **YES))


if __name__ == "__main__":
    unittest.main()
