"""Safety and report-contract tests for the isolated synthetic performance probe."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.private_property_perf_probe import run


class SyntheticPerformanceProbeTests(unittest.TestCase):
    def test_bounded_probe_preserves_access_gate_and_scoped_negative(self):
        report = run()
        self.assertEqual(report["status"], "complete_synthetic_only")
        self.assertEqual(report["municipality_count"], 2)
        self.assertEqual(report["source_row_count"], 2)
        self.assertEqual(report["warm_complete_search"]["count"], 20)
        self.assertEqual(report["deny_before_read"]["count"], 20)
        self.assertFalse(report["customer_publication"])
        self.assertFalse(report["source_attested"])
        self.assertEqual(set(report["sequential_batch_ms"]), {"1", "5", "25", "100"})
        self.assertNotIn("designation", report)

    def test_missing_offline_capability_never_reads_index(self):
        from scripts.private_property_offline_api import private_search
        from scripts.private_property_versioned_index import SyntheticIndexStore
        with patch.object(SyntheticIndexStore, "search_current", side_effect=AssertionError("read occurred")):
            result = private_search(SyntheticIndexStore("/does-not-exist"), {
                "designation": {"kommunkod": "2580", "trakt": "TEST", "block": "1", "enhet": 7}},
                offline_authorized=False)
            self.assertEqual(result["status"], "blocked")

    def test_no_private_payload_in_output(self):
        report = run()
        text = str(report)
        self.assertNotIn("SYNTHETIC-UNIT-A", text)
        self.assertNotIn("registerenhetsreferens", text)


if __name__ == "__main__":
    unittest.main()
