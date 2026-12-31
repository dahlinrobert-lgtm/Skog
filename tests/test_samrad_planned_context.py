"""Exact metadata only; no payload access, no reader construction."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.samrad_planned_context import assess_context

ROOT = Path(__file__).resolve().parents[1] / "docs/snapshot-rehearsals"
FILES = ("samrad-s3d-pins-20261230.json", "samrad-s3d-profile-cohort-20261230.json",
         "samrad-s3d-history-bundle-20261231.json", "samrad-s3d-planned-context-20261231.json")


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.raw = [(ROOT / name).read_bytes() for name in FILES]

    def test_exact_metadata_reports_new_scope_not_execution_approval(self):
        report = assess_context(*self.raw)
        self.assertEqual(report["metadata_status"], "PASS_CONTEXT_METADATA_ONLY")
        self.assertEqual(report["execution_status"], "HOLD")
        self.assertEqual(report["reason"], "existing_reader_blob_limit")
        self.assertEqual(report["prior_objects"], 48)
        self.assertEqual(report["added_objects"], 2)
        self.assertEqual(report["proposed_objects"], 50)
        self.assertEqual(report["proposed_raw_bytes"], 27221950)
        self.assertEqual(report["added_raw_bytes"], 5310042)
        self.assertEqual(report["oversized_objects"], 1)
        self.assertEqual(report["largest_blob_bytes"], 4410986)
        for flag in ("data_read_authorized", "publication_authorized", "event_authorized",
                     "absence_authorized", "baseline_authorized"):
            self.assertIs(report[flag], False)

    def test_each_metadata_digest_change_holds(self):
        for i in range(len(self.raw)):
            raw = self.raw.copy()
            raw[i] += b" "
            report = assess_context(*raw)
            self.assertEqual(report["metadata_status"], "HOLD")
            self.assertEqual(report["execution_status"], "HOLD")

    def test_changed_reader_limit_does_not_authorize_execution(self):
        with patch("scripts.samrad_planned_context.MAX_BLOB", 8*1024*1024):
            report = assess_context(*self.raw)
        self.assertEqual(report["metadata_status"], "PASS_CONTEXT_METADATA_ONLY")
        self.assertEqual(report["execution_status"], "HOLD")
        self.assertFalse(report["data_read_authorized"])

    def test_wrong_types_or_oversized_context_hold(self):
        for raw in (None, {}, b"x"*65537):
            self.assertEqual(assess_context(*self.raw[:3], raw)["metadata_status"], "HOLD")

    def test_aggregate_only(self):
        report = json.dumps(assess_context(*self.raw))
        self.assertNotIn("data/", report)
        self.assertNotIn("c5635618", report)
        self.assertNotIn("6846fa02", report)


if __name__ == "__main__":
    unittest.main()
