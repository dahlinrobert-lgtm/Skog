import sqlite3
import unittest

from scripts.property_first_offline import search_property
from scripts.resolve_lantmateriet_property import LAYERS, REPRESENTATION_FIELDS
from tests.test_match_forest_events_to_cadastral_areas import parcel, polygon, event


class PropertyFirstOfflineTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        for layer in LAYERS:
            columns = ", ".join(f'"{f}"' for f in REPRESENTATION_FIELDS)
            self.db.execute(f'CREATE TABLE "{layer}" ({columns})')
        self.designation = {"kommunkod": "2580", "trakt": "TEST", "block": "1", "enhet": 2}
        self.parcels = [parcel(1, polygon(0, 0, 100, 100)),
                        parcel(2, polygon(200, 0, 300, 100))]
        for fid in (1, 2):
            self.insert(fid, "ref-1")
        self.layers = {
            "planned": self.layer([event(polygon(10, 10, 20, 20), "inside"),
                                   event(polygon(90, 90, 110, 110), "partial"),
                                   event(polygon(100, 0, 110, 10), "touch"),
                                   event(polygon(400, 0, 410, 10), "outside")]),
            "completed": self.layer([event(polygon(210, 10, 220, 20), "second")]),
        }

    def insert(self, fid, ref):
        self.db.execute(
            "INSERT INTO registerenhetsomradesyta (fid, registerenhetsreferens, "
            "objekttyp, kommunkod, trakt, block, enhet) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (fid, ref, "fastighetsområde", "2580", "TEST", "1", 2))

    def layer(self, events):
        return {"status": "complete", "customer_visibility": "approved",
                "rights_evidence_ref": "synthetic-only", "crs": "EPSG:3006", "events": events}

    def search(self, complete=True):
        return search_property(self.db, self.designation, self.parcels, self.layers,
                               package_code="2580", archive_sha256="A" * 64,
                               parcel_scope_complete=complete)

    def test_two_areas_two_layers_and_boundary(self):
        r = self.search()
        self.assertEqual(r["status"], "complete")
        self.assertFalse(r["customer_publication"])
        self.assertEqual(r["area_feature_count"], 2)
        hits = {h["event_id"]: h for h in r["layers"]["planned"]["hits"]}
        self.assertEqual(set(hits), {"inside", "partial", "touch"})
        self.assertEqual(hits["inside"]["area_m2"], 100)
        self.assertEqual(hits["partial"]["area_ha"], .01)
        self.assertEqual(hits["touch"]["relation"], "boundary_touch")
        self.assertEqual(r["layers"]["completed"]["hits"][0]["event_id"], "second")

    def test_ambiguous(self):
        self.insert(3, "ref-2")
        self.assertEqual(self.search()["reason"], "ambiguous")

    def test_missing_area(self):
        self.parcels.pop()
        self.assertEqual(self.search()["reason"], "area_provenance_mismatch")

    def test_incomplete_scope(self):
        self.assertEqual(self.search(False)["reason"], "incomplete_parcel_scope")

    def test_partial_and_rights(self):
        self.layers["planned"]["status"] = "partial"
        self.layers["completed"]["customer_visibility"] = "not_assessed"
        r = self.search()
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["layers"]["planned"], {"status": "incomplete"})
        self.assertEqual(r["layers"]["completed"], {"status": "rights_blocked"})

    def test_crs(self):
        self.layers["planned"]["crs"] = "EPSG:4326"
        self.assertEqual(self.search()["layers"]["planned"]["status"], "unsupported_crs")
