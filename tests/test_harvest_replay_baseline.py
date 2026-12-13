import copy
import unittest
from scripts.harvest_replay_baseline import EXPECTED_FIELDS, verify_baseline

class BaselineTests(unittest.TestCase):
    def test_exact(self):
        self.assertTrue(verify_baseline(copy.deepcopy(EXPECTED_FIELDS))["cross_run_baseline_verified"])

    def test_missing_and_changed_fields(self):
        for key in EXPECTED_FIELDS:
            with self.subTest(key=key):
                report = copy.deepcopy(EXPECTED_FIELDS)
                del report[key]
                with self.assertRaises(ValueError):
                    verify_baseline(report)
                report[key] = None
                with self.assertRaises(ValueError):
                    verify_baseline(report)

    def test_nested_and_boolean_drift(self):
        for key, field, value in [("runtime","geos","different"),
                                  ("partition","quarantine_count",11),
                                  ("partition","identity_partition_verified",1)]:
            report = copy.deepcopy(EXPECTED_FIELDS)
            report[key][field] = value
            with self.assertRaises(ValueError):
                verify_baseline(report)
        report = copy.deepcopy(EXPECTED_FIELDS)
        report["replay_commitment_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            verify_baseline(report)
