from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import lantmateriet_group1_dry_run as group1


class Group1ManifestTests(unittest.TestCase):
    def write_manifest(self, rows):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "groups.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=["group", "planned_calendar_day", "municipality_code", "zip_size_bytes"],
            )
            writer.writeheader()
            writer.writerows(rows)
        return path

    def rows(self):
        return [
            {
                "group": "1",
                "planned_calendar_day": "1",
                "municipality_code": f"{code:04d}",
                "zip_size_bytes": "1000",
            }
            for code in range(191, 201)
        ]

    def test_reads_exact_ten_group_one_codes(self):
        codes = group1.load_group_codes(self.write_manifest(self.rows()))
        self.assertEqual(len(codes), 10)
        self.assertEqual(codes[0], "0191")
        self.assertEqual(codes[-1], "0200")


    def test_group_manifest_entries_preserve_expected_zip_sizes(self):
        entries = group1.load_group_manifest(self.write_manifest(self.rows()))
        self.assertEqual(len(entries), 10)
        self.assertEqual(entries[0], {"municipality_code": "0191", "zip_size_bytes": 1000})
\n    def test_rejects_incomplete_group(self):
        with self.assertRaisesRegex(ValueError, "exactly 10"):
            group1.load_group_codes(self.write_manifest(self.rows()[:-1]))

    def test_rejects_duplicate_codes(self):
        rows = self.rows()
        rows[-1]["municipality_code"] = rows[0]["municipality_code"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            group1.load_group_codes(self.write_manifest(rows))

    def test_rejects_calendar_day_mismatch(self):
        rows = self.rows()
        rows[0]["planned_calendar_day"] = "2"
        with self.assertRaisesRegex(ValueError, "calendar day"):
            group1.load_group_codes(self.write_manifest(rows))

    def test_rejects_non_positive_zip_size(self):
        rows = self.rows()
        rows[0]["zip_size_bytes"] = "0"
        with self.assertRaisesRegex(ValueError, "positive"):
            group1.load_group_codes(self.write_manifest(rows))

    def test_default_command_does_not_start_network_or_download(self):
        with patch.object(group1, "run_group1_dry_run") as run, patch("builtins.print"):
            self.assertEqual(group1.main([]), 0)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
