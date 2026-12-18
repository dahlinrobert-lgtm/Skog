import hashlib
import multiprocessing as mp
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_retail_one_use_rehearsal as p
from scripts import rewetting_pilot_custody_retail_primary_candidate as c

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
CANDIDATE = SCRIPTS / "rewetting_pilot_custody_retail_primary_candidate.py"
BASELINE = SCRIPTS / "rewetting_pilot_custody_retail_review.py"


def run_fixture(root, queue, start):
    start.wait(5)
    queue.put(p.rehearse(root, candidate=CANDIDATE, baseline=BASELINE))


def claim_then_exit(root):
    p.claim_once(root)
    os._exit(17)


@unittest.skipUnless(os.name == "posix", "POSIX fixture")
class LocalClaimTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)

    def run_fixture(self, root=None, **kw):
        return p.rehearse(self.root if root is None else root,
                          candidate=kw.get("candidate", CANDIDATE),
                          baseline=kw.get("baseline", BASELINE))

    def test_exact_pins_query_and_plan(self):
        self.assertEqual(p.URL, c.URL)
        self.assertEqual(p.CANDIDATE_SHA256, hashlib.sha256(CANDIDATE.read_bytes()).hexdigest())
        self.assertEqual(p.BASELINE_SHA256, hashlib.sha256(BASELINE.read_bytes()).hexdigest())
        self.assertEqual(p.PLAN_SHA256, hashlib.sha256(p.RECORD).hexdigest())

    def test_success_and_sticky_replay_no_network(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            first = self.run_fixture()
            second = self.run_fixture()
        self.assertTrue(first["fixture_handoff"])
        self.assertTrue(all(first[k] is False for k in p.FALSE_FLAGS))
        self.assertFalse(second["fixture_handoff"])
        self.assertEqual(second["reason"], "slot_already_present")
        self.assertEqual((self.root / p.SLOT).read_bytes(), p.RECORD)

    def test_eight_processes_exactly_one_fixture_handoff(self):
        ctx = mp.get_context("fork")
        queue, start = ctx.Queue(), ctx.Event()
        children = [ctx.Process(target=run_fixture, args=(self.root, queue, start)) for _ in range(8)]
        try:
            for child in children:
                child.start()
            start.set()
            outputs = [queue.get(timeout=10) for _ in children]
            for child in children:
                child.join(10)
                self.assertEqual(child.exitcode, 0)
            self.assertEqual(sum(r["fixture_handoff"] for r in outputs), 1)
            self.assertTrue(all(not r["execution_allowed"] for r in outputs))
            self.assertEqual(sum(r.get("reason") == "slot_already_present" for r in outputs), 7)
        finally:
            for child in children:
                if child.is_alive():
                    child.terminate()
                    child.join()
            queue.close()

    def test_process_exit_after_claim_is_sticky(self):
        child = mp.get_context("fork").Process(target=claim_then_exit, args=(self.root,))
        child.start()
        child.join(10)
        if child.is_alive():
            child.terminate()
            child.join()
            self.fail("child deadline")
        self.assertEqual(child.exitcode, 17)
        self.assertEqual(self.run_fixture()["reason"], "slot_already_present")

    def test_bad_candidate_pin_does_not_consume(self):
        bad = self.root / "bad"
        bad.write_bytes(b"x" * p.CANDIDATE_BYTES)
        self.assertEqual(self.run_fixture(candidate=bad)["reason"], "pin_mismatch")
        self.assertFalse((self.root / p.SLOT).exists())

    def test_bad_baseline_pin_does_not_consume(self):
        bad = self.root / "bad"
        bad.write_bytes(b"x" * p.BASELINE_BYTES)
        self.assertEqual(self.run_fixture(baseline=bad)["reason"], "pin_mismatch")
        self.assertFalse((self.root / p.SLOT).exists())

    def test_root_symlink_or_group_access_rejected(self):
        d = self.root / "child"
        d.mkdir(mode=0o700)
        link = self.root / "link"
        link.symlink_to(d)
        self.assertFalse(self.run_fixture(root=link)["fixture_handoff"])
        d.chmod(0o750)
        self.assertEqual(self.run_fixture(root=d)["reason"], "private_root_required")
        self.assertFalse((d / p.SLOT).exists())

    def test_existing_empty_or_corrupt_marker_blocks(self):
        marker = self.root / p.SLOT
        for data in (b"", b"corrupt"):
            marker.write_bytes(data)
            self.assertEqual(self.run_fixture()["reason"], "slot_already_present")
            self.assertEqual(marker.read_bytes(), data)

    def test_existing_marker_symlink_not_followed(self):
        target = self.root / "target"
        target.write_bytes(b"untouched")
        (self.root / p.SLOT).symlink_to(target)
        self.assertFalse(self.run_fixture()["fixture_handoff"])
        self.assertEqual(target.read_bytes(), b"untouched")

    def test_fsync_failure_sticky(self):
        with patch.object(p.os, "fsync", side_effect=OSError("fixture failure")):
            first = self.run_fixture()
        self.assertEqual(first["reason"], "local_io_unknown")
        self.assertFalse(first["fixture_handoff"])
        self.assertEqual(self.run_fixture()["reason"], "slot_already_present")

    def test_directory_fsync_failure_sticky(self):
        with patch.object(p.os, "fsync", side_effect=[None, OSError("directory failure")]):
            first = self.run_fixture()
        self.assertFalse(first["fixture_handoff"])
        self.assertEqual(self.run_fixture()["reason"], "slot_already_present")

    def test_short_write_sticky(self):
        with patch.object(p.os, "write", return_value=0):
            first = self.run_fixture()
        self.assertEqual(first["reason"], "claim_write_incomplete")
        self.assertFalse(first["fixture_handoff"])
        self.assertEqual(self.run_fixture()["reason"], "slot_already_present")

    def test_recreated_root_negative_control(self):
        first = self.run_fixture()
        other = self.root / "other"
        other.mkdir(mode=0o700)
        second = self.run_fixture(root=other)
        self.assertTrue(first["fixture_handoff"] and second["fixture_handoff"])
        self.assertFalse(second["independent_custody_verified"])
