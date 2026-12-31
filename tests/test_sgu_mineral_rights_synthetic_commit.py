import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from scripts import sgu_mineral_rights_synthetic_commit as s

MODE = "checkpoint7"


def pins(attempts):
    return tuple(s.c.sha(x) for x in attempts)


def fill(path, mode, attempts):
    head = s.GENESIS
    for i, raw in enumerate(attempts):
        head = s.append(path, mode, pins(attempts[:i]), head, raw, s.c.sha(raw))["head"]
    return head


class CommitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=s.PREFIX)
        self.addCleanup(self.temp.cleanup)
        self.path = s.create(self.temp.name, MODE)
        self.attempts = s.c.generated(20, 20, 5)

    def test_create_only_and_empty(self):
        self.assertEqual(s.audit(self.path, MODE, (), s.GENESIS)["restored"], ())
        with self.assertRaises(FileExistsError):
            s.create(self.temp.name, MODE)

    def test_complete_history_checkpoint_and_held_pointer(self):
        head = fill(self.path, MODE, self.attempts)
        state = s.audit(self.path, MODE, pins(self.attempts), head)
        self.assertEqual(state["restored"], self.attempts)
        self.assertEqual(state["latest"], self.attempts[-1])
        self.assertLess(state["accepted_count"], len(self.attempts))
        with sqlite3.connect(self.path) as db:
            frames = db.execute("SELECT frame FROM attempts ORDER BY seq").fetchall()
        kinds = [s.c._decode(s.c._unzip(row[0]))["kind"] for row in frames]
        self.assertIn("hold", kinds)
        self.assertIn("replay", kinds)
        self.assertGreater(kinds.count("checkpoint"), 1)

    def test_hold_before_baseline_and_after(self):
        partial = s.d._raw(s.c._decode(self.attempts[0]) | {"complete": False})
        a = s.append(self.path, MODE, (), s.GENESIS, partial, s.c.sha(partial))
        self.assertEqual(a["result"], "HOLD")
        self.assertIsNone(s.audit(self.path, MODE, pins((partial,)), a["head"])["latest"])
        b = s.append(self.path, MODE, pins((partial,)), a["head"], self.attempts[0], s.c.sha(self.attempts[0]))
        self.assertEqual(b["result"], "BASELINE")
        history = (partial, self.attempts[0])
        later = s.d._raw(s.c._decode(self.attempts[1]) | {"complete": False})
        c = s.append(self.path, MODE, pins(history), b["head"], later, s.c.sha(later))
        self.assertEqual(c["result"], "HOLD")
        st = s.audit(self.path, MODE, pins(history+(later,)), c["head"])
        self.assertEqual(st["accepted_index"], 1)
        self.assertEqual(st["latest"], self.attempts[0])

    def test_last_transaction_exact_retry(self):
        a = self.attempts[0]
        first = s.append(self.path, MODE, (), s.GENESIS, a, s.c.sha(a))
        retry = s.append(self.path, MODE, (), s.GENESIS, a, s.c.sha(a))
        self.assertEqual(retry["result"], "COMMIT_REPLAY")
        self.assertEqual(first["head"], retry["head"])
        self.assertEqual(retry["revision"], 1)

    def test_stale_conflicting_writer_and_bad_pin(self):
        a, b = self.attempts[:2]
        head = fill(self.path, MODE, (a,))
        for label, kwargs in (
            ("stale", ((), s.GENESIS, b, s.c.sha(b))),
            ("wrong_head", (pins((a,)), s.GENESIS, b, s.c.sha(b))),
            ("wrong_pin", (pins((a,)), head, b, "0"*64))):
            with self.subTest(case=label), self.assertRaises(ValueError):
                s.append(self.path, MODE, *kwargs)
        self.assertEqual(s.audit(self.path, MODE, pins((a,)), head)["latest"], a)

    def test_deleted_prefix_or_wrong_pointer_fails(self):
        head = fill(self.path, MODE, self.attempts[:2])
        with self.assertRaises(ValueError):
            s.audit(self.path, MODE, pins(self.attempts[:1]), head)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE meta SET accepted_index=0 WHERE id=1")
        with self.assertRaises(ValueError):
            s.audit(self.path, MODE, pins(self.attempts[:2]), head)

    def test_tampered_frame_and_chain_detected(self):
        head = fill(self.path, MODE, self.attempts[:2])
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE attempts SET frame=? WHERE seq=0", (b"tamper",))
        with self.assertRaises(ValueError):
            s.audit(self.path, MODE, pins(self.attempts[:2]), head)

    def test_exception_rolls_back_frame_and_pointer(self):
        a, b = self.attempts[:2]
        head = fill(self.path, MODE, (a,))
        def fail(stage):
            if stage == "before_commit":
                raise OSError("synthetic write failure")
        with self.assertRaises(OSError):
            s._append(self.path, MODE, pins((a,)), head, b, s.c.sha(b), fail)
        self.assertEqual(s.audit(self.path, MODE, pins((a,)), head)["latest"], a)

    def test_actual_process_exit_and_retry(self):
        # Day 7 is the next checkpoint after seven admitted observations (one replay).
        child = """import os,sys
from scripts import sgu_mineral_rights_synthetic_commit as s
a=s.c.generated(20,20,5); i=int(sys.argv[2]); raw=a[i]
if sys.argv[5]=='hold':
    raw=s.d._raw(s.c._decode(raw)|{'complete':False})
s._append(sys.argv[1], 'checkpoint7', tuple(s.c.sha(x) for x in a[:i]), sys.argv[3],
    raw, s.c.sha(raw), lambda phase: os._exit(73) if phase==sys.argv[4] else None)
"""
        for stage, disposition in (("after_frame", "accepted"), ("before_commit", "accepted"),
                                   ("after_commit", "accepted"), ("before_commit", "hold"),
                                   ("after_commit", "hold")):
            with self.subTest(stage=stage, disposition=disposition), tempfile.TemporaryDirectory(prefix=s.PREFIX) as tmp:
                path = s.create(tmp, MODE)
                i = 8
                before = self.attempts[:i]
                head = fill(path, MODE, before)
                raw = self.attempts[i]
                if disposition == "hold":
                    raw = s.d._raw(s.c._decode(raw) | {"complete": False})
                proc = subprocess.run([sys.executable, "-B", "-c", child, str(path), str(i), head,
                                       stage, disposition], capture_output=True, timeout=15)
                self.assertEqual(proc.returncode, 73)
                if stage != "after_commit":
                    self.assertEqual(s.audit(path, MODE, pins(before), head)["restored"], before)
                else:
                    self.assertEqual(s.audit(path, MODE, pins(before+(raw,)))["restored"], before+(raw,))
                retry = s.append(path, MODE, pins(before), head, raw, s.c.sha(raw))
                self.assertEqual(retry["result"], "COMMIT_REPLAY" if stage=="after_commit"
                                 else ("HOLD" if disposition=="hold" else "DELTA"))
                state = s.audit(path, MODE, pins(before+(raw,)), retry["head"])
                self.assertEqual(state["restored"], before+(raw,))
                self.assertEqual(state["latest"], before[-1] if disposition=="hold" else raw)

    def test_modes_are_bound(self):
        with self.assertRaises(ValueError):
            s.audit(self.path, "checkpoint30", ())
        with tempfile.TemporaryDirectory(prefix=s.PREFIX) as tmp:
            path = s.create(tmp, "checkpoint30")
            head = fill(path, "checkpoint30", self.attempts[:3])
            self.assertEqual(s.audit(path, "checkpoint30", pins(self.attempts[:3]), head)["restored"],
                             self.attempts[:3])


if __name__ == "__main__":
    unittest.main()
