import unittest
from unittest.mock import patch
from scripts.sentinel_v2_cohort import prepare
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256

def fixture():
    geometry={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}
    events=[{"event_id":str(i),"geometry":geometry,"geometry_sha256":canonical_sha256(geometry)} for i in range(5)]
    originals=[{"geometry_sha256":e["geometry_sha256"],"sentinel":{"sentinel-2-l2a":{"items":[
        {"item_id":"scene-"+str(i),"acquired_at":"2024-01-01T00:00:00Z","geometry_sha256":"a"*64}]}}}
        for i,e in enumerate(events)]
    return events, {"events":originals}

class TestCohort(unittest.TestCase):
    def run_fixture(self, events, frozen):
        with patch("scripts.sentinel_v2_cohort.frozen_report",return_value=frozen), patch(
            "scripts.sentinel_v2_cohort.checked_cohort",return_value=events):
            return prepare(None,None)
    def test_exact_five(self):
        rows=self.run_fixture(*fixture())
        self.assertEqual([r["polygon_index"] for r in rows],list(range(1,6)))
        self.assertEqual(rows[0]["known_id"],"scene-0")
    def test_short(self):
        events,frozen=fixture()
        with self.assertRaises(ValueError):
            self.run_fixture(events[:-1],frozen)
    def test_geometry_digest(self):
        events,frozen=fixture()
        events[0]["geometry_sha256"]="b"*64
        with self.assertRaises(ValueError):
            self.run_fixture(events,frozen)
    def test_duplicate(self):
        events,frozen=fixture()
        events[1]["event_id"]=events[0]["event_id"]
        with self.assertRaises(ValueError):
            self.run_fixture(events,frozen)
    def test_missing_historical_digest(self):
        events,frozen=fixture()
        del frozen["events"][0]["sentinel"]["sentinel-2-l2a"]["items"][0]["geometry_sha256"]
        with self.assertRaises(ValueError):
            self.run_fixture(events,frozen)
