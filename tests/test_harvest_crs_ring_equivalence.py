import json
import unittest
from scripts.harvest_crs_ring_equivalence import compare_ring_equivalence

R = [[20,65],[21,65],[21,66],[20,66],[20,65]]
def esri(rings=None):
    return {"geometryType":"esriGeometryPolygon","spatialReference":{"wkid":4326},
            "features":[{"attributes":{"OBJECTID":1},
                         "geometry":{"rings":[R] if rings is None else rings}}]}
def geo(rings=None):
    return {"type":"FeatureCollection","features":[{"type":"Feature",
            "properties":{"OBJECTID":1},
            "geometry":{"type":"Polygon","coordinates":[R] if rings is None else rings}}]}
def check(a,b):
    return compare_ring_equivalence(json.dumps(a).encode(),json.dumps(b).encode(),[1])

class RingEquivalenceTests(unittest.TestCase):
    def test_exact_and_rotated_start(self):
        self.assertTrue(check(esri(), geo())["coordinates_equivalent"])
        rotated = R[2:-1] + R[:3]
        self.assertTrue(check(esri(),geo([rotated]))["coordinates_equivalent"])

    def test_reversed_winding(self):
        reversed_ring = list(reversed(R))
        self.assertTrue(check(esri(),geo([reversed_ring]))["coordinates_equivalent"])

    def test_reject_modified_coordinates(self):
        changed = [[20,65],[21.001,65],[21,66],[20,66],[20,65]]
        with self.assertRaises(ValueError):
            check(esri(),geo([changed]))

    def test_reject_holes_or_multiple_rings(self):
        inner = [[20.2,65.2],[20.4,65.2],[20.4,65.4],[20.2,65.2]]
        with self.assertRaises(ValueError):
            check(esri([R, inner]),geo([R,inner]))

    def test_reject_duplicate_vertices_and_unclosed_rings(self):
        duplicate = [[20,65],[21,65],[21,65],[20,66],[20,65]]
        with self.assertRaises(ValueError):
            check(esri([duplicate]),geo([duplicate]))
        unclosed = [[20,65],[21,65],[21,66],[20,66]]
        with self.assertRaises(ValueError):
            check(esri([unclosed]),geo([unclosed]))

    def test_reject_crs_and_id_mismatch(self):
        a,b = esri(),geo()
        a["spatialReference"]={"wkid":3006}
        with self.assertRaises(ValueError):
            check(a,b)
        b["features"][0]["properties"]["OBJECTID"]=2
        with self.assertRaises(ValueError):
            check(esri(),b)
