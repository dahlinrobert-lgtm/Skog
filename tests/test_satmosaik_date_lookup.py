import unittest
from scripts.satmosaik_date_lookup import DateLookup
from test_validate_satmosaik_metadata import archive


class DateLookupTests(unittest.TestCase):
    def setUp(self):
        self.lookup = DateLookup(archive())

    def test_year_scoped(self):
        self.assertEqual(self.lookup.lookup(2004, 1)["observation_date"], "2004-06-01")
        self.assertEqual(self.lookup.lookup(2025, 1)["observation_date"], "2025-06-01")

    def test_unknown(self):
        for year, index in [(2004, 2), (2026, 1), (2004, 0)]:
            result = self.lookup.lookup(year, index)
            self.assertEqual(result["status"], "unknown")
            self.assertIsNone(result["observation_date"])

    def test_no_provenance_inference(self):
        result = self.lookup.lookup(2004, 1)
        self.assertIsNone(result["timezone"])
        self.assertFalse(result["pixel_provenance_verified"])
        self.assertEqual(result["source_metadata"]["ImageID"], "scene")
        self.assertEqual(result["observation_timestamp_original"], "2004-06-01 10:00:00")

    def test_copy(self):
        self.lookup.lookup(2004, 1)["source_metadata"]["ImageID"] = "changed"
        self.assertEqual(self.lookup.lookup(2004, 1)["source_metadata"]["ImageID"], "scene")

    def test_invalid_key(self):
        with self.assertRaises(TypeError):
            self.lookup.lookup(2004, True)

    def test_reject_invalid_archive(self):
        with self.assertRaises(ValueError):
            DateLookup(archive(lambda f: f.pop(2004)))
