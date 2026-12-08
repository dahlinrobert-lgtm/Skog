import unittest
from datetime import datetime, timezone

from shapely.geometry import Polygon, mapping

from scripts.build_sentinel_reference_cohort import build_report, _reported_date
from scripts.completed_snapshot_store import canonical_hash


def _feature(record_id, source, before="", after="", epoch=1782864000000, geometry=None):
    geometry = geometry or mapping(Polygon([
        (19.0, 63.0), (19.01, 63.0), (19.01, 63.01), (19.0, 63.01), (19.0, 63.0)
    ]))
    props = {
        "OBJECTID": int(record_id),
        "Kommunnr": "2401",
        "Kommun": "NORDMALING",
        "Avvdatum": epoch,
        "KallaDatum": source,
        "Forebild": before,
        "Efterbild": after,
        "Arealha": 1.2,
        "AnmaldHa": 1.5,
        "Avverktyp": "Föryngringsavverkning",
        "Skogstyp": "Normal skog",
    }
    return {"type": "Feature", "id": str(record_id), "properties": props, "geometry": geometry}


def _inputs(features):
    compact = {
        "checked_at": "2026-12-08T16:48:29.936797Z",
        "source": "completed-harvest-test",
        "query_scope_sha256": "scope-hash",
        "query_scope": {"radius_m": 10000},
        "count": len(features),
        "features_by_id": {
            feature["id"]: {
                "properties": feature["properties"],
                "geometry_sha256": canonical_hash(feature["geometry"]),
            }
            for feature in features
        },
    }
    archive = {
        "checked_at": compact["checked_at"],
        "query_scope_sha256": compact["query_scope_sha256"],
        "features": features,
    }
    return compact, archive


class SentinelReferenceCohortTests(unittest.TestCase):
    def test_builds_candidate_inventory_and_groups_repeated_image_pair(self):
        pair = (
            "S2B_MSI_20190721T121512_A012389_T34VDR",
            "S2B_MSI_L1C_TL_MPS__20200625T123149_A017251_T34VDR",
        )
        features = [
            _feature("1001", "Förändringsanalys", *pair),
            _feature("1002", "Förändringsanalys", *pair),
            _feature("1003", "Uppgift saknas"),
            _feature("1004", "Extern uppgift"),
        ]
        compact, archive = _inputs(features)
        report = build_report(compact, "completed_test.geojson.gz", archive)

        self.assertEqual(report["status"], "candidate_inventory_complete")
        self.assertEqual(report["summary"]["record_count"], 4)
        self.assertEqual(report["summary"]["valid_polygon_count"], 4)
        self.assertEqual(report["summary"]["sentinel2_image_pair_count"], 1)
        self.assertEqual(report["summary"]["records_with_sentinel2_image_pair"], 2)
        self.assertEqual(report["sentinel2_image_pairs"][0]["record_count"], 2)
        self.assertEqual(report["summary"]["reference_tier_counts"]["weak_satellite_derived_label"], 2)
        self.assertEqual(report["summary"]["reference_tier_counts"]["source_unspecified"], 1)
        self.assertEqual(report["summary"]["reference_tier_counts"]["potential_non_satellite_source_unverified"], 1)
        self.assertEqual(report["summary"]["independent_ground_truth_records_verified"], 0)
        self.assertFalse(report["interpretation"]["skogs_styrelsen_satellite_labels_are_independent_ground_truth"])
        self.assertNotIn("geometry", report["candidate_records"][0])
        self.assertEqual(report["candidate_records"][0]["geometry_included"], False)
        self.assertTrue(report["safety"]["read_only"])
        self.assertEqual(report["safety"]["external_requests"], 0)

    def test_rejects_compact_archive_scope_or_timestamp_mismatch(self):
        feature = _feature("1001", "Bildanalys")
        compact, archive = _inputs([feature])
        archive["query_scope_sha256"] = "different"
        with self.assertRaisesRegex(RuntimeError, "query_scope_sha256"):
            build_report(compact, "completed_test.geojson.gz", archive)

    def test_rejects_geometry_hash_mismatch(self):
        feature = _feature("1001", "Bildanalys")
        compact, archive = _inputs([feature])
        compact["features_by_id"]["1001"]["geometry_sha256"] = "wrong"
        with self.assertRaisesRegex(RuntimeError, "geometry hash mismatch"):
            build_report(compact, "completed_test.geojson.gz", archive)

    def test_invalid_geometry_is_not_a_candidate(self):
        invalid = mapping(Polygon([
            (0, 0), (1, 1), (1, 0), (0, 1), (0, 0)
        ]))
        feature = _feature("1001", "Bildanalys", geometry=invalid)
        compact, archive = _inputs([feature])
        report = build_report(compact, "completed_test.geojson.gz", archive)
        self.assertEqual(report["summary"]["geometry_status_counts"]["invalid"], 1)
        self.assertEqual(report["summary"]["valid_polygon_count"], 0)
        self.assertEqual(report["summary"]["records_with_reported_date_and_valid_polygon"], 0)

    def test_reported_date_keeps_utc_and_local_date_separate(self):
        # 2026-07-01 00:00 UTC is 02:00 in Stockholm during summer time.
        stamp = int(datetime(2026, 7, 1, tzinfo=timezone.utc).timestamp() * 1000)
        result = _reported_date(stamp)
        self.assertEqual(result["reported_date_utc"], "2026-07-01T00:00:00Z")
        self.assertEqual(result["reported_date_local"], "2026-07-01")


if __name__ == "__main__":
    unittest.main()
