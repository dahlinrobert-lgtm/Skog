import tempfile
import unittest
from pathlib import Path

from scripts.audit_national_archive import audit_archive
from scripts.monitor_national import create_delta, write_gzip_json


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


class NationalArchiveAuditTests(unittest.TestCase):
    def test_full_and_delta_chain_matches_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            snaps = data / "snapshots"
            snaps.mkdir()
            first_name = "20260101T050000Z.json.gz"
            second_name = "20260102T050000Z.json.gz"
            first = snapshot("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B"), feature(3)])
            write_gzip_json(snaps / first_name, first)
            write_gzip_json(snaps / second_name, create_delta(first, second, first_name))
            write_gzip_json(data / "latest.json.gz", second)

            report = audit_archive(data)

            self.assertEqual(report["status"], "ok")
            self.assertEqual(report["full_snapshot_count"], 1)
            self.assertEqual(report["delta_snapshot_count"], 1)
            self.assertTrue(report["latest_matches_last_dated_snapshot"])
            self.assertEqual(report["feature_count_latest"], 2)

    def test_missing_delta_parent_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            snaps = data / "snapshots"
            snaps.mkdir()
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            delta = create_delta(full, snapshot("2026-01-02T05:00:00Z", [feature(2)]), "missing-base.json.gz")
            write_gzip_json(snaps / "20260102T050000Z.json.gz", delta)
            write_gzip_json(data / "latest.json.gz", full)

            report = audit_archive(data)

            self.assertEqual(report["status"], "failed")
            self.assertTrue(any("missing or invalid base_snapshot" in item for item in report["errors"]))

    def test_corrupt_snapshot_is_reported_not_skipped_silently(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            snaps = data / "snapshots"
            snaps.mkdir()
            (snaps / "20260101T050000Z.json.gz").write_bytes(b"not-gzip")
            full = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(data / "latest.json.gz", full)

            report = audit_archive(data)

            self.assertEqual(report["status"], "failed")
            self.assertTrue(any("unreadable gzip/JSON" in item for item in report["errors"]))


if __name__ == "__main__":
    unittest.main()
