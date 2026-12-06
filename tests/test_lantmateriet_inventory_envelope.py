from __future__ import annotations

import copy
import unittest

from scripts.lantmateriet_inventory_envelope import build_inventory_envelope, municipality_codes, validate_inventory_envelope


class InventoryEnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.envelope = build_inventory_envelope(
            source_id="lantmateriet.fastighetsindelning",
            collection_id="fastighetsindelning-nedladdning-vektor",
            inventory_run_id="stac-run-001",
            created_at="2026-12-06T00:00:00Z",
            items=[
                {"municipality_code": "2580", "asset_key": "asset-2580", "bytes": 100},
                {"municipality_code": "2582", "asset_key": "asset-2582", "bytes": 200},
            ],
        )

    def test_digest_is_calculated_and_verified(self):
        self.assertEqual(municipality_codes(self.envelope), ["2580", "2582"])
        self.assertEqual(validate_inventory_envelope(self.envelope), self.envelope)

    def test_tampering_is_rejected(self):
        changed = copy.deepcopy(self.envelope)
        changed["items"][0]["bytes"] = 101
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            validate_inventory_envelope(changed)

    def test_boolean_schema_and_byte_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_inventory_envelope({**self.envelope, "schema_version": True})
        with self.assertRaises(ValueError):
            build_inventory_envelope(
                source_id="lantmateriet.fastighetsindelning",
                collection_id="fastighetsindelning-nedladdning-vektor",
                inventory_run_id="stac-run-002",
                created_at="2026-12-06T00:00:00Z",
                items=[{"municipality_code": "2580", "asset_key": "asset-2580", "bytes": True}],
            )

    def test_duplicate_codes_and_unsorted_items_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            build_inventory_envelope(
                source_id="lantmateriet.fastighetsindelning",
                collection_id="fastighetsindelning-nedladdning-vektor",
                inventory_run_id="stac-run-003",
                created_at="2026-12-06T00:00:00Z",
                items=[
                    {"municipality_code": "2580", "asset_key": "asset-a", "bytes": 1},
                    {"municipality_code": "2580", "asset_key": "asset-b", "bytes": 1},
                ],
            )
        with self.assertRaisesRegex(ValueError, "sorted"):
            build_inventory_envelope(
                source_id="lantmateriet.fastighetsindelning",
                collection_id="fastighetsindelning-nedladdning-vektor",
                inventory_run_id="stac-run-004",
                created_at="2026-12-06T00:00:00Z",
                items=[
                    {"municipality_code": "2582", "asset_key": "asset-2582", "bytes": 1},
                    {"municipality_code": "2580", "asset_key": "asset-2580", "bytes": 1},
                ],
            )


if __name__ == "__main__":
    unittest.main()
