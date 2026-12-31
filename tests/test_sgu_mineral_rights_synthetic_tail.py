"""Generated-only checkpoint-tail and separate prefix audit regression."""
from contextlib import closing
import tempfile
import unittest

from scripts import sgu_mineral_rights_synthetic_tail as t

s, c, d = t.s, t.c, t.d


class TestSyntheticTail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.attempts = c.generated(20, 20, 40)
        cls.pins = tuple(map(c.sha, cls.attempts))

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix=s.PREFIX)
        self.addCleanup(self.folder.cleanup)
        self.mode = "checkpoint7"
        self.path = s.create(self.folder.name, self.mode)
        self.head = s.GENESIS
        for i, current in enumerate(self.attempts):
            self.head = s.append(self.path, self.mode, self.pins[:i],
                                 self.head, current, self.pins[i])["head"]

    def manifest(self, target=None):
        target = len(self.pins)-1 if target is None else target
        raw = t.prepare_manifest(self.path, self.mode, self.pins, self.head, target)
        return raw, c.sha(raw)

    def restore(self, raw, pin):
        return t.restore_tail(self.path, self.mode, self.pins, raw, pin)

    def mutate(self, statement, params=()):
        with closing(s._connect(self.path)) as db:
            db.execute(statement, params)

    def test_exact_latest_and_tail_smaller(self):
        raw, pin = self.manifest()
        result = self.restore(raw, pin)
        full = s.audit(self.path, self.mode, self.pins, self.head)
        self.assertEqual(full["restored"], self.attempts)
        self.assertEqual(result["latest"], full["latest"])
        self.assertEqual(result["target_attempt"], self.attempts[-1])
        self.assertEqual(result["accepted_count"], full["accepted_count"])
        self.assertLess(result["frames_read"], len(self.pins))
        self.assertFalse(result["full_prefix_verified"])
        self.assertFalse(result["current_pointer_verified"])

    def test_historical_target_including_hold_and_replay(self):
        for target in (0, 6, 16, 17):
            with self.subTest(target=target):
                raw, pin = self.manifest(target)
                result = self.restore(raw, pin)
                self.assertEqual(result["target_attempt"], self.attempts[target])
                self.assertEqual(result["latest"], self.attempts[result["accepted_index"]])
                if target == 6:
                    self.assertEqual(result["accepted_index"], 5)
                if target == 16:
                    self.assertLess(result["accepted_index"], target)

    def test_missing_prefix_must_not_claim_full_audit(self):
        raw, pin = self.manifest()
        start = c._decode(raw)["checkpoint"]
        self.assertGreater(start, 0)
        self.mutate("DELETE FROM attempts WHERE seq < ?", (start,))
        self.assertEqual(self.restore(raw, pin)["target_attempt"], self.attempts[-1])
        with self.assertRaises(ValueError):
            s.audit(self.path, self.mode, self.pins, self.head)
        with self.assertRaises(ValueError):
            self.manifest()

    def test_corrupted_prefix_distinguishes_full_audit(self):
        raw, pin = self.manifest()
        self.mutate("UPDATE attempts SET frame=? WHERE seq=0", (b"bad",))
        self.assertFalse(self.restore(raw, pin)["full_prefix_verified"])
        with self.assertRaises(ValueError):
            s.audit(self.path, self.mode, self.pins, self.head)

    def test_corrupt_tail_and_missing_checkpoint_fail(self):
        raw, pin = self.manifest()
        cp = c._decode(raw)["checkpoint"]
        self.mutate("UPDATE attempts SET frame=? WHERE seq=?", (b"bad", len(self.pins)-1))
        with self.assertRaises(ValueError):
            self.restore(raw, pin)
        self.mutate("DELETE FROM attempts WHERE seq=?", (cp,))
        with self.assertRaises(ValueError):
            self.restore(raw, pin)

    def test_bad_manifest_or_wrong_pin_scope(self):
        raw, pin = self.manifest()
        with self.assertRaises(ValueError):
            self.restore(raw, "0"*64)
        m = c._decode(raw)
        m["target_head"] = "0"*64
        edited = d._raw(m)
        with self.assertRaises(ValueError):
            self.restore(edited, c.sha(edited))
        with self.assertRaises(ValueError):
            t.restore_tail(self.path, self.mode, self.pins[:-1]+("0"*64,), raw, pin)
        m["checkpoint"] = True
        edited = d._raw(m)
        with self.assertRaises(ValueError):
            self.restore(edited, c.sha(edited))

    def test_wrong_head_refuses_manifest(self):
        with self.assertRaises(ValueError):
            t.prepare_manifest(self.path, self.mode, self.pins, "0"*64, 0)

    def test_pointer_drift_not_part_of_tail_claim(self):
        raw, pin = self.manifest()
        self.mutate("UPDATE meta SET head=?", ("0"*64,))
        self.assertFalse(self.restore(raw, pin)["current_pointer_verified"])
        with self.assertRaises(ValueError):
            s.audit(self.path, self.mode, self.pins, self.head)


if __name__ == "__main__":
    unittest.main()
