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


class CandidateCensusTests(unittest.TestCase):
    def fixture(self):
        names = ["private/laser.zip", "private/laser.tif", "private/laser.png",
                 "private/laser/notes.txt", "private/laser/other.bin",
                 "private/scan_date.json", "private/scan_date.csv", "private/scan_date.gpkg"]
        names += ["private/Volym/file.zip"] * 87
        names += ["neutral.bin"] * (14548 - len(names))
        return report(*names)

    def test_candidate_groups_and_privacy(self):
        result = mod.candidate_census(self.fixture())
        counts = result["suffix_name_match_counts"]
        self.assertEqual(result["distinct_matching_report_rows"], 8)
        self.assertEqual(counts["archive"]["filename_match"], 1)
        self.assertEqual(counts["raster_or_point_cloud"]["filename_match"], 1)
        self.assertEqual(counts["image_or_document"]["filename_match"], 1)
        self.assertEqual(counts["structured_or_text"], {"filename_match": 2, "path_only_match": 1})
        self.assertEqual(counts["other"]["path_only_match"], 1)
        self.assertEqual(result["category_suffix_counts"]["scan_date"]["structured_or_text"], 2)
        self.assertEqual(result["category_suffix_counts"]["scan_date"]["vector_or_database"], 1)
        self.assertEqual(sum(result["category_suffix_counts"]["laser_general"].values()), 5)
        self.assertEqual(sum(sum(group.values()) for group in counts.values()), 8)
        self.assertNotIn("private", json.dumps(result))
        self.assertFalse(result["suffix_is_content_evidence"])
        self.assertFalse(result["original_file_access_authorized"])

    def test_overlap_counted_once(self):
        r = self.fixture()
        r["files"][0] = {"name": "laser_scan_date.zip", "relative_path": "private/laser_scan_date.zip"}
        r["files"][5] = {"name": "plain.json", "relative_path": "private/plain.json"}
        self.assertEqual(mod.candidate_census(r)["distinct_matching_report_rows"], 7)

    def test_windows_path_only(self):
        r = self.fixture()
        r["files"][3]["relative_path"] = r"private\laser\notes.txt"
        self.assertEqual(mod.candidate_census(r)["suffix_name_match_counts"]["structured_or_text"]["path_only_match"], 1)

    def test_prior_census_mismatch(self):
        for key, value in (("inventory_status", "partial"), ("discovery_complete", False)):
            r = self.fixture()
            r[key] = value
            with self.assertRaises(ValueError):
                mod.candidate_census(r)
        r = self.fixture()
        r["files"][0] = {"name": "file.zip", "relative_path": "file.zip"}
        with self.assertRaises(ValueError):
            mod.candidate_census(r)

    def test_candidate_inconsistent_leaf(self):
        r = self.fixture()
        r["files"][0]["relative_path"] = "private/laser-other.zip"
        with self.assertRaises(ValueError):
            mod.candidate_census(r)

    def test_explicit_mode_opens_report_only(self):
        data = json.dumps(self.fixture()).encode()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / mod.NAME
            target.write_bytes(data)
            with patch.object(mod, "SIZE", len(data)):
                with patch("sys.argv", ["probe", "--confirm-local-laser-candidate-metadata-only", str(target)]):
                    with patch("builtins.print") as output:
                        self.assertEqual(mod.main(), 0)
                        result = json.loads(output.call_args.args[0])
                        self.assertEqual(result["referenced_files_opened"], 0)
                        self.assertEqual(result["network_requests"], 0)


class PrivateRecordReviewTests(unittest.TestCase):
    def fixture(self):
        names = ["private/laser_scan_date/backup.zip",
                 "private/laser_scan_date/info.txt",
                 "private/laser_scan_date.bin",
                 "private/laser-other.dat",
                 "private/laser-third.dat"]
        names += ["private/Volym/file.zip"] * 87
        names += ["neutral.bin"] * (14548 - len(names))
        r = report(*names)
        for row in r["files"][:5]:
            row["size_bytes"] = 123
        return r

    def test_exact_five_private_records(self):
        r = self.fixture()
        result = mod.private_record_review(r)
        records = result["private_local_only_do_not_share"]
        self.assertEqual([row["candidate"] for row in records], ["C1", "C2", "C3", "C4", "C5"])
        self.assertEqual(records[0]["recorded_relative_path"], "private/laser_scan_date/backup.zip")
        self.assertEqual(records[0]["recorded_size_bytes"], 123)
        self.assertEqual(result["referenced_files_opened"], 0)
        self.assertFalse(result["actual_source_presence_verified"])
        self.assertFalse(result["original_file_access_authorized"])

    def test_existing_mode_remains_sanitized(self):
        result = mod.candidate_census(self.fixture())
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("recorded_relative_path", json.dumps(result))

    def test_reject_different_suffix_with_same_lexical_counts(self):
        r = self.fixture()
        r["files"][0].update(name="backup.tif", relative_path="private/laser_scan_date/backup.tif")
        with self.assertRaises(ValueError):
            mod.private_record_review(r)

    def test_unsafe_record_paths_rejected(self):
        for prefix in ("/", "C:/", "../", "bad\\..\\", "bad\n/"):
            r = self.fixture()
            r["files"][0]["relative_path"] = prefix + "private/laser_scan_date/backup.zip"
            with self.assertRaises(ValueError):
                mod.private_record_review(r)

    def test_invalid_size_rejected(self):
        for value in (None, True, -1, 2**63, "123"):
            r = self.fixture()
            r["files"][0]["size_bytes"] = value
            with self.assertRaises(ValueError):
                mod.private_record_review(r)

    def test_explicit_private_cli_only_report(self):
        data = json.dumps(self.fixture()).encode()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / mod.NAME
            target.write_bytes(data)
            with patch.object(mod, "SIZE", len(data)):
                with patch("sys.argv", ["probe", "--confirm-private-laser-record-review-only", str(target)]):
                    with patch("builtins.print") as output:
                        self.assertEqual(mod.main(), 0)
                        result = json.loads(output.call_args.args[0])
                        self.assertEqual(len(result["private_local_only_do_not_share"]), 5)
                        self.assertEqual(result["network_requests"], 0)
