import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from scripts.harvest_baseline_schema import inspect, run

def state(rows):
    return {"cutting_notifications": {"status": "ok", "count": len(rows), "features": rows}}

def geo(i, geometry=None):
    return {"id": i, "type": "Feature", "properties": {}, "geometry": geometry}

class SchemaTests(unittest.TestCase):
    def test_formats_and_privacy(self):
        rows = [geo("private", {"type":"Polygon","coordinates":[],"crs":None}),
                {"id":"b","attributes":{},"geometry":{"rings":[]}},
                geo("c", {"type":"Polygon","coordinates":[],"rings":[]}),
                geo("d"), {"id":"e","geometry":42,"spatialReference":None}]
        report = inspect(state(rows))
        self.assertEqual(report["feature_formats"], {"geojson_shaped":2,"esri_shaped":1,"mixed":1,"unknown":1})
        self.assertEqual(report["geometry_formats"]["null"], 1)
        self.assertEqual(report["crs_key_presence"]["geometry_crs"], 1)
        self.assertEqual(report["crs_key_presence"]["feature_spatialReference"], 1)
        self.assertNotIn("private", str(report))
        self.assertFalse(report["serving_approved"])
        self.assertFalse(report["historical_crs_verified"])

    def test_integrity(self):
        for raw in (state([geo("a"),geo("a")]), state([]), {"snapshot_format":"feature-delta-v1", **state([geo("a")])}):
            with self.assertRaises(ValueError):
                inspect(raw)

    def test_digest_and_count(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"input.gz"
            payload = gzip.compress(json.dumps(state([geo("a")])).encode())
            p.write_bytes(payload)
            self.assertEqual(run(p,1)["compressed_sha256"], hashlib.sha256(payload).hexdigest())
            with self.assertRaises(ValueError):
                run(p,2)
            p.write_bytes(gzip.compress(b'{"x":1,"x":2}'))
            with self.assertRaises(ValueError):
                run(p,1)
