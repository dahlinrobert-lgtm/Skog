import copy
import json
import unittest
from scripts.harvest_crs_pair_geometry import pair_responses

R=[[20,65],[21,65],[21,66],[20,65]]
def esri(r=None):
    return {"geometryType":"esriGeometryPolygon","spatialReference":{"wkid":4326},
            "features":[{"attributes":{"OBJECTID":1},"geometry":{"rings":[R if r is None else r]}}]}
def geo(r=None):
    return {"type":"FeatureCollection","features":[{"type":"Feature","properties":{"OBJECTID":1},
            "geometry":{"type":"Polygon","coordinates":[R if r is None else r]}}]}
def check(a,b):
    return pair_responses(json.dumps(a).encode(),json.dumps(b).encode(),[1])

class PairTests(unittest.TestCase):
    def test_exact_parity(self):
        result=check(esri(),geo())
        self.assertTrue(result["coordinates_match"])
        self.assertEqual(result["comparison"],"exact_ordered_2d_polygon_coordinates")
        self.assertFalse(result["source_attested"])
        self.assertFalse(result["serving_approved"])
        self.assertNotIn("coordinates",str(result.get("feature_ids","")))

    def test_reject_coordinate_difference(self):
        shifted=copy.deepcopy(R)
        shifted[1]=[21.001,65]
        with self.assertRaises(ValueError):
            check(esri(),geo(shifted))

    def test_reject_ring_reorder_and_degenerate(self):
        rotated=[R[1],R[2],R[3],R[1]]
        with self.assertRaises(ValueError):
            check(esri(),geo(rotated))
        bad=[[20,65],[20,65],[20,65],[20,65]]
        with self.assertRaises(ValueError):
            check(esri(bad),geo(bad))

    def test_reject_id_and_crs(self):
        a,b=esri(),geo()
        b["features"][0]["properties"]["OBJECTID"]=2
        with self.assertRaises(ValueError):
            check(a,b)
        a["spatialReference"]={"wkid":3006}
        with self.assertRaises(ValueError):
            check(a,geo())
