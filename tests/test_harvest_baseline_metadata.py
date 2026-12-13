import unittest
from scripts.harvest_baseline_metadata import inspect

class MetadataTests(unittest.TestCase):
    def test_sanitized(self):
        raw={"cutting_notifications":{"count":1,"status":"ok","features":[{"id":"private","geometry":None}],"diagnostics":{"id_count":1,"secret":"private"}}}
        report=inspect(raw)
        self.assertEqual(report["diagnostic_scalars"],{"id_count":1})
        self.assertNotIn("private",str(report))
        self.assertFalse(report["historical_crs_verified"])
        raw["cutting_notifications"]["count"]=2
        with self.assertRaises(ValueError):
            inspect(raw)
