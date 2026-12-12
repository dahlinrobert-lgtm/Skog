import unittest
from scripts.harvest_quarantine_contract import validate_partition

class QuarantineContractTests(unittest.TestCase):
    def test_exact_partition(self):
        result = validate_partition(["private-a", "private-b"], ["private-a"],
                                    [("private-b", "invalid_source")])
        self.assertEqual(result["quarantine_count"], 1)
        self.assertTrue(result["identity_partition_verified"])
        self.assertFalse(result["serving_approved"])
        self.assertFalse(result["source_removal_inference_allowed"])
        self.assertNotIn("private", str(result))

    def test_reject_bad_partitions(self):
        cases = [
            (["a","b"], ["a"], []),
            (["a","b"], ["a"], [("c","invalid_source")]),
            (["a","b"], ["a","b"], [("b","invalid_source")]),
            (["a","a"], ["a"], []),
            (["a"], ["a","a"], []),
            (["a"], [], [("a","invalid_source"),("a","invalid_source")]),
            (["a"], [], [("a","private-coordinate")]),
            ([""], [""], []),
            ([], [], []),
        ]
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValueError):
                validate_partition(*args)

    def test_all_quarantined_is_not_serving(self):
        result = validate_partition(["a"], [], [("a","projected_invalid_topology")])
        self.assertEqual(result["projected_count"], 0)
        self.assertFalse(result["serving_approved"])
