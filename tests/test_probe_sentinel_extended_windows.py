"""Synthetic, network-free checks for the bounded geographic STAC pilot."""
import unittest
from datetime import date
from unittest.mock import Mock, patch

from scripts.probe_sentinel_extended_windows import (
    COLLECTION, STAC_SEARCH, _get_url, _check_url, checked_cohort,
    fetch_page, fetch_segment, positive_parity, query, screened, segments,
    canonical_sha256, PilotFailure, guarded, PositiveControlFailure,
    footprint_discrepancy_class,
)


def polygon():
    return {"type": "Polygon", "coordinates": [
        [[18, 63], [18.1, 63], [18.1, 63.1], [18, 63.1], [18, 63]]
    ]}


def item(name, day, *, cloud=5.0, grid="MGRS-33WXP"):
    return {"item_id": name, "acquired_at": f"{day}T10:00:00Z",
            "spatial_coverage_status": "measured",
            "event_polygon_coverage_percent": 100.0,
            "cloud_cover_percent": cloud, "grid_code": grid}


class ExtendedWindowsTests(unittest.TestCase):
    def test_exact_30_day_segments_and_no_gaps(self):
        parts = segments(date(2025, 1, 1), date(2025, 1, 31))
        self.assertEqual(parts, [(date(2025, 1, 1), date(2025, 1, 30)),
                                 (date(2025, 1, 31), date(2025, 1, 31))])
        with self.assertRaises(ValueError):
            segments(date(2025, 1, 2), date(2025, 1, 1))

    def test_query_is_spatial_and_excludes_assets(self):
        body = query(polygon(), date(2025, 1, 1), date(2025, 1, 30))
        self.assertEqual(body["collections"], [COLLECTION])
        self.assertEqual(body["fields"], {"exclude": ["assets", "links"]})
        self.assertEqual(body["datetime"],
                         "2025-01-01T00:00:00Z/2025-01-30T23:59:59.999999Z")
        self.assertIn("intersects=", _get_url(body))
        with self.assertRaises(ValueError):
            _check_url("https://untrusted.invalid/v1/search")

    def test_window_screen_requires_same_grid_and_quality(self):
        source = [
            item("before", "2025-01-01"),
            item("after", "2025-01-20"),
            item("wrong-grid", "2025-01-23", grid="MGRS-34WXP"),
            item("cloudy", "2025-01-25", cloud=21),
            item("anchor", "2025-01-10"),
        ]
        result = screened(source, date(2025, 1, 10), date(2025, 1, 1), date(2025, 1, 30))
        self.assertEqual((result["before"], result["after"], result["pairs"]), (1, 2, 1))
        self.assertFalse(any("item_id" in key for key in result))

    def test_incomplete_pagination_fails_closed(self):
        body = query(polygon(), date(2025, 1, 1), date(2025, 1, 30))
        first = {"type": "FeatureCollection", "features": [],
                 "links": [{"rel": "next", "href": STAC_SEARCH,
                            "method": "POST", "body": body}]}
        with patch("scripts.probe_sentinel_extended_windows.fetch_page", return_value=first):
            with self.assertRaisesRegex(ValueError, "pagination cycle"):
                fetch_segment(Mock(), polygon(), date(2025, 1, 1), date(2025, 1, 30), {"count": 0})

    def test_get_post_positive_control_rejects_mismatch(self):
        original = {"sentinel": {COLLECTION: {"items": [
            {"item_id": "known", "acquired_at": "2025-01-02T10:00:00Z",
             "geometry_sha256": canonical_sha256(polygon())}]}}}
        matched = {"type": "FeatureCollection", "features": [
            {"id": "known", "collection": COLLECTION,
             "geometry": polygon(), "properties": {"datetime": "2025-01-02T10:00:00Z"}}], "links": []}
        missing = {"type": "FeatureCollection", "features": [], "links": []}
        with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                   side_effect=[matched, missing]):
            with self.assertRaises(PositiveControlFailure) as capture:
                positive_parity(Mock(), polygon(), original, {"count": 0})
            self.assertEqual(capture.exception.reason, "empty_get")
        with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                   side_effect=[matched, matched]):
            self.assertEqual(positive_parity(Mock(), polygon(), original, {"count": 0}), "known")

    def test_invalid_cohort_snapshot_rejected_before_stac(self):
        frozen = {"source_snapshot_id": "20261202T180727Z",
                  "source_state_sha256": "expected", "events": []}
        with patch("scripts.probe_sentinel_extended_windows.prepare_events",
                   return_value={"source_snapshot_id": "other", "source_state_sha256": "expected"}):
            with self.assertRaisesRegex(ValueError, "archive head differs"):
                checked_cohort(Mock(), frozen)

    def test_fetch_page_requires_feature_collection_and_fails_redirect(self):
        response = Mock(is_redirect=False)
        response.json.return_value = {"type": "FeatureCollection", "features": [], "links": []}
        with patch("scripts.probe_sentinel_extended_windows.request_with_retry", return_value=response):
            self.assertEqual(fetch_page(Mock(), "POST", STAC_SEARCH, {}, {"count": 0})["features"], [])
        response.is_redirect = True
        with patch("scripts.probe_sentinel_extended_windows.request_with_retry", return_value=response):
            with self.assertRaisesRegex(ValueError, "redirect"):
                fetch_page(Mock(), "POST", STAC_SEARCH, {}, {"count": 0})

    def test_workflow_github_expressions_are_not_shell_escaped(self):
        """The GH token must be a GitHub expression, not a literal backslash-prefixed token."""
        from pathlib import Path
        path = Path(__file__).resolve().parents[1] / ".github/workflows/sentinel-extended-geographic-pilot.yml"
        workflow = path.read_text(encoding="utf-8")
        self.assertIn("GH_TOKEN: " + "$" + "{{ github.token }}", workflow)
        self.assertIn("gh api repos/" + "$" + "{{ github.repository }}", workflow)
        self.assertIn("path: " + "$" + "{{ runner.temp }}/sentinel-extended-geographic-report.json", workflow)
        self.assertNotIn(chr(92) + "$" + "{{", workflow)


    def test_sanitized_failure_stage_drops_exception_message_and_identifiers(self):
        """Never print raw error text, locations, event/item IDs or URLs."""
        secret = "https://private.invalid/?coords=18,63 event-id-123 item-id-456"
        with self.assertRaises(PilotFailure) as capture:
            guarded("positive_parity", lambda: (_ for _ in ()).throw(ValueError(secret)), polygon=2)
        exc = capture.exception
        self.assertEqual((exc.phase, exc.error_type, exc.polygon),
                         ("positive_parity", "ValueError", 2))
        self.assertNotIn(secret, str(exc))
        self.assertNotIn(secret, repr(exc))
        self.assertNotIn(secret, repr(exc.__dict__))
        self.assertIsNone(exc.__cause__)

    def test_failure_diagnostic_rejects_unreviewed_label_and_indices(self):
        with self.assertRaisesRegex(ValueError, "unapproved diagnostic phase"):
            guarded("https://private.invalid", lambda: (_ for _ in ()).throw(ValueError("secret")))
        for index in (-1, 0, 6, "1"):
            with self.assertRaises(PilotFailure) as capture:
                guarded("segment_inventory", lambda: (_ for _ in ()).throw(ValueError("secret")), polygon=index)
            self.assertIsNone(capture.exception.polygon)

    def test_frozen_source_failure_labels_phase_before_network(self):
        from scripts.probe_sentinel_extended_windows import run
        with patch("scripts.probe_sentinel_extended_windows.frozen_report",
                   side_effect=ValueError("private source path")):
            with self.assertRaises(PilotFailure) as capture:
                run(Mock(), Mock())
        self.assertEqual((capture.exception.phase, capture.exception.error_type),
                         ("frozen_report", "ValueError"))


    def test_positive_parity_subreasons_without_payload_leaks(self):
        """Live stage remains fail closed; reported reason is a fixed token."""
        original = {"sentinel": {COLLECTION: {"items": [{
            "item_id": "known-identifier-private", "acquired_at": "2025-01-02T10:00:00Z",
            "geometry_sha256": canonical_sha256(polygon())
        }]}}}
        matched = {"type": "FeatureCollection", "features": [
            {"id": "known-identifier-private", "collection": COLLECTION,
             "geometry": polygon(), "properties": {"datetime": "2025-01-02T10:00:00Z"}}],
            "links": []}
        missing = {"type": "FeatureCollection", "features": [], "links": []}
        alternate = {"type": "FeatureCollection", "features": [
            {"id": "another-private-id", "collection": COLLECTION,
             "geometry": polygon(), "properties": {"datetime": "2025-01-02T10:00:00Z"}}],
            "links": []}
        for payloads, expected in [
            ([missing, matched], "empty_post"),
            ([matched, missing], "empty_get"),
            ([matched, alternate], "get_post_mismatch"),
            ([alternate, alternate], "known_scene_absent"),
        ]:
            with self.subTest(expected=expected):
                with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                           side_effect=payloads):
                    with self.assertRaises(PilotFailure) as capture:
                        guarded("positive_parity",
                                lambda: positive_parity(Mock(), polygon(), original, {"count": 0}),
                                polygon=1)
                exc = capture.exception
                self.assertEqual((exc.phase, exc.error_type, exc.reason, exc.polygon),
                                 ("positive_parity", "PositiveControlFailure", expected, 1))
                self.assertNotIn("known-identifier-private", repr(exc.__dict__))
                self.assertNotIn("another-private-id", repr(exc.__dict__))

    def test_positive_parity_footprint_and_timestamp_rejection(self):
        original = {"sentinel": {COLLECTION: {"items": [{
            "item_id": "known", "acquired_at": "2025-01-02T10:00:00Z",
            "geometry_sha256": canonical_sha256(polygon())
        }]}}}
        def payload(geometry, timestamp="2025-01-02T10:00:00Z"):
            return {"type": "FeatureCollection", "features": [{
                "id": "known", "collection": COLLECTION, "geometry": geometry,
                "properties": {"datetime": timestamp}
            }], "links": []}
        for changed, expected in [
            (payload(None), "known_scene_geometry_missing"),
            (payload(polygon(), "2025-01-02T11:00:00Z"), "known_scene_timestamp_mismatch"),
            (payload({"type": "Polygon", "coordinates": [
                [[[17, 62], [17.1, 62], [17.1, 62.1], [17, 62.1], [17, 62]]]
            ]}), "known_scene_footprint_mismatch"),
        ]:
            with self.subTest(expected=expected):
                with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                           side_effect=[changed, changed]):
                    with self.assertRaises(PositiveControlFailure) as capture:
                        positive_parity(Mock(), polygon(), original, {"count": 0})
                self.assertEqual(capture.exception.reason, expected)

    def test_positive_parity_pagination_and_stac_errors_classified(self):
        original = {"sentinel": {COLLECTION: {"items": [{
            "item_id": "known", "acquired_at": "2025-01-02T10:00:00Z",
            "geometry_sha256": canonical_sha256(polygon())
        }]}}}
        response = {"type": "FeatureCollection", "features": [
            {"id": "known", "collection": COLLECTION, "geometry": polygon(),
             "properties": {"datetime": "2025-01-02T10:00:00Z"}}],
            "links": [{"rel": "next", "href": STAC_SEARCH}]}
        with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                   side_effect=[response, response]):
            with self.assertRaises(PositiveControlFailure) as capture:
                positive_parity(Mock(), polygon(), original, {"count": 0})
        self.assertEqual(capture.exception.reason, "first_page_truncated")
        with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                   side_effect=ValueError("private URL")):
            with self.assertRaises(PositiveControlFailure) as capture:
                positive_parity(Mock(), polygon(), original, {"count": 0})
        self.assertEqual(capture.exception.reason, "stac_response")
        self.assertNotIn("private URL", repr(capture.exception.__dict__))


    def test_footprint_discrepancy_study_does_not_weaken_hash_gate(self):
        """Equivalent ring representations are diagnostic only, never automatic approval."""
        base = polygon()
        rotated = {"type": "Polygon", "coordinates": [[
            [18.1, 63], [18.1, 63.1], [18, 63.1], [18, 63], [18.1, 63]
        ]]}
        different = {"type": "Polygon", "coordinates": [[
            [17, 62], [17.1, 62], [17.1, 62.1], [17, 62.1], [17, 62]
        ]]}
        self.assertEqual(footprint_discrepancy_class(rotated, base),
                         "geometry_semantically_equal")
        self.assertEqual(footprint_discrepancy_class(different, base),
                         "geometry_different_extent")
        self.assertEqual(footprint_discrepancy_class(rotated, None),
                         "frozen_geometry_unavailable")
        self.assertEqual(footprint_discrepancy_class({"type": "Polygon", "coordinates": []}, base),
                         "geometry_invalid_or_unreadable")
        original = {"sentinel": {COLLECTION: {"items": [{
            "item_id": "known", "acquired_at": "2025-01-02T10:00:00Z",
            "geometry_sha256": canonical_sha256(base), "geometry": base
        }]}}}
        matched = {"type": "FeatureCollection", "features": [
            {"id": "known", "collection": COLLECTION,
             "geometry": rotated, "properties": {"datetime": "2025-01-02T10:00:00Z"}}],
            "links": []}
        with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                   side_effect=[matched, matched]):
            with self.assertRaises(PilotFailure) as capture:
                guarded("positive_parity",
                        lambda: positive_parity(Mock(), base, original, {"count": 0}), polygon=1)
        self.assertEqual(capture.exception.reason, "known_scene_footprint_mismatch")
        self.assertEqual(capture.exception.footprint_class, "geometry_semantically_equal")

    def test_frozen_hash_without_geometry_is_not_treated_as_equal(self):
        base = polygon()
        original = {"sentinel": {COLLECTION: {"items": [{
            "item_id": "known", "acquired_at": "2025-01-02T10:00:00Z",
            "geometry_sha256": canonical_sha256(base)
        }]}}}
        alternative = {"type": "Polygon", "coordinates": [[
            [18.1, 63], [18.1, 63.1], [18, 63.1], [18, 63], [18.1, 63]
        ]]}
        matched = {"type": "FeatureCollection", "features": [
            {"id": "known", "collection": COLLECTION,
             "geometry": alternative, "properties": {"datetime": "2025-01-02T10:00:00Z"}}],
            "links": []}
        with patch("scripts.probe_sentinel_extended_windows.fetch_page",
                   side_effect=[matched, matched]):
            with self.assertRaises(PilotFailure) as capture:
                guarded("positive_parity",
                        lambda: positive_parity(Mock(), base, original, {"count": 0}), polygon=1)
        self.assertEqual(capture.exception.reason, "known_scene_footprint_mismatch")
        self.assertEqual(capture.exception.footprint_class, "frozen_geometry_unavailable")


if __name__ == "__main__":
    unittest.main()
