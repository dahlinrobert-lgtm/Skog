import hashlib
import pathlib
import tempfile
import unittest
from contextlib import contextmanager
from unittest.mock import patch

import authenticode_windows_fixture as f
from test_authenticode_file_evidence import Reader


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.data = f.fixture()
        self.want = hashlib.sha256(self.data).hexdigest()
        self.path = pathlib.Path("synthetic-pe.bin")
        self.report = f.hold_report()
        self.calls = []
        self.retained = False

    @contextmanager
    def reader(self, path):
        self.retained = True
        try:
            yield Reader(self.data)
        finally:
            self.retained = False

    def observe(self, path, **kwargs):
        self.assertEqual(kwargs["expected_sha256"], self.want)
        self.assertEqual(kwargs["expected_bytes"], len(self.data))
        return dict(self.report, file_observed=True, file_sha256=self.want,
                    certificate_table=dict(table_entries=1, nested_signatures="unknown",
                                           catalog_status="unknown"))

    def probe(self, path, access):
        self.calls.append((self.retained, access))
        return 32 if self.retained else 0

    def exercise(self, probe=None, observe=None):
        f.exercise(self.path, self.data, self.report, reader=self.reader,
                   observe=observe or self.observe, probe=probe or self.probe)

    def test_exact_access_sequence(self):
        self.exercise()
        self.assertEqual(self.calls, [(True, 0x40000000), (True, 0x10000),
                                      (False, 0x40000000), (False, 0x10000)])
        self.assertTrue(all(self.report["checks"].values()))
        self.assertFalse(self.retained)
        self.assertFalse(self.report["fixture_complete"])

    def test_unexpected_access_allowed_stops(self):
        with self.assertRaisesRegex(f.m.Hold, "share_denial"):
            self.exercise(probe=lambda *args: 0)
        self.assertFalse(self.retained)

    def test_wrong_error_not_share_denial(self):
        with self.assertRaisesRegex(f.m.Hold, "share_denial"):
            self.exercise(probe=lambda *args: 5)
        self.assertFalse(self.retained)

    def test_handle_release_failure(self):
        with self.assertRaisesRegex(f.m.Hold, "release_failed"):
            self.exercise(probe=lambda *args: 32)
        self.assertFalse(self.retained)

    def test_unknown_authority_refused(self):
        def invalid(*args, **kwargs):
            return dict(self.observe(*args, **kwargs), signature_verified=True)
        with self.assertRaisesRegex(f.m.Hold, "unexpected_authority"):
            self.exercise(observe=invalid)
        self.assertEqual(self.calls, [])

    def test_bad_observation_refused(self):
        with self.assertRaisesRegex(f.m.Hold, "observation_failed"):
            self.exercise(observe=lambda *a, **k: dict(decision="HOLD", file_observed=False))
        self.assertEqual(self.calls, [])

    def test_confirmation_missing_no_io(self):
        with patch.object(f, "checked_parent", side_effect=AssertionError):
            result = f.run([])
        self.assertEqual(result["reason"], "explicit_confirmation_required")
        self.assertFalse(result["fixture_complete"])

    def test_non_windows_fails_closed(self):
        with patch.object(f.os, "name", "posix"):
            result = f.run([f.CONFIRM])
        self.assertEqual(result["reason"], "windows_required")

    def test_root_collision_never_overwrites(self):
        with tempfile.TemporaryDirectory() as path:
            root = pathlib.Path(path) / f.ROOT_NAME
            root.mkdir()
            marker = root / "synthetic-pe.bin"
            marker.write_bytes(b"keep")
            with patch.object(f, "checked_parent", return_value=root.parent):
                result = f.run([f.CONFIRM])
            self.assertFalse(result["fixture_complete"])
            self.assertEqual(marker.read_bytes(), b"keep")

    def test_cleanup_and_incomplete_reparse(self):
        with tempfile.TemporaryDirectory() as path:
            parent = pathlib.Path(path)
            def links(root, file, data, report):
                report["checks"]["hardlink_rejected"] = True
                report["checks"]["reparse_rejected"] = "not_tested_privilege"
            with patch.object(f, "checked_parent", return_value=parent), \
                 patch.object(f, "directory_identity", return_value=(1, 2)), \
                 patch.object(f, "exercise", side_effect=lambda *a: None), \
                 patch.object(f, "negative_links", side_effect=links), \
                 patch.object(f.m, "inspect", side_effect=self.observe):
                result = f.run([f.CONFIRM])
            self.assertEqual(result["cleanup"], "completed")
            self.assertFalse(result["fixture_complete"])
            self.assertFalse((parent / f.ROOT_NAME).exists())

    def test_failure_retains_owned_fixture_only(self):
        with tempfile.TemporaryDirectory() as path:
            parent = pathlib.Path(path)
            with patch.object(f, "checked_parent", return_value=parent), \
                 patch.object(f, "directory_identity", return_value=(1, 2)), \
                 patch.object(f, "exercise", side_effect=f.m.Hold("share_denial")):
                result = f.run([f.CONFIRM])
            self.assertEqual(result["cleanup"], "retained_on_failure")
            self.assertEqual(result["reason"], "share_denial")
            self.assertEqual((parent / f.ROOT_NAME / "synthetic-pe.bin").read_bytes(), self.data)


if __name__ == "__main__":
    unittest.main()
