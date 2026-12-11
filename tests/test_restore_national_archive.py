import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.restore_national_archive import restore_state, write_export
from scripts.monitor_national import canonical_hash


class NationalArchiveOfflineRestoreTests(unittest.TestCase):
    def fixture(self, root: Path):
        (root / "snapshots").mkdir(parents=True)
        state = {"checked_at": "2026-12-02T18:07:27Z",
                 "cutting_notifications": {"count": 2, "features": [{"id": "1"}, {"id": "2"}]}}
        manifest = {
            "status": "complete",
            "scope": {"type": "national"},
            "snapshot_id": "20261202T180727Z",
            "captured_at_utc": "2026-12-02T18:07:27Z",
            "archive_snapshot": {"path": "data/national/snapshots/head.json.gz"},
            "latest_complete_state": {
                "storage": "reconstructed_from_archive_chain",
                "head_snapshot": "data/national/snapshots/head.json.gz",
                "records": 2,
                "canonical_sha256": canonical_hash(state),
            },
        }
        (root / "latest-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return state

    def patched(self, state, *, status="ok", digest=None, count=2):
        digest = digest or canonical_hash(state)
        return (
            patch("scripts.restore_national_archive.audit_archive", return_value={
                "status": status, "latest_state_sha256": digest,
                "feature_count_latest": count, "snapshot_file_count": 5,
                "full_snapshot_count": 2, "delta_snapshot_count": 3,
            }),
            patch("scripts.restore_national_archive.read_archive_rows",
                  return_value=[("head.json.gz", state)]),
        )

    def test_direct_cli_execution_resolves_repository_package_imports(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "national"
            root.mkdir(parents=True)
            output = Path(temp) / "restore.json"
            script = Path(__file__).resolve().parents[1] / "scripts" / "restore_national_archive.py"
            result = subprocess.run(
                [sys.executable, str(script), "--data-dir", str(root), "--output", str(output)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("ModuleNotFoundError", result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "failed_closed")
            self.assertEqual(report["error_type"], "RuntimeError")

    def test_restores_only_audited_manifest_head(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "national"
            root.mkdir(parents=True)
            state = self.fixture(root)
            a, b = self.patched(state)
            with a, b:
                restored, report = restore_state(root)
            self.assertEqual(restored, state)
            self.assertEqual(report["record_count"], 2)
            self.assertEqual(report["network_requests"], 0)
            self.assertFalse(report["source_archive_modified"])

    def test_rejects_failed_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "national"
            root.mkdir(parents=True)
            state = self.fixture(root)
            a, b = self.patched(state, status="failed")
            with a, b, self.assertRaises(RuntimeError):
                restore_state(root)

    def test_rejects_manifest_head_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "national"
            root.mkdir(parents=True)
            state = self.fixture(root)
            manifest_path = root / "latest-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["archive_snapshot"]["path"] = "data/national/snapshots/older.json.gz"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            a, b = self.patched(state)
            with a, b, self.assertRaises(RuntimeError):
                restore_state(root)

    def test_rejects_hash_and_record_count_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "national"
            root.mkdir(parents=True)
            state = self.fixture(root)
            a, b = self.patched(state, digest="wrong")
            with a, b, self.assertRaises(RuntimeError):
                restore_state(root)
            a, b = self.patched(state, count=3)
            with a, b, self.assertRaises(RuntimeError):
                restore_state(root)

    def test_export_must_be_outside_source_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "data" / "national"
            root.mkdir(parents=True)
            state = {"features": []}
            with self.assertRaises(ValueError):
                write_export(state, root / "restore.json", data_dir=root)
            output = Path(temp) / "analysis" / "restore.json"
            write_export(state, output, data_dir=root)
            with self.assertRaises(FileExistsError):
                write_export(state, output, data_dir=root)
            write_export({"features": [1]}, output, data_dir=root, overwrite=True)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {"features": [1]})


if __name__ == "__main__":
    unittest.main()
