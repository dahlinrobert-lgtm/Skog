"""Fully synthetic V2 assembly tests; no STAC calls, archive replay or output files."""
import json
import unittest
from datetime import date
from scripts.sentinel_v2_assembly import assemble
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256

EVENT = {"type":"Polygon","coordinates":[[[10,60],[11,60],[11,61],[10,61],[10,60]]]}
SCENE = {"type":"Polygon","coordinates":[[[9,59],[12,59],[12,62],[9,62],[9,59]]]}
WHEN = "2024-01-02T03:04:05Z"
META = {"run_id":42,"run_attempt":1,"commit_sha":"a"*40,"captured_at":"2026-12-13T00:00:00Z"}

def fixture():
    rows, controls = [], {}
    for i in range(1,6):
        name = "synthetic-scene-" + str(i)
        rows.append({"polygon_index":i,"geometry":EVENT,
                     "event_geometry_sha256":canonical_sha256(EVENT),
                     "historical_footprint_sha256":"b"*64,
                     "known_id":name,"known_acquired_at":WHEN,"day":date(2024,1,2)})
        feature={"id":name,"collection":"sentinel-2-l2a","geometry":SCENE,
                 "properties":{"datetime":WHEN}}
        page={"type":"FeatureCollection","features":[feature],"links":[]}
        controls[i]={"get_pages":[page],"post_pages":[page]}
    return rows, controls

class AssemblyTests(unittest.TestCase):
    def test_exact_five_and_sanitized_summary(self):
        summary, private = assemble(*fixture(), **META)
        self.assertEqual(summary["synthetic_control_count"],5)
        self.assertEqual(len(private),5)
        self.assertEqual([x["polygon_index"] for x in summary["payload_digests"]],[1,2,3,4,5])
        public=json.dumps(summary)
        self.assertNotIn("synthetic-scene",public)
        self.assertNotIn("coordinates",public)
        self.assertNotIn("known_id",public)
        self.assertEqual(summary["historical_v1_status"],"unresolved")

    def test_missing_control_rejected(self):
        rows, controls = fixture()
        del controls[5]
        with self.assertRaises(ValueError):
            assemble(rows,controls,**META)

    def test_wrong_known_scene_rejected(self):
        rows, controls = fixture()
        rows[0]["known_id"] = "missing-scene"
        with self.assertRaises(ValueError):
            assemble(rows,controls,**META)

    def test_event_digest_change_rejected(self):
        rows, controls = fixture()
        rows[0]["event_geometry_sha256"]="0"*64
        with self.assertRaises(ValueError):
            assemble(rows,controls,**META)

    def test_invalid_frozen_digest_rejected(self):
        rows, controls = fixture()
        rows[0]["historical_footprint_sha256"]="not-a-digest"
        with self.assertRaises(ValueError):
            assemble(rows,controls,**META)

    def test_day_mismatch_rejected(self):
        rows, controls = fixture()
        rows[0]["day"]=date(2024,1,3)
        with self.assertRaises(ValueError):
            assemble(rows,controls,**META)

    def test_invalid_run_identity_rejected(self):
        rows, controls = fixture()
        with self.assertRaises(ValueError):
            assemble(rows,controls,**dict(META,run_id=0))

if __name__ == "__main__":
    unittest.main()
