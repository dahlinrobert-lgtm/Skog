"""Synthetic archive and single-pointer interruption regression."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.samrad_snapshot_state import create_archive, load_state, publish_complete, record_attempt
from scripts.samrad_completeness import COUNTS, LAYERS


def snapshot(stamp="2026-12-30T12:00:01Z", scope="synthetic"):
    scope_obj = {"fixture": scope}
    scope_hash = hashlib.sha256(json.dumps(scope_obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    counts = dict.fromkeys(COUNTS, 0)
    return {"schema_version": 1, "source_id":"skogsstyrelsen.samrad", "status":"success",
            "checked_at":stamp, "scope_hash":scope_hash, "scope":scope_obj,
            "layers":{n:{"status":"success","features":[],"records_fetched":0,
                         **{k:v for k,v in counts.items() if k != "records_fetched_in_envelope"}}
                      for n in LAYERS},
            "counts":{n:dict(counts) for n in LAYERS}}


class SnapshotStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = self.root / "state.json"
        self.archives = self.root / "archive"

    def baseline(self):
        attempt = "2026-12-30T12:00:00Z"
        record_attempt(self.state, attempt, "started")
        return publish_complete(self.state, self.archives, attempt, snapshot())

    def test_create_only_idempotent(self):
        path = self.archives / "a.gz"
        a = snapshot()
        self.assertEqual(create_archive(path,a),len(path.read_bytes()))
        old = path.read_bytes()
        self.assertEqual(create_archive(path,a),len(old))
        self.assertEqual(path.read_bytes(),old)
        self.assertEqual(list(self.archives.iterdir()),[path])

    def test_collision_never_overwrites(self):
        path=self.archives/"a.gz"
        create_archive(path,snapshot())
        old=path.read_bytes()
        with self.assertRaises(FileExistsError):
            create_archive(path,snapshot(scope="another"))
        self.assertEqual(path.read_bytes(),old)

    def test_unknown_initial_state(self):
        s=load_state(self.state)
        self.assertIsNone(s["last_attempt"])
        self.assertIsNone(s["last_success"])
        self.assertIsNone(s["last_complete_archive"])

    def test_first_complete_receipt(self):
        s=self.baseline()
        a=s["last_complete_archive"]
        self.assertEqual(s["last_attempt"]["status"],"success")
        self.assertEqual(s["last_success"]["checked_at"],snapshot()["checked_at"])
        self.assertEqual(a["sha256"],hashlib.sha256((self.archives/a["name"]).read_bytes()).hexdigest())

    def test_failure_retains_complete_receipt(self):
        old=self.baseline()
        stamp="2026-12-30T13:00:00Z"
        record_attempt(self.state,stamp,"started")
        now=record_attempt(self.state,stamp,"failed")
        self.assertEqual(now["last_success"],old["last_success"])
        self.assertEqual(now["last_complete_archive"],old["last_complete_archive"])
        self.assertEqual(now["last_attempt"]["status"],"failed")

    def test_partial_cannot_advance_pointer(self):
        old=self.baseline()
        stamp="2026-12-30T13:00:00Z"
        record_attempt(self.state,stamp,"started")
        row=snapshot("2026-12-30T13:00:01Z")
        row["status"]="partial"
        with self.assertRaises(ValueError):
            publish_complete(self.state,self.archives,stamp,row)
        now=record_attempt(self.state,stamp,"partial")
        self.assertEqual(now["last_complete_archive"],old["last_complete_archive"])
        self.assertEqual(len(list(self.archives.iterdir())),1)

    def test_crash_after_archive_before_commit_and_replay(self):
        old=self.baseline()
        stamp="2026-12-30T13:00:00Z"
        record_attempt(self.state,stamp,"started")
        row=snapshot("2026-12-30T13:00:01Z")
        before=self.state.read_bytes()
        def crash():
            raise RuntimeError("synthetic crash")
        with self.assertRaises(RuntimeError):
            publish_complete(self.state,self.archives,stamp,row,before_commit=crash)
        self.assertEqual(self.state.read_bytes(),before)
        self.assertEqual(load_state(self.state)["last_complete_archive"],old["last_complete_archive"])
        self.assertEqual(len(list(self.archives.iterdir())),2)
        recovered=publish_complete(self.state,self.archives,stamp,row)
        self.assertEqual(recovered["last_attempt"]["status"],"success")
        self.assertEqual(len(list(self.archives.iterdir())),2)

    def test_no_attempt_no_publish(self):
        with self.assertRaises(ValueError):
            publish_complete(self.state,self.archives,"2026-12-30T12:00:00Z",snapshot())
        self.assertFalse(self.archives.exists())

    def test_scope_and_stale_refused(self):
        self.baseline()
        stamp="2026-12-30T13:00:00Z"
        record_attempt(self.state,stamp,"started")
        for row in (snapshot(),snapshot("2026-12-30T13:00:01Z","new-scope")):
            with self.assertRaises(ValueError):
                publish_complete(self.state,self.archives,stamp,row)
        self.assertEqual(len(list(self.archives.iterdir())),1)
        with self.assertRaises(ValueError):
            record_attempt(self.state,"2026-12-30T12:00:00Z","started")

    def test_terminal_attempt_refuses_restart(self):
        stamp="2026-12-30T12:00:00Z"
        record_attempt(self.state,stamp,"started")
        record_attempt(self.state,stamp,"failed")
        with self.assertRaises(ValueError):
            record_attempt(self.state,stamp,"started")

    def test_corrupt_state_not_reset(self):
        self.state.write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            record_attempt(self.state,"2026-12-30T12:00:00Z","started")
        self.assertEqual(self.state.read_bytes(),b"corrupt")


if __name__=="__main__":
    unittest.main()
