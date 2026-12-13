import copy
import hashlib
import json
import unittest
from scripts.harvest_crs_paired_observation import bind_paired_observation, request_digest

OUT=[[20,65],[24,65],[24,69],[20,69],[20,65]]
HOLE=[[21,66],[22,66],[22,67],[21,67],[21,66]]
SOURCE="https://example.invalid/arcgis/rest/services/Harvest/MapServer"
LAYER="0"

def fixtures():
    a=json.dumps({"geometryType":"esriGeometryPolygon","spatialReference":{"wkid":4326},
            "features":[{"attributes":{"OBJECTID":1},"geometry":{"rings":[OUT,HOLE]}}]}).encode()
    b=json.dumps({"type":"FeatureCollection","features":[{"type":"Feature","properties":{"OBJECTID":1},
            "geometry":{"type":"Polygon","coordinates":[OUT,HOLE]}}]}).encode()
    def meta(fmt, payload, timestamp):
        return {"source_endpoint":SOURCE,"layer":LAYER,"object_ids":[1],
                "requested_format":fmt,"requested_crs":4326,"observed_utc":timestamp,
                "request_sha256":request_digest(SOURCE,LAYER,[1],fmt),
                "response_sha256":hashlib.sha256(payload).hexdigest(),"response_complete":True}
    return a,b,meta("json",a,"2026-12-13T15:00:00Z"),meta("geojson",b,"2026-12-13T15:01:00Z")

def check(a,b,m,n):
    return bind_paired_observation(a,b,[1],m,n)

class ObservationTests(unittest.TestCase):
    def test_valid_bounded_pair_no_attestation(self):
        result=check(*fixtures())
        self.assertTrue(result["metadata_bound"])
        self.assertEqual(result["observation_gap_seconds"],60)
        self.assertFalse(result["metadata_authenticated"])
        self.assertFalse(result["source_attested"])
        self.assertFalse(result["serving_approved"])

    def test_reject_modified_response(self):
        a,b,m,n=fixtures()
        with self.assertRaises(ValueError):
            check(a+b" ",b,m,n)

    def test_reject_incomplete_and_bad_request_digest(self):
        a,b,m,n=fixtures()
        n["response_complete"]=False
        with self.assertRaises(ValueError):
            check(a,b,m,n)
        a,b,m,n=fixtures()
        m["request_sha256"]="0"*64
        with self.assertRaises(ValueError):
            check(a,b,m,n)

    def test_reject_source_or_layer_mismatch(self):
        for field,value in (("source_endpoint","https://else.invalid/other"),("layer","1")):
            a,b,m,n=fixtures()
            n[field]=value
            n["request_sha256"]=request_digest(n["source_endpoint"],n["layer"],[1],"geojson")
            with self.subTest(field=field),self.assertRaises(ValueError):
                check(a,b,m,n)

    def test_reject_bad_time_and_excessive_gap(self):
        for observed in ("2026-12-13T15:05:00Z","2026-12-13T15:00:30+01:00","wrong"):
            a,b,m,n=fixtures()
            n["observed_utc"]=observed
            with self.subTest(observed=observed),self.assertRaises(ValueError):
                check(a,b,m,n)

    def test_reject_wrong_crs_format_and_id_set(self):
        for field,value in (("requested_crs",3006),("requested_format","json"),("object_ids",[2])):
            a,b,m,n=fixtures()
            n[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                check(a,b,m,n)

    def test_reject_missing_or_extra_evidence(self):
        a,b,m,n=fixtures()
        del m["response_sha256"]
        with self.assertRaises(ValueError):
            check(a,b,m,n)
        a,b,m,n=fixtures()
        m["trusted"]=True
        with self.assertRaises(ValueError):
            check(a,b,m,n)
