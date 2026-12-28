"""D1.4b: invented local fixtures and actual independent POSIX processes."""
import multiprocessing as mp
import os
from pathlib import Path
import tempfile
import unittest

from scripts import diary_delta_contention_rehearsal as x
from scripts import diary_delta_durable_compaction_rehearsal as r
from scripts import diary_delta_capacity_rehearsal as c


def actor(conn, root, anchor, expected, mode, fault=None):
    try:
        r.limits()
        if mode in ("hold", "exit_holder"):
            with x.locked(root):
                conn.send("LOCKED")
                if not conn.poll(10) or conn.recv() != "GO":
                    raise RuntimeError("fixture barrier")
                if mode == "exit_holder":
                    os._exit(74)
                conn.send(x._publish_locked(root, anchor, expected))
        else:
            conn.send(x.attempt(root, anchor, expected, fault))
    finally:
        conn.close()


@unittest.skipUnless(os.name == "posix", "POSIX directory flock rehearsal")
class ContentionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="synthetic-d14b-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.anchor = r.create_fixture(self.root)
        self.initial = x.observe(self.root, self.anchor)
        self.originals = [c.archive_pins(self.root / n) for n in ("full", "delta7")]
        self.ctx = mp.get_context("spawn")

    def start(self, mode="attempt", fault=None, expected=None):
        parent, child = self.ctx.Pipe()
        proc = self.ctx.Process(target=actor, args=(child, self.root, self.anchor,
                     self.initial["pin"] if expected is None else expected, mode, fault))
        proc.start()
        child.close()
        def cleanup():
            if proc.is_alive():
                proc.kill()
                proc.join(5)
            parent.close()
            proc.close()
        self.addCleanup(cleanup)
        return parent, proc

    def recv(self, c):
        self.assertTrue(c.poll(15), "fixture child deadline")
        return c.recv()

    def join(self, p, expected=0):
        p.join(15)
        self.assertFalse(p.is_alive())
        self.assertEqual(p.exitcode, expected)

    def verify_originals(self):
        self.assertEqual(self.originals, [c.archive_pins(self.root / n)
                                         for n in ("full", "delta7")])
    def result(self, value, status):
        self.assertEqual(value["status"], status)
        self.assertFalse(value["production_allowed"])
        self.assertFalse(value["deletion_allowed"])
        self.assertFalse(value["privacy_copy_allowed"])
        return value

    def test_two_processes_one_candidate(self):
        gate, holder = self.start("hold")
        self.assertEqual(self.recv(gate), "LOCKED")
        contender, p = self.start()
        self.result(self.recv(contender), "BUSY_HOLD")
        self.join(p)
        self.assertEqual(r.inventory(self.root)[0], 0)
        gate.send("GO")
        committed = self.result(self.recv(gate), "PUBLISHED")
        self.join(holder)
        self.assertEqual(r.inventory(self.root)[0], 1)
        self.assertEqual(x.observe(self.root, self.anchor), committed["observed_head"])
        self.verify_originals()

    def test_abrupt_lock_holder_exit_releases_without_candidate(self):
        gate, holder = self.start("exit_holder")
        self.assertEqual(self.recv(gate), "LOCKED")
        gate.send("GO")
        self.join(holder, 74)
        self.assertEqual(r.inventory(self.root)[0], 0)
        self.assertEqual(x.observe(self.root, self.anchor), self.initial)
        c1, p = self.start()
        self.result(self.recv(c1), "PUBLISHED")
        self.join(p)
        self.verify_originals()

    def test_old_head_cannot_replay_or_create_candidate(self):
        c1, p = self.start()
        after = self.result(self.recv(c1), "PUBLISHED")["observed_head"]
        self.join(p)
        before = r.inventory(self.root)
        self.assertIsNone(self.result(x.attempt(self.root, self.anchor,
            self.initial["pin"]), "STALE_HOLD")["observed_head"])
        self.result(x.attempt(self.root, self.anchor, after["pin"]), "REPLAY")
        self.assertEqual(r.inventory(self.root), before)
        self.verify_originals()

    def test_crash_before_commit_retains_orphan_and_expected_head(self):
        _, p = self.start(fault="after_update")
        self.join(p, 73)
        self.assertEqual(x.observe(self.root, self.anchor), self.initial)
        self.assertEqual(len(r.recover(self.root, self.anchor)["quarantined_candidates"]), 1)
        c1, p = self.start()
        self.result(self.recv(c1), "PUBLISHED")
        self.join(p)
        self.assertEqual(r.inventory(self.root)[0], 2)
        self.assertEqual(len(r.recover(self.root, self.anchor)["quarantined_candidates"]), 1)
        self.verify_originals()

    def test_crash_after_commit_does_not_auto_adopt_new_head(self):
        _, p = self.start(fault="after_commit")
        self.join(p, 73)
        self.result(x.attempt(self.root, self.anchor, self.initial["pin"]), "STALE_HOLD")
        observed = x.observe(self.root, self.anchor)
        self.assertEqual(observed["revision"], 1)
        self.result(x.attempt(self.root, self.anchor, observed["pin"]), "REPLAY")
        self.assertEqual(r.inventory(self.root)[0], 1)
        self.verify_originals()

    def test_old_catalog_against_new_external_head_holds(self):
        path = self.root / r.DB
        old = path.read_bytes()
        c1, p = self.start()
        new = self.result(self.recv(c1), "PUBLISHED")["observed_head"]
        self.join(p)
        # Deliberate rollback of disposable fixture DB only, no real data.
        path.write_bytes(old)
        self.assertEqual(x.observe(self.root, self.anchor), self.initial)
        self.result(x.attempt(self.root, self.anchor, new["pin"]), "STALE_HOLD")
        self.assertEqual(r.inventory(self.root)[0], 1)
        self.verify_originals()

    def test_wrong_expected_invalid_anchor_and_budget_hold(self):
        self.result(x.attempt(self.root, self.anchor, None), "HOLD")
        self.result(x.attempt(self.root, "0"*64, self.initial["pin"]), "HOLD")
        self.result(x.attempt(self.root, self.anchor, "0"*64), "STALE_HOLD")
        self.assertEqual(r.inventory(self.root)[0], 0)
        for i in range(r.MAX_GENERATIONS):
            (self.root / ("delta30-" + f"{i:032x}")).mkdir()
        self.result(x.attempt(self.root, self.anchor, self.initial["pin"]), "HOLD")
        self.assertEqual(r.inventory(self.root)[0], r.MAX_GENERATIONS)
        self.assertEqual(x.observe(self.root, self.anchor), self.initial)
        self.verify_originals()


if __name__ == "__main__":
    unittest.main()
