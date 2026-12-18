import dataclasses
import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_service_metadata as m


def fixtures():
    return (
        m.Fixture(m.PLAN[0], 200, "application/json", "", json.dumps({
            "currentVersion": 11.3, "bandCount": 1, "pixelType": "S16",
            "pixelSizeX": 1, "pixelSizeY": 1, "description": "PRIVATE_UNTRUSTED",
        }).encode()),
        m.Fixture(m.PLAN[1], 200, "application/json; charset=UTF-8", "identity", json.dumps({
            "currentVersion": 11.3, "layers": [{"id": 0, "name": "PRIVATE_UNTRUSTED"}],
        }).encode()),
    )


class LaserServiceMetadataTests(unittest.TestCase):
    def assert_blocked(self, pair, reason, examined=1):
        r = m.review_synthetic(pair)
        self.assertEqual((r["status"], r["reason"], r["synthetic_fixtures_examined"]),
                         ("blocked", reason, examined))
        self.assertEqual(r["network_requests"], 0)
        self.assertFalse(r["actual_historical_coverage_verified"])
        self.assertFalse(r["live_execution_authorized"])
        self.assertNotIn("PRIVATE_UNTRUSTED", json.dumps(r))

    def test_exact_plan(self):
        self.assertEqual(tuple(r.url for r in m.PLAN), (
            "https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json",
            "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer?f=json"))
        for r in m.PLAN:
            self.assertEqual((r.method, r.redirects, r.deadline_seconds, r.max_bytes),
                             ("GET", 0, 15, 262144))

    def test_good_synthetic(self):
        r = m.review_synthetic(fixtures())
        self.assertEqual(r["status"], "synthetic_service_schema_complete")
        self.assertEqual(r["synthetic_fixtures_examined"], 2)
        self.assertEqual(r["network_requests"], 0)
        for key in ("live_execution_authorized", "actual_historical_coverage_verified",
                    "actual_reference_verified", "model_evaluation_authorized"):
            self.assertIs(r[key], False)
        self.assertEqual(r["services"][0]["band_count"], 1)
        self.assertEqual(r["services"][1]["layer_count"], 1)
        self.assertNotIn("PRIVATE_UNTRUSTED", json.dumps(r))

    def test_count_contract(self):
        for p in ((), fixtures()[:1], fixtures() + fixtures(), list(fixtures())):
            self.assert_blocked(p, "exact_two_fixtures_required", 0)

    def test_no_other_target_or_method(self):
        a,b = fixtures()
        for change in ({"url": a.request.url.replace("?f=json", "/exportImage?f=json")},
                       {"url": a.request.url + "&bbox=1,2,3,4"},
                       {"url": a.request.url.replace("geodata.", "other.")},
                       {"method": "POST"}, {"redirects": 1}, {"redirects": False},
                       {"deadline_seconds": 16}, {"max_bytes": 300000}):
            self.assert_blocked((dataclasses.replace(a, request=dataclasses.replace(a.request, **change)),b),
                                "request_outside_plan")
        self.assert_blocked((b,a), "request_outside_plan")

    def test_no_http_redirect_retry_or_error(self):
        a,b = fixtures()
        for code in (301,302,307,308,401,403,429,500, True):
            self.assert_blocked((dataclasses.replace(a,status=code),b), "http_status")

    def test_content_constraints(self):
        a,b = fixtures()
        for typ in ("text/html","image/tiff","application/json; charset=latin-1"):
            self.assert_blocked((dataclasses.replace(a,content_type=typ),b), "content_type")
        self.assert_blocked((dataclasses.replace(a,content_encoding="gzip"),b), "content_encoding")
        for body in (b"", b"x"*(m.MAX_BYTES+1), "not bytes"):
            self.assert_blocked((dataclasses.replace(a,body=body),b), "body_budget")

    def test_invalid_json(self):
        a,b = fixtures()
        for body in (b"{", b"\xff", b"["*2000, b'{"value":' + b"9"*5000 + b"}"):
            self.assert_blocked((dataclasses.replace(a,body=body),b), "invalid_json")

    def test_duplicate_and_nonfinite(self):
        a,b = fixtures()
        self.assert_blocked((dataclasses.replace(a,body=b'{"x":{"a":1,"a":2}}'),b), "duplicate_json_key")
        for body in (b'{"x":NaN}', b'{"x":1e999}'):
            self.assert_blocked((dataclasses.replace(a,body=body),b), "invalid_number")

    def test_depth_and_nodes(self):
        a,b = fixtures()
        for body in (b"["*25+b"0"+b"]"*25, b"["+b"0,"*m.MAX_NODES+b"0]"):
            self.assert_blocked((dataclasses.replace(a,body=body),b), "json_structure_budget")

    def test_root_and_data_rejected(self):
        a,b = fixtures()
        self.assert_blocked((dataclasses.replace(a,body=b"[]"),b), "root_object_required")
        self.assert_blocked((dataclasses.replace(a,body=b'{"error":{"message":"PRIVATE_UNTRUSTED"}}'),b), "arcgis_error")
        for key in ("features","imageData","samples","href","exceededTransferLimit"):
            body = json.dumps({key: []}).encode()
            self.assert_blocked((dataclasses.replace(a,body=body),b), "unexpected_data_payload")

    def test_invalid_image_schema(self):
        a,b = fixtures()
        for key,value in (("currentVersion",True),("bandCount",True),("pixelSizeX",0),
                          ("pixelType","PRIVATE_UNTRUSTED"),("pixelSizeY","1"),("layers",[])):
            obj = json.loads(a.body); obj[key]=value
            reason = {"currentVersion":"service_version_missing","layers":"unexpected_service_shape"}.get(key,"image_schema")
            self.assert_blocked((dataclasses.replace(a,body=json.dumps(obj).encode()),b),reason)

    def test_invalid_map_schema(self):
        a,b = fixtures()
        for layers in ([],{},[{"id":0,"name":"x"}]*(m.MAX_LAYERS+1)):
            self.assert_blocked((a,dataclasses.replace(b,body=json.dumps({"currentVersion":11,"layers":layers}).encode())), "map_schema",2)
        for layers in ([{"id":True,"name":"x"}],[{"id":0,"name":"x"},{"id":0,"name":"y"}],[{"id":1,"name":""}]):
            self.assert_blocked((a,dataclasses.replace(b,body=json.dumps({"currentVersion":11,"layers":layers}).encode())), "map_layer_schema",2)

    def test_cli_always_inert(self):
        for args in ([],["--confirm-live"],["--url","https://example.invalid"]):
            p = subprocess.run([sys.executable,"-I","-S","-B",m.__file__,*args],capture_output=True,check=False,timeout=5)
            self.assertEqual(p.returncode,2)
            result=json.loads(p.stdout)
            self.assertEqual(result["reason"],"live_transport_not_implemented")
            self.assertEqual(result["network_requests"],0)


if __name__ == "__main__":
    unittest.main()
