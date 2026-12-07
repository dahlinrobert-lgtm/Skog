import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.prepare_national_harvest_event_pilot import (
    ALLOWED_MUNICIPALITIES,
    prepare_events,
)


class PrepareNationalHarvestEventsTests(unittest.TestCase):
    def test_rejects_municipality_outside_bounded_pilot(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                prepare_events(temp, municipalities=("2580", "0180"))

    def test_rejects_duplicate_or_empty_municipality_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                prepare_events(temp, municipalities=())
            with self.assertRaises(ValueError):
                prepare_events(temp, municipalities=("2580", "2580"))

    def test_requires_complete_archive_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch(
                "scripts.prepare_national_harvest_event_pilot.audit_archive",
                return_value={"status": "failed", "manifest_integrity": {"status": "failed"}},
            ):
                with self.assertRaises(RuntimeError):
                    prepare_events(temp)

    def test_municipality_code_normalization(self):
        from scripts.prepare_national_harvest_event_pilot import _municipality_code
        self.assertEqual(_municipality_code({"properties": {"Kommunnr": 2580}}), "2580")
        self.assertEqual(_municipality_code({"properties": {"Kommunnr": "2582"}}), "2582")
        self.assertEqual(_municipality_code({"properties": {"Kommunnr": None}}), "")


if __name__ == "__main__":
    unittest.main()
