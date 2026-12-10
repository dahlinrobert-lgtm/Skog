from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from scripts.cadastre_private_review_export import (
    build_private_review_export,
    format_fastighetsbeteckning_candidate,
)


class PrivateCadastreReviewExportTests(unittest.TestCase):
    def _candidate(self, reference: str, share: float, fid: int) -> dict:
        return {
            "registerenhetsreferens": reference,
            "area_feature_count": 1,
            "area_features": [{
                "source": {
                    "package_municipality_code": "2580",
                    "layer": "registerenhetsomradesyta",
                    "fid": fid,
                },
                "objektidentitet": f"object-{fid}",
                "objekttyp": "fastighetsomrade",
                "source_attributes": {
                    "kommunkod": "2580",
                    "kommunnamn": "Luleå",
                    "trakt": "TEST",
                    "block": "1",
                    "enhet": fid,
                    "etikett": f"TEST 1:{fid}",
                    "omradesnummer": None,
                    "samjelittera": None,
                },
                "intersection_area_m2": 10.0,
                "event_overlap_pct": share,
                "parcel_overlap_pct": 1.0,
            }],
        }

    def test_exports_exact_source_fields_for_37_diffuse_events(self):
        events = []
        results = []
        for index in range(37):
            events.append({
                "id": f"private-event-{index}",
                "properties": {
                    "Inkomdatum": 1790812800000,
                    "Kommunnr": "2580",
                    "Kommun": "Luleå",
                },
            })
            results.append({
                "status": "multiple_matches_review",
                "property_candidates": [
                    self._candidate(f"private-ref-a-{index}", 40.0, index * 2 + 1),
                    self._candidate(f"private-ref-b-{index}", 35.0, index * 2 + 2),
                ],
            })

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "private" / "review.csv"
            summary = build_private_review_export(
                {"results": results}, events, output
            )
            self.assertEqual(summary, {
                "selected_event_count": 37,
                "candidate_feature_row_count": 74,
            })
            with output.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))

        self.assertEqual(len(rows), 74)
        self.assertEqual(rows[0]["event_date_value_source"], "1790812800000")
        self.assertEqual(rows[0]["event_date_field_source"], "Inkomdatum")
        self.assertEqual(rows[0]["event_date_semantics"], "notification_received")
        self.assertEqual(rows[0]["registerenhetsreferens_source"], "private-ref-a-0")
        self.assertEqual(rows[0]["etikett_source_exact"], "TEST 1:1")
        self.assertEqual(rows[0]["trakt_source"], "TEST")
        self.assertEqual(rows[0]["fastighetsbeteckning_candidate"], "TEST 1:1")
        self.assertEqual(rows[0]["manual_min_karta_check"], "NOT_CHECKED")

    def test_formats_candidate_as_trakt_block_enhet(self):
        self.assertEqual(
            format_fastighetsbeteckning_candidate(
                {"trakt": "Gräsmyr", "block": "3", "enhet": 22}
            ),
            "Gräsmyr 3:22",
        )
        self.assertEqual(
            format_fastighetsbeteckning_candidate(
                {"trakt": "Gräsmyr", "block": "", "enhet": 22}
            ),
            "",
        )

    def test_excludes_event_when_any_candidate_reaches_75_percent(self):
        events = [{
            "id": "event",
            "properties": {"Kommunnr": "2580"},
        }]
        results = [{
            "status": "multiple_matches_review",
            "property_candidates": [
                self._candidate("ref-a", 75.0, 1),
                self._candidate("ref-b", 10.0, 2),
            ],
        }]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "review.csv"
            with self.assertRaisesRegex(ValueError, "expected 37, got 0"):
                build_private_review_export(
                    {"results": results}, events, output, expected_event_count=37
                )
            self.assertFalse(output.exists())

    def test_fails_closed_when_match_results_are_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "does not equal"):
                build_private_review_export(
                    {"results": []},
                    [{"id": "event", "properties": {}}],
                    Path(directory) / "review.csv",
                    expected_event_count=0,
                )


if __name__ == "__main__":
    unittest.main()
