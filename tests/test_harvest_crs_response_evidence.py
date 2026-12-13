import copy
import json
import unittest
from scripts.harvest_crs_response_evidence import inspect_response

RING = [[20,65],[21,65],[21,66],[20,65]]
def esri():
    return {"geometryType":"esriGeometryPolygon","spatialReference":{"wkid":4326},
            "features":[{"attributes":{"OBJECTID":1},"geometry":{"rings":[RING]}}]}
def geo():
    return {"type":"FeatureCollection","features":[{"type":"Feature","properties":{"OBJECTID":1},
            "geometry":{"type":"Polygon","coordinates":[RING]}}]}
def inspect(raw, fmt="json", ids=None):
    return inspect_response(json.dumps(raw).encode(), fmt, [1] if ids is None else ids)

class EvidenceTests(unittest.TestCase):
    def test_explicit_and_contract_distinct(self):
        a,b = inspect(esri()),inspect(geo(),"geojson")
        self.assertEqual(a["observed_crs"],4326)
        self.assertIsNone(b["observed_crs"])
        self.assertEqual(a["id_set_sha256"],b["id_set_sha256"])
        self.assertNotEqual(a["response_sha256"],b["response_sha256"])
        self.assertFalse(a["source_attested"])
        self.assertFalse(a["serving_approved"])

    def test_bad_crs(self):
        for sr in (None, {}, {"wkid":3006}, {"wkid":4326,"latestWkid":3006}, {"wkid":"4326"}):
            raw=esri();raw["spatialReference"]=sr
            with self.subTest(sr=sr), self.assertRaises(ValueError):
                inspect(raw)

    def test_incomplete_or_wrong_format(self):
        for raw,fmt,ids in [(esri(),"geojson",[1]),(geo(),"json",[1]),(esri(),"json",[2]),
                            (esri(),"json",[1,1]),(esri(),"json",[1,2])]:
            with self.assertRaises(ValueError):
                inspect(raw,fmt,ids)
        raw=esri();raw["exceededTransferLimit"]=True
        with self.assertRaises(ValueError):
            inspect(raw)

    def test_malformed_and_conflicting(self):
        for key,value in (("spatialReference",{"wkid":3006}),("rings",[[[20,65]]]),("rings",[[[float("nan"),65]]])):
            raw=copy.deepcopy(esri());raw["features"][0]["geometry"][key]=value
            with self.assertRaises(ValueError):
                inspect(raw)
        with self.assertRaises(ValueError):
            inspect_response(b'{"x":1,"x":2}',"json",[1])
        raw=geo();raw["features"][0]["id"]=2
        with self.assertRaises(ValueError):
            inspect(raw,"geojson")
