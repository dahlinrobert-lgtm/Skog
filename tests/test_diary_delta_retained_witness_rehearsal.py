"""D1.4d synthetic witness, actual disposable file rollback only."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import os
import shutil
import unittest

from scripts import diary_delta_retained_witness_rehearsal as w
from scripts import diary_delta_contention_rehearsal as a
from scripts import diary_delta_durable_compaction_rehearsal as d
from scripts import diary_delta_privacy_fence_rehearsal as s
from scripts import shared_privacy_checkpoint_graph_rehearsal as g
from test_shared_privacy_checkpoint_graph_rehearsal import P0, p1b, target, state, action

YES = {"confirm_synthetic": True}


@unittest.skipUnless(os.name == "posix", "POSIX archive fixture")
class WitnessTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "archive"
        self.root.mkdir()
        self.p, self.c = self.base / "p.sqlite", self.base / "c.sqlite"
        self.anchor = d.create_fixture(self.root)
        self.pin = a.observe(self.root, self.anchor)["pin"]
        self.policy, self.inherited = P0.read_bytes(), p1b.REGISTER.read_bytes()
        h = state(target())
        h = replace(h, lane_digests=tuple((lane, s.lane_binding(self.anchor, self.pin,
                      h.target, h.generation, lane)) for lane in s.lifecycle.LANES))
        self.heads = (h,)
        self.roster = g.Graph((h.target,), ())
        g.initialize(self.p, self.c, self.policy, self.inherited, self.roster, self.heads, 1, **YES)
        self.old = w.observe(*self.args(), **YES)
        self.witness = w.Witness(self.old, **YES)

    def args(self, root=None, p=None, c=None, heads=None, pin=None):
        return (root or self.root, p or self.p, c or self.c, self.policy, self.inherited,
                self.roster, heads or self.heads, self.anchor, pin or self.pin, 10)

    def test_exact_inventory_and_quarantine_change(self):
        self.assertEqual(self.witness.check(self.old, *self.args(), **YES).status, "METADATA_CURRENT")
        self.assertEqual({x.role for x in self.old.artifacts}, {"original", "active"})
        self.assertTrue(all(x.files for x in self.old.artifacts))
        self.assertFalse(self.witness.check(self.old, *self.args(), **YES).restore_allowed)
        q = self.root / ("delta30-" + "0"*32)
        q.mkdir()
        (q / "seg-00.gz").write_bytes(b"partial")
        changed = w.observe(*self.args(), **YES)
        self.assertEqual(changed.catalog, self.old.catalog)
        self.assertEqual(next(x.role for x in changed.artifacts if x.directory == q.name), "quarantine")
        self.assertNotEqual(changed.pin, self.old.pin)
        self.assertEqual(self.witness.check(self.old, *self.args(), **YES).status, "HOLD")
        (q / "seg-00.gz").write_bytes(b"changed")
        self.assertNotEqual(w.observe(*self.args(), **YES).pin, changed.pin)

    def test_pending_old_state_and_unexpected_inventory(self):
        planned = replace(self.old, vector="a"*64)
        self.assertEqual(self.witness.prepare(self.old, planned, **YES).status, "PENDING")
        self.assertEqual(self.witness.check(self.old, *self.args(), **YES).status, "HOLD")
        self.assertEqual(self.witness.reconcile(self.old, planned, *self.args(), **YES).status, "PENDING")
        q = self.root / ("delta30-" + "1"*32)
        q.mkdir()
        self.assertEqual(self.witness.reconcile(self.old, planned, *self.args(), **YES).status, "HOLD")
        self.assertEqual(self.witness.prepare(self.old, replace(planned, vector="b"*64), **YES).status, "HOLD")

    def test_separately_retained_witness_rejects_joint_rollback(self):
        # Stage an exact planned successor in a separate disposable clone.
        clone = self.base / "clone"
        shutil.copytree(self.root, clone)
        cp, cc = self.base / "cp.sqlite", self.base / "cc.sqlite"
        shutil.copyfile(self.p, cp)
        shutil.copyfile(self.c, cc)
        new_pin = a.attempt(clone, self.anchor, self.pin)["observed_head"]["pin"]
        h = self.heads[0]
        bound = tuple((lane, s.lane_binding(self.anchor, new_pin, h.target, 2, lane))
                      for lane in s.lifecycle.LANES)
        act = (replace(action(h, "correct"), replacement_digests=bound),)
        args = (cp, cc, self.policy, self.inherited, self.roster, self.heads, 0, act, act, 10)
        g.prepare(*args, **YES); g.apply(*args, **YES)
        new_heads = g.reconcile(*args, **YES)
        planned = w.observe(*self.args(clone, cp, cc, new_heads, new_pin), **YES)
        self.assertEqual(self.witness.prepare(self.old, planned, **YES).status, "PENDING")
        self.assertEqual(self.witness.reconcile(self.old, planned, *self.args(), **YES).status, "PENDING")
        # Simulate the prepared state installed across the three disposable stores.
        oldroot = self.base / "old-archive"
        old_p, old_c = self.p.read_bytes(), self.c.read_bytes()
        self.root.rename(oldroot)
        shutil.copytree(clone, self.root)
        shutil.copyfile(cp, self.p)
        shutil.copyfile(cc, self.c)
        self.assertEqual(self.witness.reconcile(self.old, planned,
                         *self.args(heads=new_heads, pin=new_pin), **YES).status, "CHECKPOINT_CONFIRMED")
        self.assertEqual(self.witness.check(planned, *self.args(heads=new_heads, pin=new_pin),
                         **YES).status, "METADATA_CURRENT")
        # Actual rollback of all three fixture stores at their original paths.
        self.root.rename(self.base / "new-archive")
        oldroot.rename(self.root)
        self.p.write_bytes(old_p)
        self.c.write_bytes(old_c)
        self.assertTrue(s.stage(self.root, self.p, self.c, self.policy, self.inherited,
                        self.roster, self.heads, self.anchor, self.pin,
                        s.lifecycle.Copy(h.target, 1, "backup", dict(h.lane_digests)["backup"]),
                        10, **YES).ticket is not None)
        # All three stores are now old; witness retained.
        self.assertEqual(self.witness.check(self.old, *self.args(), **YES).status, "HOLD")
        self.assertEqual(self.witness.check(planned, *self.args(), **YES).status, "HOLD")
        self.assertEqual(self.witness.check(planned, *self.args(clone, cp, cc, new_heads, new_pin),
                         **YES).status, "METADATA_CURRENT")
        self.assertEqual(self.witness.prepare(planned, self.old, **YES).status, "HOLD")
        # Explicit limitation: a separately reset witness can accept the old data.
        reset = w.Witness(self.old, **YES)
        self.assertEqual(reset.check(self.old, *self.args(), **YES).status, "METADATA_CURRENT")

    def test_pending_privacy_blocks_observation_and_no_authority(self):
        h = self.heads[0]
        act = (action(h, "restrict"),)
        g.prepare(self.p, self.c, self.policy, self.inherited, self.roster, self.heads,
                  0, act, act, 10, **YES)
        r = self.witness.check(self.old, *self.args(), **YES)
        self.assertEqual(r.status, "HOLD")
        self.assertFalse(r.restore_allowed or r.deletion_allowed or r.production_allowed)

    def test_busy_and_false_confirmation(self):
        with a.locked(self.root):
            self.assertEqual(self.witness.check(self.old, *self.args(), **YES).status, "HOLD")
        self.assertEqual(self.witness.check(self.old, *self.args(), confirm_synthetic=False).status, "HOLD")

    def test_unknown_inventory_holds(self):
        (self.root / "unexpected.txt").write_text("invented")
        self.assertEqual(self.witness.check(self.old, *self.args(), **YES).status, "HOLD")

    def test_replay_and_wrong_scope(self):
        self.assertEqual(self.witness.prepare(self.old, self.old, **YES).status, "HOLD")
        self.assertEqual(self.witness.prepare(self.old, replace(self.old, anchor="f"*64), **YES).status, "HOLD")


if __name__ == "__main__":
    unittest.main()
