import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.audit_national_archive import audit_archive
from scripts.monitor_national import canonical_hash, create_delta, write_gzip_json


def feature(oid, status="A", x=0):
    return {
        "type": "Feature",
        "id": str(oid),
        "properties": {"OBJECTID": oid, "status": status},
        "geometry": {"type": "Point", "coordinates": [x, 63.7]},
    }


def snapshot(checked_at, features):
    return {
        "checked_at": checked_at,
        "scope": "Sweden",
        "cutting_notifications": {"status": "ok", "count": len(features), "features": features},
    }


def archive_root(tmp):
    data = Path(tmp) / "data" / "national"
    (data / "snapshots").mkdir(parents=True)
    return data


def write_manifest(data, archive_name):
    refs = {}
    for role, path in (
        ("latest_complete_state", data / "latest.json.gz"),
        ("archive_snapshot", data / "snapshots" / archive_name),
    ):
        refs[role] = {
            "path": path.relative_to(data.parents[1]).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    (data / "latest-manifest.json").write_text(
        json.dumps({"status": "complete", **refs}), encoding="utf-8"
    )


def write_reconstructed_manifest(data, archive_name, state):
    archive_path = data / "snapshots" / archive_name
    manifest = {
        "schema_version": 2,
        "status": "complete",
        "archive_snapshot": {
            "path": archive_path.relative_to(data.parents[1]).as_posix(),
            "bytes": archive_path.stat().st_size,
            "sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        },
        "latest_complete_state": {
            "storage": "reconstructed_from_archive_chain",
            "head_snapshot": archive_path.relative_to(data.parents[1]).as_posix(),
            "records": len(state["cutting_notifications"]["features"]),
            "canonical_sha256": canonical_hash(state),
        },
    }
    (data / "latest-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


class NationalArchiveAuditTests(unittest.TestCase):
    def test_full_and_delta_chain_matches_latest_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            first_name = "20260101T050000Z.json.gz"
            second_name = "20260102T050000Z.json.gz"
            first = snapshot("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B"), feature(3)])
            write_gzip_json(data / "snapshots" / first_name, first)
            write_gzip_json(data / "snapshots" / second_name, create_delta(first, second, first_name))
            write_gzip_json(data / "latest.json.gz", second)
            write_manifest(data, second_name)

            report = audit_archive(data)

            self.assertEqual(report["status"], "ok")
            self.assertEqual(report["manifest_integrity"]["status"], "ok")
            self.assertEqual(len(report["manifest_integrity"]["checks"]), 2)
            self.assertTrue(report["latest_matches_last_dated_snapshot"])
            self.assertEqual(report["feature_count_latest"], 2)

    def test_reconstructed_latest_state_needs_no_duplicate_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            first_name = "20260101T050000Z.json.gz"
            second_name = "20260102T050000Z.json.gz"
            first = snapshot("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B"), feature(3)])
            write_gzip_json(data / "snapshots" / first_name, first)
            write_gzip_json(data / "snapshots" / second_name, create_delta(first, second, first_name))
            # The old schema-v1 payload may remain during migration; schema v2
            # must ignore it and validate the reconstructed archive head instead.
            write_gzip_json(data / "latest.json.gz", first)
            write_reconstructed_manifest(data, second_name, second)

            self.assertTrue((data / "latest.json.gz").exists())
            report = audit_archive(data)

            self.assertEqual(report["status"], "ok")
            self.assertEqual(report["manifest_integrity"]["status"], "ok")
            self.assertEqual(len(report["manifest_integrity"]["checks"]), 1)
            self.assertTrue(report["latest_matches_last_dated_snapshot"])
            self.assertEqual(report["feature_count_latest"], 2)
            self.assertEqual(report["latest_compressed_bytes"], 0)
            self.assertEqual(report["latest_state_sha256"], canonical_hash(second))

    def test_missing_delta_parent_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            delta = create_delta(full, snapshot("2026-01-02T05:00:00Z", [feature(2)]), "missing-base.json.gz")
            delta_name = "20260102T050000Z.json.gz"
            write_gzip_json(data / "snapshots" / delta_name, delta)
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, delta_name)

            report = audit_archive(data)

            self.assertEqual(report["status"], "failed")
            self.assertTrue(any("missing or invalid base_snapshot" in item for item in report["errors"]))

    def test_corrupt_snapshot_is_reported_not_skipped_silently(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            snapshot_name = "20260101T050000Z.json.gz"
            (data / "snapshots" / snapshot_name).write_bytes(b"not-gzip")
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, snapshot_name)

            report = audit_archive(data)

            self.assertEqual(report["status"], "failed")
            self.assertTrue(any("unreadable gzip/JSON" in item for item in report["errors"]))

    def test_manifest_detects_wrong_size_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            name = "20260101T050000Z.json.gz"
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "snapshots" / name, full)
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, name)
            with (data / "latest.json.gz").open("ab") as stream:
                stream.write(b"tamper")

            report = audit_archive(data)

            self.assertEqual(report["manifest_integrity"]["status"], "failed")
            self.assertTrue(any("byte count mismatch" in item for item in report["errors"]))
            self.assertTrue(any("SHA-256 mismatch" in item for item in report["errors"]))

    def test_manifest_missing_reference_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            name = "20260101T050000Z.json.gz"
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "snapshots" / name, full)
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, name)
            manifest_path = data / "latest-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["archive_snapshot"]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            report = audit_archive(data)

            self.assertEqual(report["manifest_integrity"]["status"], "failed")
            self.assertTrue(any("missing or invalid archive_snapshot" in item for item in report["errors"]))

    def test_manifest_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            name = "20260101T050000Z.json.gz"
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "snapshots" / name, full)
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, name)
            manifest_path = data / "latest-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["archive_snapshot"]["path"] = "data/national/../../outside.gz"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            report = audit_archive(data)

            self.assertEqual(report["manifest_integrity"]["status"], "failed")
            self.assertTrue(any("unsafe archive_snapshot.path" in item for item in report["errors"]))

    def test_manifest_rejects_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            name = "20260101T050000Z.json.gz"
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "snapshots" / name, full)
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, name)
            outside = Path(tmp) / "outside.gz"
            outside.write_bytes(b"outside")
            link = data / "snapshots" / "outside.json.gz"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not supported in this environment")
            manifest_path = data / "latest-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["archive_snapshot"]["path"] = "data/national/snapshots/outside.json.gz"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            report = audit_archive(data)

            self.assertEqual(report["manifest_integrity"]["status"], "failed")
            self.assertTrue(any("outside data/national" in item for item in report["errors"]))

    def test_manifest_requires_exact_latest_state_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            name = "20260101T050000Z.json.gz"
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "snapshots" / name, full)
            write_gzip_json(data / "latest.json.gz", full)
            write_manifest(data, name)
            manifest_path = data / "latest-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["latest_complete_state"]["path"] = f"data/national/snapshots/{name}"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            report = audit_archive(data)

            self.assertEqual(report["manifest_integrity"]["status"], "failed")
            self.assertTrue(any("must reference data/national/latest.json.gz" in item for item in report["errors"]))

    def test_manifest_archive_reference_must_be_latest_dated_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = archive_root(tmp)
            first_name = "20260101T050000Z.json.gz"
            second_name = "20260102T050000Z.json.gz"
            first = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1), feature(2)])
            write_gzip_json(data / "snapshots" / first_name, first)
            write_gzip_json(data / "snapshots" / second_name, second)
            write_gzip_json(data / "latest.json.gz", second)
            write_manifest(data, first_name)

            report = audit_archive(data)

            self.assertEqual(report["manifest_integrity"]["status"], "failed")
            self.assertEqual(report["status"], "failed")
            self.assertTrue(any("does not reference the latest dated archive snapshot" in item for item in report["manifest_integrity"]["errors"]))


if __name__ == "__main__":
    unittest.main()
