"""Disposable D1.2 tests; actual spawned-process interruption."""
import gzip
import json
import multiprocessing
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from scripts import diary_delta_checkpoint_rehearsal as d
from scripts import nature_snapshot_admission_rehearsal as b4


def crash(path, args, phase, pins):
    def hook(point):
        if point == phase:
            os._exit(73)
    d.append(path, args, hook, pins)
    os._exit(74)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = d.create(Path(self.tmp.name), 7)
        self.args = list(d.fixture(16))
        self.pins = [d.sha(b4._pack(*a)) for a in self.args]

    def fill(self, count):
        for i in range(count):
            d.append(self.path, self.args[i], expected_prefix=self.pins[:i])

    def test_quarantine_baseline_no_alarm(self):
        self.fill(1)
        p = d.check(self.path, self.pins[:1])
        self.assertEqual(p["revision"], 0)
        self.assertFalse(p["baseline"])
        d.append(self.path,self.args[1],expected_prefix=self.pins[:1])
        p = d.check(self.path,self.pins[:2])
        self.assertEqual(p["revision"],1)
        self.assertEqual(p["transitions"],[])
        self.assertEqual(len(p["state"]),24)

    def test_checkpoint_projection_and_absence(self):
        self.fill(14)
        p = d.check(self.path, self.pins[:14])
        self.assertEqual(p["revision"],12)
        self.assertIn("synthetic-a-01",p["state"])
        self.assertFalse(any(t[3] == "removed_from_source" for t in p["transitions"]))
        with closing(d.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT seq FROM checkpoint").fetchall(),[(8,)])
            self.assertEqual(db.execute("SELECT count(*) FROM receipt").fetchone()[0],14)

    def test_quarantine_no_change_and_exact_replay(self):
        self.fill(9)
        before = d.check(self.path,self.pins[:9])
        self.assertEqual(d.append(self.path,self.args[9],expected_prefix=self.pins[:9])[0],
                         "QUARANTINE_COVERAGE")
        self.assertEqual(d.check(self.path,self.pins[:10]),before)
        self.assertEqual(d.append(self.path,self.args[9],expected_prefix=self.pins[:10]),
                         ("REPLAY",0))

    def test_bad_page_no_mutation(self):
        self.fill(2)
        intent, obs, plan, pin, pages = self.args[2]
        bad = replace(pages[0], sha256="0"*64)
        with self.assertRaises(ValueError):
            d.append(self.path,(intent,obs,plan,pin,(bad,*pages[1:])),
                     expected_prefix=self.pins[:2])
        d.check(self.path,self.pins[:2])

    def test_conflict_and_stale(self):
        self.fill(2)
        intent,obs,plan,pin,pages = self.args[1]
        with self.assertRaises(ValueError):
            d.append(self.path,(intent,obs,plan,"0"*64,pages))
        with self.assertRaises(ValueError):
            d.append(self.path,self.args[3])
        d.check(self.path,self.pins[:2])

    def test_rehashed_divergent_checkpoint(self):
        self.fill(8)
        with closing(sqlite3.connect(self.path)) as db:
            seq, blob = db.execute("SELECT seq,body FROM checkpoint").fetchone()
            body = json.loads(gzip.decompress(blob))
            body["state"]["synthetic-a-00"] = "synthetic-corrupted"
            content = d.raw(body)
            db.execute("UPDATE checkpoint SET pin=?,body=? WHERE seq=?",
                       (d.sha(content),d.zip_bytes(content),seq))
            db.commit()
        with self.assertRaises(ValueError):
            d.check(self.path,self.pins[:8])

    def test_membership_tampering(self):
        self.fill(2)
        with closing(sqlite3.connect(self.path)) as db:
            blob = db.execute("SELECT membership FROM receipt WHERE seq=2").fetchone()[0]
            m = json.loads(gzip.decompress(blob))
            m["observation"].pop()
            db.execute("UPDATE receipt SET membership=? WHERE seq=2",(d.zip_bytes(d.raw(m)),))
            db.commit()
        with self.assertRaises(ValueError):
            d.check(self.path,self.pins[:2])

    def test_version_tampering(self):
        self.fill(2)
        with closing(sqlite3.connect(self.path)) as db:
            pin = db.execute("SELECT pin FROM version LIMIT 1").fetchone()[0]
            db.execute("UPDATE version SET content=? WHERE pin=?",(b"[]",pin))
            db.commit()
        with self.assertRaises(ValueError):
            d.check(self.path,self.pins[:2])

    def test_external_prefix_anchor(self):
        self.fill(2)
        with self.assertRaises(ValueError):
            d.check(self.path,self.pins[:3])

    def test_create_only_and_distinct_format(self):
        with self.assertRaises(FileExistsError):
            d.create(Path(self.tmp.name),7)
        other = b4.create_fixture(Path(self.tmp.name),d.DIARY)
        with self.assertRaises(ValueError):
            d.connect(other)

    def trial_crash(self, count, phase):
        # Each independent trial has its own disposable store.
        with tempfile.TemporaryDirectory() as tmp:
            path = d.create(Path(tmp),7)
            for i in range(count):
                d.append(path,self.args[i],expected_prefix=self.pins[:i])
            before = d.check(path,self.pins[:count])
            ctx = multiprocessing.get_context("spawn")
            p = ctx.Process(target=crash,args=(path,self.args[count],phase,self.pins[:count]))
            p.start()
            p.join(15)
            if p.is_alive():
                p.terminate()
                p.join(3)
                self.fail("process timeout")
            self.assertEqual(p.exitcode,73)
            if phase == "after_commit":
                d.check(path,self.pins[:count+1])
                self.assertEqual(d.append(path,self.args[count],
                                         expected_prefix=self.pins[:count+1]),("REPLAY",0))
            else:
                self.assertEqual(d.check(path,self.pins[:count]),before)
                d.append(path,self.args[count],expected_prefix=self.pins[:count])
                d.check(path,self.pins[:count+1])

    def test_actual_process_exit_checkpoint_transaction(self):
        for phase in ("after_receipt","after_versions","before_commit","after_commit"):
            with self.subTest(phase=phase):
                self.trial_crash(7,phase)

    def test_actual_process_exit_quarantine_transaction(self):
        for phase in ("before_commit","after_commit"):
            with self.subTest(phase=phase):
                self.trial_crash(9,phase)


if __name__ == "__main__":
    unittest.main()
