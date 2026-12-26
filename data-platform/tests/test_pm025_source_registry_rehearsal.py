"""Offline regression for the exact PM-025 registry revision."""
import copy
import json
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rehearse_pm025_source_registry as projection


class RegistryProjectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = projection.REGISTRY.read_bytes()
        cls.root = yaml.safe_load(cls.raw)
        cls.packet = projection.project_pinned_registry(cls.raw)
        cls.rows = {r["source_key"]: r for r in cls.packet["rows"]}

    def test_exact_pin_and_deterministic_selection(self):
        self.assertEqual(list(self.rows), list(projection.SOURCE_KEYS))
        self.assertEqual(self.packet, projection.project_pinned_registry(self.raw))
        self.assertEqual(self.packet["registry_blob"], projection.REGISTRY_BLOB)

    def test_every_revision_change_stops(self):
        for raw in (self.raw + b"\n", self.raw[:-1], b"", b"x" * (projection.MAX_BYTES + 1),
                    self.raw.decode(), bytearray(self.raw)):
            with self.subTest(kind=type(raw), size=len(raw)), self.assertRaises(ValueError):
                projection.project_pinned_registry(raw)

    def test_harvest_no_inferred_producer_or_freshness(self):
        row = self.rows[projection.SOURCE_KEYS[0]]
        self.assertIsNone(row["provenance"])
        self.assertEqual(row["operations"]["registry_operations_verified_on"], "2026-11-15")
        self.assertEqual(row["rights_evidence_checked_on"], "2026-11-25")
        self.assertEqual(row["operations"]["reported_customer_display_status"], "pending_product_layer_check")

    def test_volume_is_conditional_recommended_credit(self):
        row = self.rows[projection.SOURCE_KEYS[1]]
        self.assertIn("unless otherwise stated", row["reported_licence_text"])
        self.assertEqual(row["provenance"]["reported_attribution_status"], "recommended")
        self.assertIsNone(row["operations"])

    def test_joint_source_preserves_attribution_scope(self):
        row = self.rows[projection.SOURCE_KEYS[2]]
        self.assertEqual(row["provenance"]["reported_attribution_status"], "required")
        self.assertIn("Havs- och vattenmyndigheten", row["provenance"]["reported_producer"])
        self.assertIn("API-specifika", row["provenance"]["reported_attribution_scope"])

    def test_unknown_licence_stays_unknown(self):
        row = self.rows[projection.SOURCE_KEYS[3]]
        self.assertTrue(row["reported_licence_text"].startswith("Unknown"))
        self.assertFalse(row["licence_url_recorded"])
        self.assertEqual(row["provenance"]["reported_attribution_status"], "pending_dataset_review")
        self.assertIsNone(row["approved_customer_credit"])

    def test_distinct_lantmateriet_products(self):
        download, direct = (self.rows[k] for k in projection.SOURCE_KEYS[4:])
        self.assertIn("CC BY 4.0", download["reported_licence_text"])
        self.assertIn("gdpr_constraints", download["reported_review_status"])
        self.assertEqual(direct["reported_commercial_use"], "pending_product_terms")
        self.assertNotEqual(download["operations"], direct["operations"])
        self.assertIsNone(download["provenance"])
        self.assertIsNone(direct["provenance"])

    def test_no_snapshot_or_release_inference(self):
        for row in self.rows.values():
            for field in ("dataset_id", "source_date", "latest_attempt_at", "last_complete_at",
                          "processing", "freshness", "approved_customer_credit"):
                self.assertIsNone(row[field])
            for field in ("customer_display_authorized", "public_metadata_authorized",
                          "snapshot_evidence_verified"):
                self.assertIs(row[field], False)
        serialized = json.dumps(self.packet)
        for excluded in ("https://", "http://", "evidence_reference", "api_or_service_constraints",
                         "LM2026/", "next_action"):
            self.assertNotIn(excluded, serialized)

    def test_malformed_parsed_input_rejected(self):
        for change in (
            lambda r: r.update(schema_version=True),
            lambda r: r["sources"].pop(),
            lambda r: r["sources"].__setitem__(1, r["sources"][0]),
            lambda r: self.selected(r, 0).update(source_id="different.source"),
            lambda r: self.selected(r, 0).update(rights=None),
            lambda r: self.selected(r, 0)["rights"].update(evidence_checked_on="2026-02-31"),
            lambda r: self.selected(r, 0)["operations"].update(customer_display_status="magic"),
            lambda r: self.selected(r, 1)["provenance"].update(attribution_status="magic"),
            lambda r: self.selected(r, 0).update(provider="bad\ntext"),
            lambda r: self.selected(r, 0).update(provenance=None),
        ):
            root = copy.deepcopy(self.root)
            change(root)
            with self.assertRaises(ValueError):
                projection._project_registry(root)

    def test_reported_approval_cannot_grant_access_even_in_isolated_mapping_test(self):
        root = copy.deepcopy(self.root)
        self.selected(root, 0)["operations"]["customer_display_status"] = "approved"
        row = projection._project_registry(root)["rows"][0]
        self.assertEqual(row["operations"]["reported_customer_display_status"], "approved")
        self.assertIs(row["customer_display_authorized"], False)
        self.assertIs(row["public_metadata_authorized"], False)

    @staticmethod
    def selected(root, index):
        return next(x for x in root["sources"] if x["source_id"] == projection.SOURCE_KEYS[index])


if __name__ == "__main__":
    unittest.main()
