"""Offline exact source pin and local process executable identity tests."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import metadata_runtime_seal as seal

HERE = Path(__file__).resolve().parent

@unittest.skipUnless(sys.platform == "linux", "Linux-only candidate")
class SealTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.stage = Path(self.temp.name) / "stage"
        self.stage.mkdir()
        for name, *_ in seal.PINS:
            shutil.copyfile(HERE / name, self.stage / name)

    def assert_hold(self, report):
        self.assertEqual(report["status"], "hold")
        for key in ("immutability_verified", "runtime_trust_verified", "dependency_closure_verified",
                    "hard_deadline_verified", "network_bytes_verified", "transport_verified",
                    "acquisition_authorized", "execution_authorized"):
            self.assertIs(report[key], False)

    def test_exact_source_and_actual_unpinned_local_runtime(self):
        with patch("socket.socket", side_effect=AssertionError), patch("subprocess.Popen", side_effect=AssertionError):
            result = seal.review_seal(self.stage)
        self.assert_hold(result)
        self.assertEqual(result["source_status"], "byte_match")
        self.assertEqual(result["verified_files"], 4)
        self.assertEqual(result["verified_bytes"], sum(p[1] for p in seal.PINS))
        self.assertEqual(result["runtime_status"], "observed_unpinned")
        self.assertEqual(result["reason"], "independent_runtime_pin_required")
        self.assertTrue(seal.valid_runtime_pin(result["runtime_observation"]))

    def test_matching_local_observation_not_authorization(self):
        pin = seal.local_runtime_observation()
        report = seal.review_seal(self.stage, pin)
        self.assert_hold(report)
        self.assertEqual(report["runtime_status"], "byte_match")
        self.assertEqual(report["reason"], "runtime_trust_and_live_gates_pending")

    def test_runtime_pin_mismatch(self):
        pin = seal.local_runtime_observation()
        for key, v in (("sha256", "0"*64), ("bytes", pin["bytes"]-1), ("python_version", "0.0.0")):
            report = seal.review_seal(self.stage, dict(pin, **{key:v}))
            self.assert_hold(report)
            self.assertEqual(report["runtime_status"], "pin_mismatch")

    def test_invalid_pin_before_reads(self):
        with patch.object(seal, "review_sources", side_effect=AssertionError):
            for pin in ({}, {"sha256":"x"}, dict(seal.local_runtime_observation(), bytes=True)):
                self.assertEqual(seal.review_seal(self.stage,pin)["reason"], "invalid_runtime_pin")

    def test_same_size_change(self):
        name = self.stage / seal.PINS[0][0]
        body = name.read_bytes()
        name.write_bytes(bytes([body[0]^1])+body[1:])
        with patch.object(seal, "local_runtime_observation", side_effect=AssertionError):
            result = seal.review_seal(self.stage)
        self.assert_hold(result)
        self.assertEqual(result["reason"], "source_digest")

    def test_missing_extra_and_linked_stage(self):
        extra = self.stage / "extra"
        extra.write_bytes(b"x")
        self.assertEqual(seal.review_seal(self.stage)["reason"], "stage_scope")
        extra.unlink()
        (self.stage / seal.PINS[0][0]).unlink()
        self.assertEqual(seal.review_seal(self.stage)["reason"], "stage_scope")
        link = self.stage.parent / "link"
        link.symlink_to(self.stage, target_is_directory=True)
        self.assertEqual(seal.review_seal(link)["reason"], "source_unreadable")

    def test_source_symlink_hardlink_fifo(self):
        name = self.stage / seal.PINS[0][0]
        outside = self.stage.parent / "copy"
        name.rename(outside)
        name.symlink_to(outside)
        self.assertEqual(seal.review_seal(self.stage)["reason"], "file_type")
        name.unlink()
        os.link(outside,name)
        self.assertEqual(seal.review_seal(self.stage)["reason"], "file_type")
        name.unlink()
        os.mkfifo(name)
        self.assertEqual(seal.review_seal(self.stage)["reason"], "file_type")

    def test_runtime_process_identity_mismatch(self):
        # Actual source passes, but the interpreter path points at a synthetic file.
        not_python = self.stage.parent / "fake"
        not_python.write_bytes(b"fixture")
        with patch.object(sys, "executable", str(not_python)):
            result = seal.review_seal(self.stage)
        self.assert_hold(result)
        self.assertEqual(result["reason"], "runtime_process_identity")
        self.assertIsNone(result["runtime_observation"])

    def test_descriptor_mutation_detected(self):
        name = self.stage / seal.PINS[0][0]
        fd = os.open(name, os.O_RDONLY)
        self.addCleanup(os.close, fd)
        real_read = os.read
        changed = False
        def read_and_change(f, amount):
            nonlocal changed
            data = real_read(f, amount)
            if data and not changed:
                changed = True
                name.write_bytes(b"x" * name.stat().st_size)
            return data
        with patch.object(os, "read", side_effect=read_and_change):
            with self.assertRaisesRegex(seal.SealHold,"file_changed"):
                seal._identity_fd(fd,seal.MAX_SOURCE_BYTES)

    def test_previous_file_changed_during_next_read(self):
        original = seal._identity_fd
        count = 0
        def mutate_after_first(*args, **kwargs):
            nonlocal count
            count += 1
            if count == 2:
                target = self.stage / seal.PINS[0][0]
                target.write_bytes(b"x" * target.stat().st_size)
            return original(*args, **kwargs)
        with patch.object(seal, "_identity_fd", side_effect=mutate_after_first):
            result = seal.review_seal(self.stage)
        self.assert_hold(result)
        self.assertEqual(result["source_status"], "unverified")
        self.assertEqual(result["reason"], "source_changed_after_read")

    def test_runtime_observation_failure_sanitized(self):
        with patch.object(seal, "local_runtime_observation", side_effect=OSError("PRIVATE_FIXTURE")):
            report = seal.review_seal(self.stage)
        self.assert_hold(report)
        self.assertEqual(report["reason"], "runtime_unreadable")
        self.assertNotIn("PRIVATE_FIXTURE",str(report))

if __name__ == "__main__":
    unittest.main()
