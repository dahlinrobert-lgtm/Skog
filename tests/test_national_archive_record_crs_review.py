"""Offline only: actual metadata receipts and synthetic independent claims."""
import hashlib
from pathlib import Path
import unittest

from scripts import national_archive_record_crs_review as gate

ROOT = Path(__file__).resolve().parents[1] / "docs"


class HistoricalCrsReviewTests(unittest.TestCase):
    def setUp(self):
        self.raw = tuple((ROOT / p).read_bytes() for p in (
            "NATIONAL_ARCHIVE_CRS_SERVICE_METADATA_20261128.json",
            "NATIONAL_ARCHIVE_CRS_BATCH_METADATA_20261128.json",
            "NATIONAL_ARCHIVE_CENSUS_RECEIPT_20261219.json",
        ))
        self.evidence = b"SYNTHETIC TEST ONLY: reviewed source evidence"
        self.claim = {
            "kind": "source_owner_confirmation",
            "source_snapshot_id": gate.SNAPSHOT, "state_sha256": gate.STATE_SHA,
            "export_sha256": gate.EXPORT_SHA, "layer_url": gate.LAYER,
            "valid_from_utc": "2026-12-02T00:00:00Z",
            "valid_through_utc": "2026-12-02T23:59:59Z",
            "producer_revision": gate.PRODUCER, "service_version": "11.1",
            "coordinate_reference": "OGC:CRS84", "axis_order": "longitude_latitude",
            "encoding": "geojson", "query_out_sr": 4326,
            "actual_coordinate_semantics_confirmed": True,
            "evidence_sha256": hashlib.sha256(self.evidence).hexdigest(),
        }

    def candidate(self, claim=None, evidence=None):
        return gate.candidate_from_trusted_review(
            *self.raw, reviewed_claim=self.claim if claim is None else claim,
            independent_evidence_bytes=self.evidence if evidence is None else evidence)

    def test_actual_nearby_evidence_remains_hold(self):
        result = gate.assess_reviewed_artifacts(*self.raw)
        self.assertEqual(result["earlier_service_version"], "11.1")
        self.assertIsNone(result["same_day_service_version"])
        self.assertIsNone(result["crs_pin_candidate"])
        self.assertEqual(result["actual_axis_order"], "not_assessed")
        self.assertTrue(result["source_confirmation_required"])

    def test_pins_reject_partial_or_changed_artifacts(self):
        for i in range(3):
            for bad in (self.raw[i][:-1], b" " + self.raw[i]):
                raw = list(self.raw)
                raw[i] = bad
                with self.subTest(i=i), self.assertRaises(ValueError):
                    gate.assess_reviewed_artifacts(*raw)

    def test_synthetic_candidate_is_still_hold_and_snapshot_bound(self):
        result = self.candidate()
        self.assertEqual(result["disposition"], "hold")
        self.assertTrue(result["manual_acceptance_required"])
        self.assertEqual(result["actual_axis_order"], "not_assessed")
        p = result["crs_pin_candidate"]
        self.assertEqual(p["source_snapshot_id"], gate.SNAPSHOT)
        self.assertEqual(p["state_sha256"], gate.STATE_SHA)
        self.assertEqual(p["producer_revision"], gate.PRODUCER)
        self.assertEqual(p["coordinate_reference"], "OGC:CRS84")
        self.assertEqual(p["record_count"], 133809)
        self.assertEqual(result, self.candidate())

    def test_wrong_scope_rejected(self):
        for k in ("source_snapshot_id", "state_sha256", "export_sha256",
                  "layer_url", "producer_revision", "kind"):
            c = {**self.claim, k: "wrong"}
            with self.subTest(k=k), self.assertRaises(ValueError):
                self.candidate(c)

    def test_noncovering_time_invalid_version_and_semantics(self):
        for k, v in (("valid_through_utc", "2026-11-28T23:59:59Z"),
                     ("valid_from_utc", "2026-12-03T00:00:00Z"),
                     ("valid_from_utc", "2026-12-02"),
                     ("service_version", "10.7"), ("service_version", "latest"),
                     ("axis_order", "latitude_longitude"), ("query_out_sr", "4326"),
                     ("encoding", "json"), ("coordinate_reference", "EPSG:3006"),
                     ("actual_coordinate_semantics_confirmed", False)):
            with self.subTest(k=k), self.assertRaises(ValueError):
                self.candidate({**self.claim, k: v})

    def test_missing_extra_or_mutated_evidence_rejected(self):
        for c in ({}, {**self.claim, "extra": True},
                  {k: v for k, v in self.claim.items() if k != "evidence_sha256"}):
            with self.assertRaises(ValueError):
                self.candidate(c)
        for e in (b"", self.evidence + b" ", b"x" * 65537):
            with self.assertRaises(ValueError):
                self.candidate(e)

    def test_nearby_artifact_cannot_self_confirm(self):
        for e in self.raw:
            with self.assertRaises(ValueError):
                self.candidate({**self.claim, "evidence_sha256": hashlib.sha256(e).hexdigest()}, e)

    def test_claim_digest_binds_reviewed_interval(self):
        a = self.candidate()["crs_pin_candidate"]["evidence_sha256"]
        b = self.candidate({**self.claim, "valid_from_utc": "2026-12-01T00:00:00Z"})["crs_pin_candidate"]["evidence_sha256"]
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()
