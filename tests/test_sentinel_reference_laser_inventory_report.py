import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import sentinel_reference_laser_inventory_report as mod


def report(*paths):
    return {"schema_version": "2.1", "scan_mode": "read-only", "inventory_status": "complete",
            "discovery_complete": True, "file_count": len(paths),
            "files": [{"name": p.split("/")[-1], "relative_path": p} for p in paths]}


class LaserReportTests(unittest.TestCase):
    def test_category_counts_no_paths_or_claims(self):
        result = mod.census(report("private/Trädhöjd/one.tif", "laser/scan_date.json", "Volym/file.zip", "other.txt"))
        self.assertEqual(result["lexical_match_rows"], {"tree_height": 1, "scan_date": 1, "laser_general": 1, "volume": 1})
        self.assertNotIn("private", json.dumps(result))
        self.assertFalse(result["actual_source_presence_verified"])
        self.assertEqual(result["referenced_files_opened"], 0)

    def test_overlapping_categories_and_partial_inventory(self):
        r = report("laser/tradhojd.zip")
        r.update(inventory_status="partial", discovery_complete=False)
        result = mod.census(r)
        self.assertEqual(result["lexical_match_rows"]["tree_height"], 1)
        self.assertEqual(result["lexical_match_rows"]["laser_general"], 1)
        self.assertEqual(result["inventory_status"], "partial")
        self.assertFalse(result["discovery_complete"])

    def test_zero_matches_not_absence(self):
        result = mod.census(report("neutral.bin"))
        self.assertEqual(sum(result["lexical_match_rows"].values()), 0)
        self.assertFalse(result["actual_source_presence_verified"])

    def test_schema_count_and_status_rejected(self):
        for key, value in (("schema_version", "1"), ("file_count", 2), ("file_count", True),
                           ("discovery_complete", 1), ("inventory_status", "unknown")):
            r = report("file")
            r[key] = value
            with self.assertRaises(ValueError):
                mod.census(r)

    def test_malformed_row_rejected(self):
        r = report("file")
        r["files"][0]["relative_path"] = None
        with self.assertRaises(ValueError):
            mod.census(r)

    def test_only_exact_report_opened(self):
        data = json.dumps(report("missing/private/laser/file.tif")).encode()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / mod.NAME
            target.write_bytes(data)
            with patch.object(mod, "SIZE", len(data)):
                self.assertEqual(mod.review(target)["lexical_match_rows"]["laser_general"], 1)
            with self.assertRaises(ValueError):
                mod.review(target)
            with self.assertRaises(ValueError):
                mod.review(Path(tmp) / "other.json")

    def test_no_confirmation_inert(self):
        with patch("sys.argv", ["probe"]), patch("builtins.print"), patch.object(mod, "review") as review:
            self.assertEqual(mod.main(), 2)
            review.assert_not_called()
