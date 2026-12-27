"""D1.3 small disposable fixtures exercise integrity and compaction boundaries."""
import gzip
from pathlib import Path
import tempfile
import unittest

from scripts import diary_delta_capacity_rehearsal as c
from scripts import diary_delta_storage_rehearsal as d


class CapacityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.full = self.root / "full"
        self.anchor_path = self.root / "external-anchor.json"
        self.pin, self.rows, _ = c.build_full(self.full, self.anchor_path, 32, 32, 40)
        self.anchor = c.anchor_read(self.anchor_path, self.pin)
        self.delta = self.root / "delta7"

    def build(self):
        c.build_delta(self.delta, self.full, self.anchor, 7)

    def pins(self, directory):
        return {p.name: c.sha(p.read_bytes()) for p in directory.iterdir()}

    def repack_file(self, directory, entry, obj):
        raw = d.canonical(obj)
        blob = gzip.compress(raw, compresslevel=6, mtime=0)
        (directory / entry["name"]).write_bytes(blob)
        entry.update(raw=len(raw), gzip=len(blob), sha=c.sha(blob))

    def test_exact_history_and_independent_fold(self):
        self.build()
        original = list(c.runs_read(self.full, self.anchor))
        recovered = list(c.runs_read(self.delta, self.anchor))
        self.assertEqual(len(recovered), 32)
        self.assertEqual([d.canonical(r) for r in original], [d.canonical(r) for r in recovered])
        expected = c.oracle(iter(original))
        self.assertEqual(c.restore_state(self.delta, self.anchor)[0], expected)
        state, start = c.restore_state(self.delta, self.anchor, True)
        self.assertEqual((state, start), (expected, 28))
        self.assertEqual(d.digest(state), self.anchor["final"])

    def test_compaction_preserves_all_original_bytes(self):
        self.build()
        before_full, before_delta = self.pins(self.full), self.pins(self.delta)
        compact = self.root / "delta30"
        c.build_delta(compact, self.delta, self.anchor, 30)
        whole = self.root / "whole"
        c.build_delta(whole, self.full, self.anchor, 32, False)
        expected = c.restore_state(self.full, self.anchor)[0]
        self.assertEqual(c.restore_state(compact, self.anchor, True), (expected, 30))
        self.assertEqual(c.restore_state(whole, self.anchor), (expected, 0))
        self.assertEqual([d.digest(r) for r in c.runs_read(compact, self.anchor)], self.anchor["runs"])
        self.assertEqual(self.pins(self.full), before_full)
        self.assertEqual(self.pins(self.delta), before_delta)
        with self.assertRaises(FileExistsError):
            c.build_delta(compact, self.delta, self.anchor, 30)

    def test_coverage_absence_and_quarantine(self):
        runs = list(c.generated(32, 32, 40))
        state = c.initial()
        c.apply(state, runs[0])
        self.assertEqual(state["revision"], 0)
        self.assertEqual(state["state"], {})
        c.apply(state, runs[1])
        self.assertEqual(len(state["state"]), 32)
        self.assertTrue(all(e[3] for e in state["events"]))
        c.apply(state, runs[2])
        key = "synthetic-a/SYN-0000"
        previous = state["state"][key].copy()
        c.apply(state, runs[3])
        c.apply(state, runs[4])
        self.assertEqual(state["state"][key], previous)
        c.apply(state, runs[5])
        self.assertEqual(state["state"][key]["count"], previous["count"] + 1)
        for run in runs[6:11]:
            c.apply(state, run)
        before = (d.digest(state["state"]), d.digest(state["events"]), state["revision"])
        c.apply(state, runs[11])
        self.assertEqual((d.digest(state["state"]), d.digest(state["events"]), state["revision"]), before)

    def test_gzip_limits_and_single_member(self):
        blob = gzip.compress(b"a" * 1000, mtime=0)
        self.assertEqual(c.unzip(blob, 1000), b"a" * 1000)
        for bad, limit in ((blob, 999), (blob[:-2], 1000), (blob+blob, 3000),
                           (blob+b"trailing", 3000), (b"bad", 10)):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    c.unzip(bad, limit)

    def test_anchor_mismatch_prevents_restore(self):
        with self.assertRaises(ValueError):
            c.anchor_read(self.anchor_path, "0"*64)
        self.anchor_path.write_bytes(d.canonical({**self.anchor, "runs": self.anchor["runs"][:-1]}))
        with self.assertRaises(ValueError):
            c.anchor_read(self.anchor_path, self.pin)

    def test_rehashed_full_observation_rewrite_rejected(self):
        ix = c.index_read(self.full, self.anchor)
        entry = ix["segments"][0]["file"]
        obj = c.file_read(self.full, entry, entry["name"])
        obj["run"]["rows"][0]["projection"]["title"] = "Synthetic altered title"
        obj["pin"] = d.digest(obj["run"])
        obj["disposition"] = d.classify(obj["run"])
        self.repack_file(self.full, entry, obj)
        (self.full / "index.json").write_bytes(d.canonical(ix))
        with self.assertRaises(ValueError):
            list(c.runs_read(self.full, self.anchor, 0, 1))

    def test_rehashed_checkpoint_rewrite_rejected(self):
        self.build()
        ix = c.index_read(self.delta, self.anchor)
        entry = ix["checkpoints"]["28"]
        state = c.file_read(self.delta, entry, entry["name"])
        state["revision"] += 1
        self.repack_file(self.delta, entry, state)
        (self.delta / "index.json").write_bytes(d.canonical(ix))
        with self.assertRaises(ValueError):
            c.restore_state(self.delta, self.anchor, True)
        with self.assertRaises(ValueError):
            c.restore_state(self.delta, self.anchor)

    def test_rehashed_membership_rewrite_rejected(self):
        self.build()
        ix = c.index_read(self.delta, self.anchor)
        entry = ix["segments"][0]["file"]
        obj = c.file_read(self.delta, entry, entry["name"])
        refs = obj["attempts"][0]["refs"]
        refs[0], refs[1] = refs[1], refs[0]
        self.repack_file(self.delta, entry, obj)
        (self.delta / "index.json").write_bytes(d.canonical(ix))
        with self.assertRaises(ValueError):
            list(c.runs_read(self.delta, self.anchor, 0, 1))

    def test_bounded_slot_declaration(self):
        run = next(c.generated(32, 8, 5))
        run["receipt"]["units"][0]["counts"] = [10**9]
        with self.assertRaises(ValueError):
            c.validate_run(run)

    def test_checkpoint_projection_is_not_full_historical_audit(self):
        self.build()
        expected, start = c.restore_state(self.delta, self.anchor, True)
        self.assertEqual(start, 28)
        (self.delta / "seg-00.gz").unlink()
        # The independent checkpoint + tail supports projection recovery,
        # but cannot prove omitted earlier segments still exist.
        self.assertEqual(c.restore_state(self.delta, self.anchor, True), (expected, 28))
        with self.assertRaises(ValueError):
            c.restore_state(self.delta, self.anchor)

    def test_missing_index_segment_or_wrong_range(self):
        self.build()
        ix = c.index_read(self.delta, self.anchor)
        ix["segments"].pop()
        (self.delta / "index.json").write_bytes(d.canonical(ix))
        with self.assertRaises(ValueError):
            list(c.runs_read(self.delta, self.anchor))

    def test_file_lengths_and_small_trial(self):
        r = c.trial(32, 8, 5)
        self.assertFalse(r["production_qualified"])
        self.assertFalse(r["migration_allowed"])
        self.assertTrue(r["original_bytes_preserved"])
        self.assertEqual(set(r["matched_full_group_payload"]), {"7", "30", "whole"})
        self.assertEqual(r["matched_full_group_payload"]["whole"]["segments"], 1)
        self.assertEqual(r["admitted"] + r["quarantined"], r["attempts"])
        for model in r["models"].values():
            self.assertEqual(model["actual_file_bytes"], model["segment_gzip_bytes"]
                             + model["checkpoint_gzip_bytes"] + model["index_bytes"])


if __name__ == "__main__":
    unittest.main()
