"""Offline safety contract for current administrative STAC ZIP planning."""
import unittest
from scripts.lantmateriet_rike_current_plan import (
    build_plan, CATALOG_URL, COLLECTION_ID, MAX_PACKAGE_BYTES
)
from scripts.lantmateriet_stac_discovery import StacDiscoveryError

ROOT=CATALOG_URL
COL=ROOT + "/collections"
DETAIL=COL + "/" + COLLECTION_ID
ITEMS=DETAIL + "/items"

def docs():
    return {
        ROOT: {"type":"Catalog","links":[{"rel":"data","href":COL}]},
        COL: {"collections":[{"id":COLLECTION_ID,"title":"Kommun, län och rike"}],"links":[]},
        DETAIL: {"type":"Collection","id":COLLECTION_ID,"title":"Kommun, län och rike",
                 "license":"CC-BY-4.0","links":[{"rel":"items","href":ITEMS}]},
        ITEMS: {"features":[{"id":"aktuell","collection":COLLECTION_ID,"properties":{"title":"Aktuell"},
                             "assets":{"data":{"href":"https://dl1.lantmateriet.se/current.zip",
                                               "type":"application/zip","roles":["data"],
                                               "file:size":6005729}}}],"links":[]},
    }

def requester(values):
    calls=[]
    def request(url):
        calls.append(url)
        if url not in values: raise AssertionError("Unexpected STAC request")
        return values[url]
    request.calls=calls
    return request

class CurrentPlanTests(unittest.TestCase):
    def test_exact_plan_no_asset_request_and_no_url_output(self):
        val=docs()
        req=requester(val)
        plan=build_plan(req)
        self.assertEqual(plan["item_id"],"aktuell")
        self.assertEqual(plan["declared_bytes"],6005729)
        self.assertEqual(plan["asset_requests"],0)
        self.assertFalse(plan["download_authorized"])
        self.assertEqual(req.calls,[ROOT,COL,DETAIL,ITEMS])
        self.assertNotIn("current.zip",str(plan))
        self.assertNotIn("https://",str(plan))

    def test_wrong_item_fails(self):
        val=docs()
        val[ITEMS]["features"][0]["id"]="2026"
        with self.assertRaisesRegex(StacDiscoveryError,"current"):
            build_plan(requester(val))

    def test_duplicate_current_fails(self):
        val=docs()
        val[ITEMS]["features"].append(dict(val[ITEMS]["features"][0]))
        with self.assertRaisesRegex(StacDiscoveryError,"duplicate"):
            build_plan(requester(val))

    def test_changed_license_fails(self):
        val=docs()
        val[DETAIL]["license"]="CC0"
        with self.assertRaisesRegex(StacDiscoveryError,"license"):
            build_plan(requester(val))

    def test_changed_asset_host_fails(self):
        val=docs()
        val[ITEMS]["features"][0]["assets"]["data"]["href"]="https://example.test/other.zip"
        with self.assertRaisesRegex(StacDiscoveryError,"host"):
            build_plan(requester(val))

    def test_oversize_fails(self):
        val=docs()
        val[ITEMS]["features"][0]["assets"]["data"]["file:size"]=MAX_PACKAGE_BYTES+1
        with self.assertRaisesRegex(StacDiscoveryError,"size"):
            build_plan(requester(val))

    def test_checksum_change_requires_review(self):
        val=docs()
        val[ITEMS]["features"][0]["assets"]["data"]["checksum:multihash"]="sha256:example"
        with self.assertRaisesRegex(StacDiscoveryError,"checksum"):
            build_plan(requester(val))

    def test_cross_origin_pagination_fails(self):
        val=docs()
        val[ITEMS]["links"]=[{"rel":"next","href":"https://example.test/hijack"}]
        with self.assertRaisesRegex(StacDiscoveryError,"origin"):
            build_plan(requester(val))

if __name__=="__main__":unittest.main()
