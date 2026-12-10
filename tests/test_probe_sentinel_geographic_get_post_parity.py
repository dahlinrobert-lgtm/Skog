import json, tempfile, unittest
from pathlib import Path
from scripts.probe_sentinel_geographic_get_post_parity import COLLECTION, run_geographic_comparison
BASE="https://stac.opensearch.dataspace.copernicus.eu/v1"
KNOWN_ID="known-s2-item"
KNOWN_GEOMETRY={"type":"Polygon","coordinates":[[[10.0,60.0],[10.1,60.0],[10.1,60.1],[10.0,60.1],[10.0,60.0]]]}
EVENT_GEOMETRY={"type":"Polygon","coordinates":[[[11.0,61.0],[11.1,61.0],[11.1,61.1],[11.0,61.1],[11.0,61.0]]]}

class Response:
    def __init__(self,payload,url):
        self.status_code=200; self.is_redirect=False; self.url=url
        self.headers={"Content-Type":"application/geo+json"}
        self.content=json.dumps(payload,sort_keys=True).encode()
    def json(self): return json.loads(self.content)

class Session:
    def __init__(self,lookup_id=KNOWN_ID): self.calls=[]; self.lookup_id=lookup_id
    def request(self,method,url,**kwargs):
        self.calls.append((method,url,kwargs))
        if url.endswith("/"):
            return Response({"type":"Catalog","id":"test","stac_version":"1.1.0","links":[{"rel":"search","href":BASE+"/search","method":"GET"},{"rel":"search","href":BASE+"/search","method":"POST"}]},url)
        if url.endswith("/collections/sentinel-2-l2a"): return Response({"id":COLLECTION},url)
        params=kwargs.get("params") or {}; body=kwargs.get("json") or {}
        ids=params.get("ids") or body.get("ids")
        if ids:
            return Response({"type":"FeatureCollection","features":[{"type":"Feature","id":self.lookup_id,"geometry":KNOWN_GEOMETRY,"properties":{"datetime":"2026-11-25T10:12:51.024000Z"}}],"links":[]},url)
        intersects=params.get("intersects")
        if intersects: intersects=json.loads(intersects)
        else: intersects=body.get("intersects")
        features=[{"type":"Feature","id":KNOWN_ID,"geometry":KNOWN_GEOMETRY,"properties":{"datetime":"2026-11-25T10:12:51.024000Z"}}] if intersects==KNOWN_GEOMETRY else []
        return Response({"type":"FeatureCollection","features":features,"links":[]},url)

class GeographicParityTests(unittest.TestCase):
    def fixture(self,path):
        path.write_text(json.dumps({KNOWN_ID:{"collection":COLLECTION,"acquired_at":"2026-11-25T10:12:51.024000Z"}}))
    def query(self):
        return {"collections":[COLLECTION],"datetime":"2026-01-01T00:00:00Z/2026-06-30T23:59:59Z","intersects":EVENT_GEOMETRY,"limit":100,"fields":{"exclude":["assets","links"]}}
    def test_known_positive_and_event_pair(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.json"; self.fixture(p); client=Session()
            report=run_geographic_comparison(p,self.query(),client,pace=False)
        self.assertEqual(report["status"],"complete")
        self.assertEqual(report["positive_control_comparison"]["get_feature_count"],1)
        self.assertEqual(report["positive_control_comparison"]["post_feature_count"],1)
        self.assertTrue(report["diagnostics"][1]["expected_item_returned"])
        self.assertTrue(report["diagnostics"][2]["expected_item_returned"])
        self.assertEqual(report["event_geometry_comparison"]["get_feature_count"],0)
        self.assertEqual(report["event_geometry_comparison"]["post_feature_count"],0)
        self.assertTrue(report["event_geometry_comparison"]["feature_count_equal"])
        self.assertEqual(len(client.calls),7)
        self.assertNotIn(KNOWN_ID,json.dumps(report)); self.assertNotIn('"coordinates"',json.dumps(report))
    def test_get_post_receive_equivalent_queries(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.json"; self.fixture(p); client=Session()
            run_geographic_comparison(p,self.query(),client,pace=False)
        calls=client.calls[3:]
        for offset in (0,2):
            get_call,post_call=calls[offset],calls[offset+1]
            self.assertEqual((get_call[0],post_call[0]),("GET","POST"))
            gp=get_call[2]["params"]; pb=post_call[2]["json"]
            self.assertEqual(gp["collections"],",".join(pb["collections"]))
            self.assertEqual(gp["datetime"],pb["datetime"])
            self.assertEqual(json.loads(gp["intersects"]),pb["intersects"])
            self.assertEqual(gp["limit"],str(pb["limit"]))
    def test_missing_known_item_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.json"; self.fixture(p); client=Session("different-item")
            report=run_geographic_comparison(p,self.query(),client,pace=False)
        self.assertEqual(report["status"],"positive_reference_unavailable")
        self.assertEqual(len(report["diagnostics"]),1); self.assertEqual(len(client.calls),3)
        self.assertNotIn(KNOWN_ID,json.dumps(report))

if __name__=="__main__": unittest.main()
