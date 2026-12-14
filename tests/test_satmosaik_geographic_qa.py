import unittest
from scripts.satmosaik_geographic_qa import classify, CORNERS

def row(points, crs="EPSG:3006"):
    result = {"WKID": crs}
    for corner, (n,e) in zip(CORNERS, points):
        result[f"Scene_{corner}_N"] = str(n)
        result[f"Scene_{corner}_E"] = str(e)
    return result

class GeographicTests(unittest.TestCase):
    def setUp(self):
        self.points = [(0,0),(10,0),(10,10),(0,10)]
    def test_rectangle(self):
        self.assertEqual(classify(row(self.points)), [])
    def test_missing_crs(self):
        self.assertEqual(classify(row(self.points,"")), ["missing_wkid"])
    def test_unknown_crs(self):
        self.assertIn("unsupported_wkid", classify(row(self.points,"EPSG:4326")))
    def test_nonfinite(self):
        self.assertIn("invalid_coordinate", classify(row([(float("nan"),0)]+self.points[1:])))
    def test_missing(self):
        r = row(self.points)
        del r["Scene_Ulc_N"]
        self.assertIn("missing_coordinate", classify(r))
    def test_bowtie(self):
        self.assertIn("nonadjacent_edge_intersection", classify(row([(0,0),(10,10),(10,0),(0,10)])))
    def test_repeated(self):
        self.assertIn("repeated_corner", classify(row([(0,0)]*4)))
    def test_zero_area(self):
        self.assertIn("zero_signed_area", classify(row([(0,0),(1,1),(2,2),(3,3)])))
    def test_axis_swap_invariance(self):
        self.assertEqual(classify(row(self.points)), classify(row([(e,n) for n,e in self.points])))
