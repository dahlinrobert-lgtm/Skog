import unittest
from pyproj import Transformer
from scripts.satmosaik_crs_qa import diagnose
from scripts.satmosaik_geographic_qa import CORNERS

class CRSTests(unittest.TestCase):
    def make_row(self, points, crs="EPSG:3006"):
        row = {"WKID":crs}
        for corner,(x,y) in zip(CORNERS,points):
            row[f"Scene_{corner}_N"]=str(x)
            row[f"Scene_{corner}_E"]=str(y)
        return row

    def test_known_swedish_control(self):
        for crs in ("EPSG:2400","EPSG:3006"):
            forward=Transformer.from_crs("EPSG:4326",crs,always_xy=True)
            reverse=Transformer.from_crs(crs,"EPSG:4326",always_xy=True)
            points=[forward.transform(x,y) for x,y in [(17,65),(18,65),(18,64),(17,64)]]
            result=diagnose(self.make_row(points,crs),{crs:reverse})
            self.assertEqual(result["N_as_X"],"inside_region")
            self.assertNotEqual(result["E_as_X"],"inside_region")

    def test_missing_crs(self):
        self.assertIn("missing_wkid",diagnose(self.make_row([(1,1),(2,1),(2,2),(1,2)],""),{})["structural_flags"])

    def test_crossing_region_without_inside_corners(self):
        identity=Transformer.from_crs("EPSG:4326","EPSG:4326",always_xy=True)
        result=diagnose(self.make_row([(7,60),(31,60),(31,61),(7,61)]),{"EPSG:3006":identity})
        self.assertEqual(result["N_as_X"],"intersects_region")

    def test_outside_region(self):
        identity=Transformer.from_crs("EPSG:4326","EPSG:4326",always_xy=True)
        result=diagnose(self.make_row([(1,1),(2,1),(2,2),(1,2)]),{"EPSG:3006":identity})
        self.assertEqual(result["N_as_X"],"outside_region")
