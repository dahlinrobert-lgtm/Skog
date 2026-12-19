"""Pin the reviewed aggregate-only receipt; no archive restore or network."""
import hashlib
import json
from pathlib import Path
import unittest

RECEIPT = Path(__file__).resolve().parents[1] / "docs/NATIONAL_ARCHIVE_CENSUS_RECEIPT_20261219.json"
SHA = "ad0e6271a7d1f7eeb1bb8d3511a83700b33fa3bb598ff39065d302d8bf13c015"


def read_receipt(raw):
    if len(raw) != 2476 or hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("reviewed_receipt_bytes_mismatch")
    return json.loads(raw)


class ReviewedHistoricalCensusTests(unittest.TestCase):
    def setUp(self):
        self.raw = RECEIPT.read_bytes()
        self.value = read_receipt(self.raw)
        self.assessment = self.value["assessment"]
        self.receipt = self.assessment["receipt"]

    def test_exact_pinned_receipt_and_scope(self):
        self.assertEqual(self.value["analysis_revision"], "bc839c04a68f009dd5b32fdcbf3e5f8f7fd1c31b")
        self.assertEqual(self.value["archive_revision"], "87989c3b653ec59db8e9b67b6a8baf30b381b4cf")
        self.assertEqual(self.value["snapshot"], self.receipt["source_snapshot_id"])
        self.assertEqual(self.value["snapshot"], "20261202T180727Z")
        self.assertEqual(self.receipt["state_sha256"], "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325")
        self.assertEqual(self.value["archive_compressed_bytes"], 303262056)
        self.assertEqual(self.value["archive_expanded_bytes"], 924402612)

    def test_exact_input_binding_and_resources(self):
        restore, policy = self.value["restore"], self.assessment["policy"]
        self.assertEqual(restore["export_bytes"], self.receipt["input_bytes"])
        self.assertEqual(restore["export_sha256"], self.receipt["input_sha256"])
        self.assertEqual(restore["export_bytes"], 319998857)
        self.assertLessEqual(restore["export_bytes"], policy["max_input_bytes"])
        self.assertLessEqual(restore["child_peak_rss_bytes"], 6 * 1024**3)
        self.assertLessEqual(restore["observed_child_rss_bytes"], 6 * 1024**3)
        self.assertLess(restore["elapsed_ms"], 360000)
        self.assertLess(self.assessment["elapsed_ms"], policy["deadline_ms"])
        self.assertLessEqual(self.receipt["child_peak_rss_bytes"], policy["max_rss_bytes"])
        self.assertLessEqual(self.assessment["observed_child_rss_bytes"], policy["max_rss_bytes"])
        self.assertLessEqual(self.receipt["census_positions"], policy["max_positions"])

    def test_aggregate_count_reconciles(self):
        r = self.receipt
        n = r["record_count"]
        self.assertEqual(n, 133809)
        for group in ("format", "identity", "geometry_structure"):
            self.assertEqual(sum(r[group].values()), n)
        self.assertEqual(r["identity"]["both_agree"], n)
        self.assertEqual(r["format"]["geojson_feature"], n)
        self.assertEqual(r["geometry_structure"]["polygon_structural_ok"], 114249)
        self.assertEqual(r["geometry_structure"]["multipolygon_structural_ok"], 19560)
        self.assertEqual(r["duplicate_id_groups"], 0)
        self.assertEqual(r["duplicate_extra_records"], 0)
        self.assertEqual(r["malformed_properties"], 0)
        for group in r["date_representations"].values():
            self.assertEqual(sum(group.values()), n)
        self.assertEqual(r["date_representations"]["Avvdatum"]["missing"], n)
        self.assertEqual(r["date_representations"]["Inkomdatum"]["integer"], n)

    def test_complete_is_hold_not_topology_or_release(self):
        self.assertEqual(self.value["status"], "complete")
        self.assertEqual(self.assessment["status"], "COMPLETE")
        self.assertEqual(self.assessment["exit_code"], 0)
        for value in (self.value, self.assessment, self.receipt):
            self.assertEqual(value["disposition"], "hold")
        for key in ("topology", "rights_evidence_ref"):
            self.assertIsNone(self.receipt[key])
        self.assertEqual(self.receipt["crs_declarations"], {"collection": False, "records": 0})
        for key in ("actual_axis_order", "date_semantics", "cross_snapshot_identity",
                    "geodetic_topology", "cross_feature_overlap", "customer_visibility"):
            self.assertEqual(self.receipt[key], "not_assessed")

    def test_changed_or_partial_receipt_rejected(self):
        for changed in (self.raw[:-1], self.raw + b" ", self.raw.replace(b'"hold"', b'"pass"', 1)):
            with self.subTest(length=len(changed)), self.assertRaises(ValueError):
                read_receipt(changed)


if __name__ == "__main__":
    unittest.main()
