import sqlite3
import unittest

from shapely.geometry import Polygon

from scripts.property_first_offline import search_property, find_property_neighbors, search_property_surroundings, selection_v1, search_selection_v1, build_watch_v1, evaluate_watch_search_v1, search_harvest_overview_v1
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

    def test_invalid_parcel_blocks_search(self):
        self.parcels[0]["geometry"] = Polygon([(0, 0), (10, 10), (0, 10), (10, 0)])
        self.assertEqual(self.search()["reason"], "invalid_parcel_geometry")

    def test_invalid_event_does_not_return_empty_success(self):
        bad = Polygon([(0, 0), (10, 10), (0, 10), (10, 0)])
        self.layers["planned"]["events"].append(event(bad, "bad"))
        r = self.search()
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["layers"]["planned"], {"status": "invalid_event_geometry"})
        self.assertEqual(r["layers"]["completed"]["status"], "complete")

    def test_tiny_positive_area_not_boundary(self):
        self.layers["planned"]["events"] = [event(polygon(1, 1, 1.01, 1.01), "tiny")]
        hit = self.search()["layers"]["planned"]["hits"][0]
        self.assertEqual(hit["relation"], "positive_area")
        self.assertEqual(hit["area_m2"], 0)
        self.assertTrue(hit["area_below_reporting_precision"])

    def test_overlapping_parcel_areas_counted_once(self):
        self.parcels[1]["geometry"] = polygon(50, 0, 150, 100)
        self.layers["planned"]["events"] = [event(polygon(40, 10, 110, 20), "both")]
        hit = self.search()["layers"]["planned"]["hits"][0]
        self.assertEqual(hit["area_m2"], 700)
        self.assertFalse(hit["area_below_reporting_precision"])

    def test_duplicate_event_identity_blocks_layer(self):
        self.layers["planned"]["events"].append(self.layers["planned"]["events"][0])
        self.assertEqual(self.search()["layers"]["planned"],
                         {"status": "invalid_event_identity"})

    def test_wrong_archive_provenance(self):
        self.parcels[0]["source"]["archive_sha256"] = "B" * 64
        self.assertEqual(self.search()["reason"], "area_provenance_mismatch")

    def surroundings(self, **options):
        return search_property_surroundings(
            self.db, self.designation, self.parcels, self.layers,
            package_code="2580", archive_sha256="A" * 64,
            parcel_scope_complete=True, crs="EPSG:3006", distance_m=10,
            **options)

    def test_surroundings_per_property(self):
        self.parcels.extend([
            parcel(3, polygon(100, 0, 150, 100), "edge"),
            parcel(4, polygon(300, 100, 350, 150), "corner"),
            parcel(5, polygon(310, 0, 320, 10), "near"),
        ])
        self.layers["completed"]["events"].append(
            event(polygon(311, 1, 319, 9), "near-event"))
        r = self.surroundings()
        self.assertEqual(r["status"], "complete")
        self.assertEqual([p["reference"] for p in r["properties"]], ["ref-1", "edge"])
        edge = r["properties"][1]
        hits = {h["event_id"]: h for h in edge["layers"]["planned"]["hits"]}
        self.assertEqual(hits["partial"]["area_m2"], 100)
        self.assertEqual(hits["touch"]["area_m2"], 100)
        r = self.surroundings(include_point_contact=True, include_nearby=True)
        properties = {p["reference"]: p for p in r["properties"]}
        self.assertEqual(set(properties), {"ref-1", "edge", "corner", "near"})
        self.assertEqual(properties["near"]["layers"]["completed"]["hits"][0]["event_id"],
                         "near-event")

    def test_surroundings_overlap_review(self):
        self.parcels.append(parcel(3, polygon(10, 10, 20, 20), "overlap"))
        r = self.surroundings()
        self.assertEqual(r["status"], "partial")
        self.assertEqual(len(r["properties"]), 1)
        self.assertEqual(r["review"][0]["reference"], "overlap")

    def test_surroundings_rights_propagate(self):
        self.parcels.append(parcel(3, polygon(100, 0, 150, 100), "edge"))
        self.layers["planned"]["customer_visibility"] = "not_assessed"
        r = self.surroundings()
        self.assertEqual(r["status"], "partial")
        for p in r["properties"]:
            self.assertEqual(p["layers"]["planned"], {"status": "rights_blocked"})

    def test_surroundings_wrong_package(self):
        other = parcel(3, polygon(100, 0, 150, 100), "edge")
        other["source"]["archive_sha256"] = "B" * 64
        self.parcels.append(other)
        self.assertEqual(self.surroundings()["reason"], "package_provenance_mismatch")

    def test_surroundings_ambiguous(self):
        self.insert(3, "ref-2")
        self.assertEqual(self.surroundings()["reason"], "ambiguous")

    def test_surroundings_invalid_selection(self):
        self.assertEqual(self.surroundings(include_nearby="yes")["reason"],
                         "invalid_selection")

    def selected(self, selection):
        return search_selection_v1(
            self.db, self.designation, self.parcels, self.layers,
            package_code="2580", archive_sha256="A" * 64,
            parcel_scope_complete=True, crs="EPSG:3006", selection=selection)

    def test_selection_bounds(self):
        for value in (0, 501, -1, True, 10.5):
            with self.assertRaises(ValueError):
                selection_v1("buffer", value)
        self.assertEqual(selection_v1("buffer", 500)["buffer_m"], 500)
        self.assertEqual(self.selected({"version": 2, "mode": "property",
                                        "buffer_m": 0})["reason"], "invalid_selection")

    def test_buffer_excludes_far_part_of_neighbor(self):
        self.parcels.append(parcel(3, polygon(100, 0, 1500, 100), "edge"))
        self.layers["planned"]["events"] = [
            event(polygon(105, 10, 115, 20), "cross"),
            event(polygon(1000, 10, 1010, 20), "far"),
        ]
        r = self.selected(selection_v1("buffer", 10))
        self.assertEqual(r["status"], "complete")
        self.assertEqual(r["area_basis"], "property_plus_buffer")
        hits = r["layers"]["planned"]["hits"]
        self.assertEqual([h["event_id"] for h in hits], ["cross"])
        self.assertEqual(hits[0]["area_m2"], 50)
        self.assertEqual(self.parcels[0]["geometry"].area, 10000)

    def test_buffer_multiple_areas_and_no_double_count(self):
        self.layers["planned"]["events"] = [
            event(polygon(145, 10, 155, 20), "between")]
        r = self.selected(selection_v1("buffer", 60))
        self.assertEqual(r["layers"]["planned"]["hits"][0]["area_m2"], 100)

    def test_selection_adjacent_and_property(self):
        self.parcels.append(parcel(3, polygon(100, 0, 150, 100), "edge"))
        self.assertEqual(self.selected(selection_v1("property"))["reference"], "ref-1")
        self.assertEqual(len(self.selected(selection_v1("adjacent"))["properties"]), 2)

    def test_buffer_rights(self):
        self.layers["planned"]["customer_visibility"] = "not_assessed"
        r = self.selected(selection_v1("buffer", 500))
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["layers"]["planned"], {"status": "rights_blocked"})

    def watch(self, result=None, **options):
        return build_watch_v1(
            self.selected(selection_v1("buffer", 100)) if result is None else result,
            owner_id="owner-a", watch_id="watch-a", geometry_version="a" * 64,
            **options)

    def test_watch_deterministic_and_pending(self):
        a = self.watch(layer_names=("planned", "completed"))
        b = self.watch(layer_names=("completed", "planned"))
        self.assertEqual(a, b)
        self.assertEqual(a["baseline_status"], "pending")
        self.assertFalse(a["customer_publication"])

    def test_watch_compatible_search_silent(self):
        r = self.selected(selection_v1("buffer", 100))
        w = self.watch(r)
        check = evaluate_watch_search_v1(w, r, owner_id="owner-a",
                                         geometry_version="a" * 64)
        self.assertTrue(check["eligible"])
        self.assertEqual(check["events"], [])
        self.assertEqual(check["status"], "awaiting_snapshot_validation")

    def test_watch_owner_and_geometry_mismatch(self):
        r = self.selected(selection_v1("buffer", 100))
        w = self.watch(r)
        self.assertEqual(evaluate_watch_search_v1(
            w, r, owner_id="owner-b", geometry_version="a" * 64)["reason"],
            "owner_mismatch")
        self.assertEqual(evaluate_watch_search_v1(
            w, r, owner_id="owner-a", geometry_version="b" * 64)["reason"],
            "geometry_version_changed")

    def test_watch_selection_change(self):
        w = self.watch()
        r = self.selected(selection_v1("buffer", 200))
        self.assertEqual(evaluate_watch_search_v1(
            w, r, owner_id="owner-a", geometry_version="a" * 64)["reason"],
            "definition_mismatch")

    def test_watch_partial_search_rejected(self):
        self.layers["planned"]["status"] = "partial"
        with self.assertRaises(ValueError):
            self.watch()

    def test_watch_tampered_digest(self):
        r = self.selected(selection_v1("buffer", 100))
        w = self.watch(r)
        w["definition_sha256"] = "0" * 64
        self.assertFalse(evaluate_watch_search_v1(
            w, r, owner_id="owner-a", geometry_version="a" * 64)["eligible"])


    def harvest_overview(self, **kw):
        args = dict(package_code="2580", archive_sha256="A" * 64,
                    parcel_scope_complete=True, crs="EPSG:3006")
        args.update(kw)
        return search_harvest_overview_v1(
            self.db, self.designation, self.parcels, self.layers, **args)

    def test_harvest_overview_selected_and_shared_boundary(self):
        self.parcels.extend([
            parcel(3, polygon(100, 0, 150, 100), "edge"),
            parcel(4, polygon(300, 100, 350, 150), "corner"),
            parcel(5, polygon(310, 0, 320, 10), "near"),
        ])
        self.layers["completed"]["events"].append(
            event(polygon(110, 10, 120, 20), "edge-completed"))
        r = self.harvest_overview(adjacent_scope_complete=True)
        self.assertEqual(r["status"], "complete")
        self.assertTrue(r["synthetic_only"])
        self.assertFalse(r["customer_publication"])
        own, edge = r["properties"]
        self.assertEqual((own["reference"], edge["reference"]), ("ref-1", "edge"))
        self.assertEqual((own["relation"], edge["relation"]),
                         ("selected_property", "shared_boundary"))
        for prop in (own, edge):
            self.assertEqual(prop["layers"]["planned_notification"]["presence"], "positive_area")
            self.assertEqual(prop["layers"]["completed_harvest_indication"]["presence"], "positive_area")
            self.assertEqual(prop["layers"]["ongoing_harvest"]["presence"], "unknown")
            self.assertEqual(prop["layers"]["ongoing_harvest"]["hits"], [])
        self.assertIn("partial", [h["event_id"] for h in own["layers"]["planned_notification"]["hits"]])
        self.assertIn("partial", [h["event_id"] for h in edge["layers"]["planned_notification"]["hits"]])
        self.assertEqual(edge["layers"]["completed_harvest_indication"]["hits"][0]["event_id"],
                         "edge-completed")
        self.assertEqual(r["adjacent_scope_status"], "complete")
        self.assertEqual(r["requested_selection"], r["selection"])
        own_only = self.harvest_overview(include_adjacent=False)
        self.assertEqual(len(own_only["properties"]), 1)
        self.assertEqual(own_only["adjacent_scope_status"], "not_requested")

    def test_harvest_overview_boundary_and_empty_scope_are_distinct(self):
        self.layers["planned"]["events"] = [event(polygon(100, 0, 110, 10), "touch")]
        self.layers["completed"]["events"] = []
        layers = self.harvest_overview(include_adjacent=False)["properties"][0]["layers"]
        self.assertEqual(layers["planned_notification"]["presence"], "boundary_contact_only")
        self.assertEqual(layers["completed_harvest_indication"]["presence"],
                         "no_positive_area_in_complete_fixture_scope")
        self.assertEqual(layers["ongoing_harvest"]["presence"], "unknown")

    def test_harvest_overview_partial_and_rights_never_false_absence(self):
        self.parcels.append(parcel(3, polygon(100, 0, 150, 100), "edge"))
        self.layers["planned"]["status"] = "partial"
        self.layers["completed"]["customer_visibility"] = "not_assessed"
        r = self.harvest_overview(adjacent_scope_complete=True)
        self.assertEqual(r["status"], "partial")
        for prop in r["properties"]:
            self.assertEqual(prop["layers"]["planned_notification"]["source_status"], "incomplete")
            self.assertEqual(prop["layers"]["completed_harvest_indication"]["source_status"], "rights_blocked")
            for layer in prop["layers"].values():
                self.assertEqual(layer["presence"], "unknown")
                self.assertEqual(layer["hits"], [])

    def test_harvest_overview_ambiguous_and_non_fixture_blocked(self):
        self.layers["planned"]["rights_evidence_ref"] = "real-not-approved-here"
        self.assertEqual(self.harvest_overview()["reason"], "non_fixture_rights_evidence")
        self.layers["planned"]["rights_evidence_ref"] = "synthetic-only"
        self.insert(3, "ref-2")
        r = self.harvest_overview()
        self.assertEqual(r["reason"], "ambiguous")
        self.assertEqual(r["properties"], [])
        self.assertEqual(self.harvest_overview(include_adjacent=1)["reason"], "invalid_selection")

    def test_harvest_overview_overlapping_neighbor_review_and_tiny_area(self):
        self.parcels.append(parcel(3, polygon(10, 10, 20, 20), "overlap"))
        self.layers["planned"]["events"] = [event(polygon(1, 1, 1.01, 1.01), "tiny")]
        r = self.harvest_overview(adjacent_scope_complete=True)
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["review"][0]["reference"], "overlap")
        self.assertEqual(r["adjacent_scope_status"], "review_required")
        layer = r["properties"][0]["layers"]["planned_notification"]
        self.assertEqual(layer["presence"], "positive_area")
        self.assertTrue(layer["hits"][0]["area_below_reporting_precision"])


    def test_harvest_overview_unknown_neighbor_scope_preserves_own(self):
        self.parcels.append(parcel(3, polygon(100, 0, 150, 100), "edge"))
        for kwargs in ({}, {"adjacent_scope_complete": None},
                       {"adjacent_scope_complete": False}):
            with self.subTest(kwargs=kwargs):
                r = self.harvest_overview(**kwargs)
                self.assertEqual(r["status"], "partial")
                self.assertEqual(r["adjacent_scope_status"], "unknown")
                self.assertEqual(r["requested_selection"], selection_v1("adjacent"))
                self.assertEqual(r["selection"], selection_v1("property"))
                self.assertEqual([p["reference"] for p in r["properties"]], ["ref-1"])
                self.assertEqual(r["properties"][0]["layers"]["planned_notification"]["presence"],
                                 "positive_area")
                self.assertFalse(r["customer_publication"])

    def test_harvest_overview_empty_neighbors_requires_explicit_scope(self):
        self.layers["planned"]["events"] = []
        complete = self.harvest_overview(adjacent_scope_complete=True)
        unknown = self.harvest_overview()
        self.assertEqual(len(complete["properties"]), 1)
        self.assertEqual(len(unknown["properties"]), 1)
        self.assertEqual(complete["adjacent_scope_status"], "complete")
        self.assertEqual(unknown["adjacent_scope_status"], "unknown")
        self.assertEqual(unknown["status"], "partial")
        self.assertEqual(unknown["properties"][0]["layers"]["planned_notification"]["presence"],
                         "no_positive_area_in_complete_fixture_scope")

    def test_harvest_overview_incomplete_own_or_mixed_package_blocks(self):
        blocked = self.harvest_overview(parcel_scope_complete=False)
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual(blocked["properties"], [])
        edge = parcel(3, polygon(100, 0, 150, 100), "edge")
        edge["source"]["package_municipality_code"] = "2582"
        self.parcels.append(edge)
        blocked = self.harvest_overview(adjacent_scope_complete=True)
        self.assertEqual(blocked["reason"], "package_provenance_mismatch")
        self.assertEqual(blocked["properties"], [])
        for bad in (1, "true", [], {}):
            self.assertEqual(self.harvest_overview(adjacent_scope_complete=bad)["reason"],
                             "invalid_selection")


class PropertyNeighborTests(unittest.TestCase):
    def setUp(self):
        self.parcels = [
            parcel(1, polygon(0, 0, 100, 100)),
            parcel(2, polygon(200, 0, 300, 100)),
            parcel(3, polygon(100, 0, 150, 100), "edge"),
            parcel(4, polygon(300, 100, 350, 150), "corner"),
            parcel(5, polygon(310, 0, 320, 10), "near"),
            parcel(6, polygon(90, 10, 95, 20), "overlap"),
            parcel(7, polygon(1000, 0, 1010, 10), "far"),
            parcel(8, polygon(150, 0, 160, 10), "edge"),
        ]

    def search(self, distance=10, complete=True, crs="EPSG:3006"):
        return find_property_neighbors("ref-1", self.parcels,
                                       scope_complete=complete, crs=crs,
                                       distance_m=distance)

    def test_relations_and_multiple_areas(self):
        r = self.search()
        self.assertEqual(r["status"], "complete")
        self.assertFalse(r["customer_publication"])
        hits = {h["reference"]: h for h in r["hits"]}
        self.assertEqual(set(hits), {"edge", "corner", "near", "overlap"})
        self.assertEqual(hits["edge"]["relation"], "shared_boundary")
        self.assertEqual(hits["edge"]["shared_boundary_m"], 100)
        self.assertEqual(hits["corner"]["relation"], "point_contact")
        self.assertEqual(hits["near"]["distance_m"], 10)
        self.assertEqual(hits["near"]["relation"], "nearby")
        self.assertEqual(hits["overlap"]["relation"], "overlap_review")

    def test_zero_distance_excludes_nearby(self):
        self.assertEqual({h["reference"] for h in self.search(0)["hits"]},
                         {"edge", "corner", "overlap"})

    def test_scope_and_crs(self):
        self.assertEqual(self.search(complete=False)["reason"], "incomplete_scope")
        self.assertEqual(self.search(crs="EPSG:4326")["reason"], "unsupported_crs")

    def test_invalid_distance(self):
        for value in (-1, float("nan"), float("inf"), True):
            self.assertEqual(self.search(value)["reason"], "invalid_distance")

    def test_invalid_geometry(self):
        self.parcels[2]["geometry"] = Polygon([(0, 0), (10, 10), (0, 10), (10, 0)])
        self.assertEqual(self.search()["reason"], "invalid_parcel_geometry")

    def test_duplicate_provenance(self):
        self.parcels.append(self.parcels[0])
        self.assertEqual(self.search()["reason"], "invalid_provenance")

    def test_special_area_blocks_scope(self):
        self.parcels.append(parcel(9, polygon(0, 0, 1, 1), "special",
                                   object_type="samfällighetsområde"))
        self.assertEqual(self.search()["reason"], "special_area_requires_review")
