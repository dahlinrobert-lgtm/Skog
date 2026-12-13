import json
import unittest
from scripts.harvest_crs_polygon_holes import compare_polygon_holes

OUT=[[20,65],[24,65],[24,69],[20,69],[20,65]]
H1=[[20.5,65.5],[21,65.5],[21,66],[20.5,66],[20.5,65.5]]
H2=[[22,67],[23,67],[23,68],[22,68],[22,67]]
def esri(rings):
    return {"geometryType":"esriGeometryPolygon","spatialReference":{"wkid":4326},
            "features":[{"attributes":{"OBJECTID":1},"geometry":{"rings":rings}}]}
def geo(rings):
    return {"type":"FeatureCollection","features":[{"type":"Feature","properties":{"OBJECTID":1},
            "geometry":{"type":"Polygon","coordinates":rings}}]}
def check(a,b):
    return compare_polygon_holes(json.dumps(a).encode(),json.dumps(b).encode(),[1])
def rotate(r):
    return r[2:-1]+r[:3]

class PolygonHolesTests(unittest.TestCase):
    def test_two_holes_reordered_and_reversed(self):
        result=check(esri([OUT,H1,H2]),geo([rotate(OUT),list(reversed(H2)),rotate(H1)]))
        self.assertTrue(result["coordinates_equivalent"])
        self.assertFalse(result["serving_approved"])

    def test_changed_hole_rejected(self):
        bad=[[20.5,65.5],[21.1,65.5],[21,66],[20.5,66],[20.5,65.5]]
        with self.assertRaises(ValueError):
            check(esri([OUT,H1,H2]),geo([OUT,bad,H2]))

    def test_hole_outside_and_touching_rejected(self):
        outside=[[24.5,65.5],[25,65.5],[25,66],[24.5,66],[24.5,65.5]]
        touching=[[20,66],[21,66],[21,67],[20,67],[20,66]]
        for hole in (outside,touching):
            with self.subTest(hole=hole),self.assertRaises(ValueError):
                check(esri([OUT,hole]),geo([OUT,hole]))

    def test_hole_overlap_and_nested_rejected(self):
        overlap=[[20.8,65.8],[21.3,65.8],[21.3,66.3],[20.8,66.3],[20.8,65.8]]
        nested=[[20.6,65.6],[20.8,65.6],[20.8,65.8],[20.6,65.8],[20.6,65.6]]
        for other in (overlap,nested):
            with self.subTest(other=other),self.assertRaises(ValueError):
                check(esri([OUT,H1,other]),geo([OUT,H1,other]))

    def test_self_intersection_rejected(self):
        bowtie=[[20,65],[24,69],[20,69],[24,65],[20,65]]
        with self.assertRaises(ValueError):
            check(esri([bowtie]),geo([bowtie]))

    def test_multipart_and_malformed_rejected(self):
        # A disjoint second exterior is NOT a hole.
        other=[[25,65],[26,65],[26,66],[25,66],[25,65]]
        with self.assertRaises(ValueError):
            check(esri([OUT,other]),geo([OUT,other]))
        with self.assertRaises(ValueError):
            check(esri([OUT]*9),geo([OUT]*9))

    def test_id_and_crs_gates(self):
        a,b=esri([OUT,H1]),geo([OUT,H1])
        a["spatialReference"]={"wkid":3006}
        with self.assertRaises(ValueError):
            check(a,b)
        b["features"][0]["properties"]["OBJECTID"]=2
        with self.assertRaises(ValueError):
            check(esri([OUT,H1]),b)
