import copy
import unittest
from scripts.sentinel_v2_control import compare

def item():
    return {"id":"synthetic","collection":"sentinel-2-l2a","properties":{"datetime":"2024-01-01T00:00:00Z"},
            "geometry":{"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}}

def page(i):
    return {"type":"FeatureCollection","features":[i],"links":[]}

class TestV2(unittest.TestCase):
    def compare(self,a,b):
        return compare([a],[b],"synthetic","2024-01-01T00:00:00Z")
    def test_exact(self):
        r=self.compare(page(item()),page(item()))
        self.assertTrue(r["scenes"][0]["digest_equal"])
        self.assertEqual(r["historical_v1_status"],"unresolved")
    def test_reordered(self):
        b=item()
        b["geometry"]["coordinates"][0].reverse()
        self.assertFalse(self.compare(page(item()),page(b))["scenes"][0]["digest_equal"])
    def test_changed(self):
        b=item()
        b["geometry"]["coordinates"][0][1]=[2,0]
        with self.assertRaises(ValueError):
            self.compare(page(item()),page(b))
    def test_truncated(self):
        b=page(item())
        b["links"]=[{"rel":"next"}]
        with self.assertRaises(ValueError):
            self.compare(page(item()),b)
    def test_duplicate(self):
        b=page(item())
        b["features"].append(item())
        with self.assertRaises(ValueError):
            self.compare(page(item()),b)
    def test_wrong_identity(self):
        b=item()
        b["id"]="other"
        with self.assertRaises(ValueError):
            self.compare(page(item()),page(b))
    def test_invalid_geometry(self):
        b=item()
        b["geometry"]["coordinates"]=[[[0,0],[1,1],[1,0],[0,1],[0,0]]]
        with self.assertRaises(ValueError):
            self.compare(page(item()),page(b))
