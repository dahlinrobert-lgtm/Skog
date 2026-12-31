import gzip
import json
import unittest

from scripts import sgu_mineral_rights_synthetic_capacity as c


def edit(blob, fn):
    obj = json.loads(c._unzip(blob))
    fn(obj)
    return gzip.compress(c.d._raw(obj), compresslevel=6, mtime=0)


class CapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.attempts = c.generated(40, 35, 40)
        cls.anchor = c.anchor(cls.attempts)
        cls.pin = c.sha(cls.anchor)
        cls.archives = {mode: c.pack(cls.attempts, mode) for mode in c.MODES}

    def test_exact_all_attempts_all_modes(self):
        for mode, archive in self.archives.items():
            with self.subTest(mode=mode):
                rows, counts = c.audit(archive, mode, self.anchor, self.pin)
                self.assertEqual(rows, self.attempts)
                self.assertEqual((counts["held"], counts["repeats"]), (2, 1))
                self.assertEqual(sum(counts[k] for k in ("accepted", "held", "repeats")), len(rows))

    def test_checkpoint_chain_bounds(self):
        for mode, cap in (("full", 0), ("checkpoint7", 6), ("checkpoint30", 29)):
            with self.subTest(mode=mode):
                _, s = c.audit(self.archives[mode], mode, self.anchor, self.pin)
                self.assertLessEqual(s["max_delta_chain"], cap)

    def test_deterministic_input_and_pack(self):
        self.assertEqual(c.generated(40, 35, 40), self.attempts)
        self.assertEqual(c.pack(self.attempts, "delta"), self.archives["delta"])

    def test_repack_from_verified_history_no_mutation(self):
        old = self.archives["checkpoint7"]
        copy_before = tuple(c.sha(b) for b in old)
        rows, _ = c.audit(old, "checkpoint7", self.anchor, self.pin)
        compact = c.pack(rows, "checkpoint30")
        self.assertEqual(compact, self.archives["checkpoint30"])
        self.assertEqual(tuple(c.sha(b) for b in old), copy_before)
        self.assertEqual(c.audit(compact, "checkpoint30", self.anchor, self.pin)[0], self.attempts)

    def test_anchor_wrong_pin_or_removed_frame(self):
        archive = self.archives["delta"]
        with self.assertRaises(ValueError):
            c.audit(archive, "delta", self.anchor, "0"*64)
        with self.assertRaises(ValueError):
            c.audit(archive[1:], "delta", self.anchor, self.pin)
        with self.assertRaises(ValueError):
            c.audit(archive[:1]+archive[2:]+archive[-1:], "delta", self.anchor, self.pin)

    def test_tampering_rejected_even_when_recompressed(self):
        archive = self.archives["delta"]
        for label, fn in (
            ("index", lambda f: f.update(index=12)),
            ("publication", lambda f: f["receipt"].update(publication_authorized=True)),
            ("patch", lambda f: f["payload"]["updated"].clear()),
            ("counts", lambda f: f["receipt"]["change_counts"].update(updated=999)),
            ("kind", lambda f: f.update(kind="checkpoint"))):
            with self.subTest(case=label), self.assertRaises(ValueError):
                c.audit(archive[:1]+(edit(archive[1], fn),)+archive[2:],
                        "delta", self.anchor, self.pin)

    def test_invalid_gzip_never_accepted(self):
        archive = self.archives["delta"]
        for label, bad in (("truncated", archive[0][:-1]),
                           ("trailing", archive[0]+b"x"),
                           ("concat", archive[0]+archive[0])):
            with self.subTest(case=label), self.assertRaises(ValueError):
                c.audit((bad,)+archive[1:], "delta", self.anchor, self.pin)

    def test_measurement_includes_common_anchor_and_flags(self):
        report = c.benchmark(40, 8, 5)
        for mode, m in report["modes"].items():
            with self.subTest(mode=mode):
                self.assertEqual(m["total_bytes"], m["compressed_bytes"]+m["anchor_bytes"])
        self.assertTrue(report["repack_7_to_30_verified"])
        self.assertTrue(report["original_7_retained"])
        self.assertEqual(report["both_archives_bytes"],
                         report["modes"]["checkpoint7"]["compressed_bytes"] +
                         report["modes"]["checkpoint30"]["compressed_bytes"] +
                         report["modes"]["checkpoint7"]["anchor_bytes"])
        self.assertFalse(report["actual_storage_verified"])
        self.assertFalse(report["production_authorized"])


if __name__ == "__main__":
    unittest.main()
