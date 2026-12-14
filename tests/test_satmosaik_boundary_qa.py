import hashlib
import json
import unittest
from pyproj import Transformer
from shapely.geometry import box, mapping
from scripts.satmosaik_boundary_qa import load_boundary, compare

class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = box(500000, 7000000, 500100, 7000100)
        self.raw = json.dumps({"crs": "EPSG:3006", "geometry": mapping(self.boundary)}).encode()
        self.sha = hashlib.sha256(self.raw).hexdigest()
        self.row = {"WKID": "EPSG:3006"}
        for c, (e,n) in zip(("Ulc","Urc","Lrc","Llc"), ((500000,7000100),(500100,7000100),(500100,7000000),(500000,7000000))):
            self.row["Scene_"+c+"_N"] = str(n)
            self.row["Scene_"+c+"_E"] = str(e)
        self.transformers = {"EPSG:3006": Transformer.from_crs(3006,3006,always_xy=True)}

    def test_hash_and_geometry(self):
        self.assertTrue(load_boundary(self.raw,self.sha).equals(self.boundary))
        with self.assertRaises(ValueError):
            load_boundary(self.raw,"0"*64)

    def test_axis_comparison(self):
        out = compare(self.row,self.boundary,self.transformers)["candidates"]
        self.assertEqual(len(out),2)
        self.assertEqual(out["Ulc_Urc_Lrc_Llc:E_as_X"]["overlap_fraction"],1)
        self.assertEqual(out["Ulc_Urc_Lrc_Llc:N_as_X"]["overlap_fraction"],0)

    def test_missing_wkid(self):
        self.row["WKID"] = ""
        self.assertEqual(compare(self.row,self.boundary,{})["status"],"missing_wkid")

    def test_partial(self):
        out = compare(self.row,box(500000,7000000,500050,7000100),self.transformers)
        self.assertAlmostEqual(out["candidates"]["Ulc_Urc_Lrc_Llc:E_as_X"]["overlap_fraction"],0.5)

    def test_wrong_crs(self):
        raw = self.raw.replace(b"EPSG:3006",b"EPSG:4326")
        with self.assertRaises(ValueError):
            load_boundary(raw,hashlib.sha256(raw).hexdigest())
