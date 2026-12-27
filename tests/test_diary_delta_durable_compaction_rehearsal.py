"""Synthetic local process exits; never use real source or storage paths."""
import os
from pathlib import Path
import tempfile
import unittest

from scripts import diary_delta_durable_compaction_rehearsal as r
from scripts import diary_delta_capacity_rehearsal as c


@unittest.skipUnless(os.name == "posix", "POSIX hard-limit rehearsal only")
class DurableCompactionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="synthetic-d14-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pin = r.create_fixture(self.root)
        self.before = [c.archive_pins(self.root / name) for name in ("full", "delta7")]

    def original(self):
        self.assertEqual(self.before, [c.archive_pins(self.root / name)
                                      for name in ("full", "delta7")])

    def state(self, revision, orphans):
        view, exit_code, limits = r.supervised(self.root, self.pin, operation="recover")
        self.assertEqual(exit_code, 0)
        self.assertEqual(limits, [(r.MEM, r.MEM), (r.CPU, r.CPU), (r.FILE, r.FILE)])
        self.assertEqual(view["revision"], revision)
        self.assertEqual(len(view["quarantined_candidates"]), orphans)
        self.assertEqual(view["runs"], 32)
        self.assertFalse(view["production_allowed"])
        self.assertFalse(view["deletion_allowed"])
        self.original()
        return view

    def test_normal_publish_and_replay(self):
        initial = self.state(0, 0)
        code, exit_code, limits = r.supervised(self.root, self.pin)
        self.assertEqual((code, exit_code), ("PUBLISHED", 0))
        self.assertEqual(limits, [(r.MEM, r.MEM), (r.CPU, r.CPU), (r.FILE, r.FILE)])
        result = self.state(1, 0)
        self.assertEqual(result["projection"], initial["projection"])
        self.assertEqual(r.supervised(self.root, self.pin)[0], "REPLAY")
        self.assertEqual(self.state(1, 0), result)

    def interrupted(self, stage, revision):
        self.assertEqual(r.supervised(self.root, self.pin, fault=stage)[:2],
                         ("EXIT_HOLD", 73))
        self.state(revision, 1-revision)
        self.assertEqual(r.supervised(self.root, self.pin)[0],
                         "PUBLISHED" if revision == 0 else "REPLAY")
        self.state(1, 1-revision)

    def test_exit_partial_artificial_segment(self):
        self.interrupted("partial_build", 0)

    def test_exit_after_build(self):
        self.interrupted("after_build", 0)

    def test_exit_after_sync(self):
        self.interrupted("after_sync", 0)

    def test_exit_in_transaction(self):
        self.interrupted("after_update", 0)

    def test_exit_after_commit_before_reply(self):
        self.interrupted("after_commit", 1)

    def test_anchor_mismatch_never_publishes(self):
        self.assertEqual(r.supervised(self.root, "0"*64)[0], "HOLD")
        with self.assertRaises(ValueError):
            r.recover(self.root, "0"*64)
        self.state(0, 0)

    def test_corrupt_old_prefix_not_hidden_by_checkpoint(self):
        (self.root / "delta7" / "seg-00.gz").unlink()
        self.assertEqual(r.supervised(self.root, self.pin)[0], "HOLD")
        with self.assertRaises(ValueError):
            r.recover(self.root, self.pin)

    def test_corrupt_active_no_silent_fallback(self):
        self.assertEqual(r.supervised(self.root, self.pin)[0], "PUBLISHED")
        view = self.state(1, 0)
        (self.root / view["active"] / "seg-00.gz").unlink()
        with self.assertRaises(ValueError):
            r.recover(self.root, self.pin)
        self.assertEqual(r.supervised(self.root, self.pin)[0], "HOLD")
        self.assertEqual(r.supervised(self.root, self.pin, operation="recover")[0], "HOLD")
        self.original()

    def test_candidate_budget_no_cleanup(self):
        for i in range(r.MAX_GENERATIONS):
            (self.root / ("delta30-" + f"{i:032x}")).mkdir()
        self.assertEqual(r.supervised(self.root, self.pin)[0], "HOLD")
        self.state(0, r.MAX_GENERATIONS)

    def test_hard_memory_and_file_limits(self):
        self.assertEqual(r.supervised(self.root, self.pin, probe="memory")[0], "MEMORY_LIMIT")
        result = r.supervised(self.root, self.pin, probe="file")
        self.assertIn(result[0], ("FILE_LIMIT", "EXIT_HOLD"))
        self.assertEqual((self.root / "limit-probe").stat().st_size, 1024)
        # Test-only probe path is intentionally outside allowed archive inventory.
        (self.root / "limit-probe").unlink()
        self.state(0, 0)

    def test_hard_cpu_and_wall_limits(self):
        status, code, _ = r.supervised(self.root, self.pin, probe="cpu", wall=5)
        self.assertEqual(status, "EXIT_HOLD")
        self.assertLess(code, 0)
        self.assertEqual(r.supervised(self.root, self.pin, probe="wall", wall=0.5)[0],
                         "DEADLINE_HOLD")
        self.state(0, 0)


if __name__ == "__main__":
    unittest.main()
