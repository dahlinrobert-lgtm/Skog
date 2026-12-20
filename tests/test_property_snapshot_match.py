"""Strict decoding, failure isolation and real existing-matcher hosted parity."""
from dataclasses import replace
import hashlib
import json
import unittest
from unittest.mock import patch

from scripts.property_snapshot_handoff import FixtureInput, FixturePin
from scripts.property_snapshot_match import match_fixture_handoff


def polygon(x=0, y=0, size=10):
    return {"type": "Polygon", "coordinates": [
        [[x, y], [x+size, y], [x+size, y+size], [x, y+size], [x, y]]]}


class Fixture:
    def __init__(self):
        self.generation = "1" * 40
        self.scopes = {"own": "a" * 64, "adjacent": "b" * 64}
        self.expected, self.observed, self.docs = {}, {}, {}
        for zone, scope in self.scopes.items():
            x = 0 if zone == "own" else 10
            for source, rev in (("property", self.generation), ("planned", "2"*40),
                                ("completed", "3"*40)):
                records = ([{"id": "fixture-" + zone, "reference": "fixture-ref-" + zone,
                             "geometry": polygon(x)}] if source == "property" else
                           [{"id": "fixture-hit", "geometry": polygon(x+1, 1, 2)},
                            {"id": "fixture-touch", "geometry": polygon(x+10, 0, 2)},
                            {"id": "fixture-miss", "geometry": polygon(100)}])
                key = zone, source
                self.docs[key] = dict(schema=1, source=source, scope=scope,
                                      generation=self.generation, revision=rev,
                                      crs="EPSG:3006", records=records)
                self.expected[key] = FixturePin(source, scope, self.generation, rev, 100,
                                                True, True, "0"*64)
                self.pin(key)

    def pin(self, key, raw=None):
        # Synthetic externally expected inputs fixed before observed input.
        raw = json.dumps(self.docs[key], allow_nan=True).encode() if raw is None else raw
        pin = replace(self.expected[key], sha256=hashlib.sha256(raw).hexdigest())
        self.expected[key] = pin
        self.observed[key] = FixtureInput(replace(pin), raw)

    def run(self):
        return match_fixture_handoff(generation=self.generation, own_scope=self.scopes["own"],
                                     adjacent_scope=self.scopes["adjacent"],
                                     earliest=90, latest=110,
                                     expected=self.expected, observed=self.observed)


def layer(result, zone="own", source="planned"):
    return result["zones"][zone]["layers"][source]


class DecodeAndBindingTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def test_exact_verified_bytes_reach_matcher(self):
        with patch("scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = self.f.run()
        self.assertEqual(matcher.call_count, 4)
        own = matcher.call_args_list[0].args
        self.assertEqual(own[0], self.f.docs["own", "property"]["records"])
        self.assertEqual(own[1], self.f.docs["own", "planned"]["records"])
        self.assertEqual(result["status"], "fixture_matched")
        self.assertFalse(result["absence_verified"])
        self.assertFalse(result["live_authorized"])

    def test_mutated_bytes_not_dispatched(self):
        key = ("own", "planned")
        self.f.observed[key] = replace(self.f.observed[key], payload=b"changed")
        with patch("scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = self.f.run()
        self.assertEqual(matcher.call_count, 3)
        self.assertEqual(layer(result)["reason"], "handoff_not_eligible")

    def test_envelope_scope_crs_source_generation_and_revision(self):
        key = ("own", "planned")
        original = self.f.docs[key].copy()
        for field, value in (("scope", "b"*64), ("crs", "EPSG:4326"),
                             ("source", "completed"), ("generation", "9"*40),
                             ("revision", "3"*40), ("schema", True)):
            with self.subTest(field=field):
                self.f.docs[key] = original | {field: value}
                self.f.pin(key)
                with patch("scripts.property_snapshot_match._match", return_value={}) as matcher:
                    self.assertEqual(layer(self.f.run())["reason"], "invalid_fixture_payload_or_scope")
                self.assertEqual(matcher.call_count, 3)

    def test_malformed_and_duplicate_json(self):
        key = ("own", "planned")
        valid = json.dumps(self.f.docs[key]).encode()
        duplicate = valid.replace(b'"crs": "EPSG:3006"', b'"crs": "EPSG:4326", "crs": "EPSG:3006"')
        self.assertNotEqual(duplicate, valid)
        for raw in (b"\xff", b"{", duplicate, b'{"a":NaN}'):
            with self.subTest(raw=raw):
                self.f.pin(key, raw)
                with patch("scripts.property_snapshot_match._match", return_value={}):
                    self.assertEqual(layer(self.f.run())["status"], "unknown")

    def test_structure_and_geometry_limits(self):
        key = ("own", "planned")
        for geometry in ({"type":"Point", "coordinates":[0,0]},
                         {"type":"Polygon", "coordinates":[[[0,0],[1,0],[1,1],[0,2]]]},
                         {"type":"Polygon", "coordinates":[[[0,0,0],[1,0,0],[1,1,0],[0,0,0]]]},
                         polygon(float("inf")), polygon(10_000_001)):
            with self.subTest(geometry=geometry):
                self.f.docs[key]["records"][0]["geometry"] = geometry
                self.f.pin(key)
                with patch("scripts.property_snapshot_match._match", return_value={}):
                    self.assertEqual(layer(self.f.run())["status"], "unknown")
        self.f.docs[key]["records"] = [{"id":f"fixture-{i}", "geometry":polygon()} for i in range(65)]
        self.f.pin(key)
        with patch("scripts.property_snapshot_match._match", return_value={}):
            self.assertEqual(layer(self.f.run())["status"], "unknown")

    def test_property_missing_blocks_both_layers_only_in_scope(self):
        del self.f.observed["own", "property"]
        with patch("scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = self.f.run()
        self.assertEqual(matcher.call_count, 2)
        self.assertEqual(layer(result, source="completed")["status"], "unknown")
        self.assertEqual(layer(result, "adjacent")["status"], "fixture_matched")

    def test_cross_scope_duplicate_property_reference(self):
        key = ("adjacent", "property")
        self.f.docs[key]["records"][0]["reference"] = "fixture-ref-own"
        self.f.pin(key)
        with patch("scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = self.f.run()
        self.assertEqual(matcher.call_count, 2)
        self.assertEqual(layer(result, "adjacent")["status"], "unknown")

    def test_matcher_failure_no_payload_or_false_negative(self):
        with patch("scripts.property_snapshot_match._match",
                   side_effect=[RuntimeError("private detail"), {}, {}, {}]):
            result = self.f.run()
        self.assertEqual(layer(result)["reason"], "fixture_match_failed")
        self.assertEqual(layer(result)["presence"], "unknown")
        self.assertNotIn("private detail", str(result))
        self.assertEqual(layer(result, source="completed")["status"], "fixture_matched")


class ActualMatcherTests(unittest.TestCase):
    def test_actual_match_hit_touch_miss_and_empty(self):
        f = Fixture()
        f.docs["own", "completed"]["records"] = []
        f.pin(("own", "completed"))
        r = f.run()
        self.assertEqual(r["status"], "fixture_matched")
        for zone in ("own", "adjacent"):
            self.assertEqual(layer(r, zone)["evidence"]["status_counts"],
                             {"matched": 1, "boundary_touch_only": 1, "unmatched": 1})
        self.assertEqual(layer(r, source="completed")["evidence"]["status_counts"], {})
        self.assertEqual(layer(r, source="completed")["presence"], "unknown")

    def test_actual_invalid_topology_and_independent_layer(self):
        f = Fixture()
        key = ("own", "planned")
        f.docs[key]["records"][0]["geometry"] = {"type":"Polygon",
            "coordinates":[[[0,0],[10,10],[0,10],[10,0],[0,0]]]}
        f.pin(key)
        r = f.run()
        self.assertEqual(layer(r)["reason"], "fixture_match_failed")
        self.assertEqual(layer(r, source="completed")["status"], "fixture_matched")
        self.assertEqual(layer(r, "adjacent")["status"], "fixture_matched")

    def test_actual_multi_reference_preserved_for_review(self):
        f = Fixture()
        key = ("adjacent", "property")
        f.docs[key]["records"].append({"id":"fixture-extra", "reference":"fixture-extra-ref",
                                       "geometry":polygon(10)})
        f.pin(key)
        r = f.run()
        self.assertEqual(layer(r, "adjacent")["evidence"]["status_counts"]["multiple_matches_review"], 1)
        self.assertFalse(r["absence_verified"])


def neighbor_run(f, reference="fixture-ref-own"):
    from scripts.property_snapshot_match import match_neighbor_fixture_handoff
    return match_neighbor_fixture_handoff(
        expected_reference=reference, generation=f.generation,
        own_scope=f.scopes["own"], adjacent_scope=f.scopes["adjacent"],
        earliest=90, latest=110, expected=f.expected, observed=f.observed)


def add_neighbor(f, label, geometry):
    key = ("adjacent", "property")
    f.docs[key]["records"].append({"id": "fixture-" + label,
                                   "reference": "fixture-ref-" + label,
                                   "geometry": geometry})
    f.pin(key)


class NeighborBindingTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def test_expected_own_reference_is_independent(self):
        with patch("scripts.property_snapshot_match._match") as matcher, patch(
                "scripts.property_snapshot_match._classify_neighbors") as classify:
            result = neighbor_run(self.f, "fixture-wrong")
        self.assertEqual(result["reason"], "own_reference_unverified")
        matcher.assert_not_called()
        classify.assert_not_called()

    def test_own_payload_mutation_blocks_membership_and_matching(self):
        key = ("own", "property")
        self.f.observed[key] = replace(self.f.observed[key], payload=b"changed")
        with patch("scripts.property_snapshot_match._match") as matcher, patch(
                "scripts.property_snapshot_match._classify_neighbors") as classify:
            self.assertEqual(neighbor_run(self.f)["status"], "blocked")
        matcher.assert_not_called()
        classify.assert_not_called()

    def test_only_shared_boundary_selected_and_review_remains_partial(self):
        add_neighbor(self.f, "point", polygon(10, 10))
        add_neighbor(self.f, "overlap", polygon(5, 5))
        add_neighbor(self.f, "outside", polygon(100))
        hits = [{"reference": "fixture-ref-adjacent", "relation": "shared_boundary"},
                {"reference": "fixture-ref-point", "relation": "point_contact"},
                {"reference": "fixture-ref-overlap", "relation": "overlap_review"}]
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status": "complete", "hits": hits}) as classify, patch(
                "scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = neighbor_run(self.f)
        self.assertEqual(classify.call_args.args[1], self.f.docs["own", "property"]["records"])
        self.assertEqual(classify.call_args.args[2], self.f.docs["adjacent", "property"]["records"])
        self.assertEqual(result["neighbor_membership"]["relation_counts"]["outside"], 1)
        self.assertEqual(result["neighbor_membership"]["status"], "review_required")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(matcher.call_count, 4)
        for call in matcher.call_args_list[2:]:
            self.assertEqual([r["reference"] for r in call.args[0]], ["fixture-ref-adjacent"])
        self.assertFalse(result["coverage_verified"])
        self.assertFalse(result["absence_verified"])

    def test_missing_adjacent_does_not_suppress_own(self):
        del self.f.observed["adjacent", "property"]
        with patch("scripts.property_snapshot_match._classify_neighbors") as classify, patch(
                "scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = neighbor_run(self.f)
        classify.assert_not_called()
        self.assertEqual(matcher.call_count, 2)
        self.assertEqual(layer(result)["status"], "fixture_matched")
        self.assertEqual(layer(result, "adjacent")["presence"], "unknown")

    def test_malformed_classification_not_dispatched(self):
        for hits in ([{"reference":"fixture-foreign","relation":"shared_boundary"}],
                     [{"reference":"fixture-ref-adjacent","relation":"foreign"}]):
            with self.subTest(hits=hits), patch(
                    "scripts.property_snapshot_match._classify_neighbors",
                    return_value={"status":"complete","hits":hits}), patch(
                    "scripts.property_snapshot_match._match", return_value={}) as matcher:
                result = neighbor_run(self.f)
                self.assertEqual(result["neighbor_membership"]["status"], "unknown")
                self.assertEqual(matcher.call_count, 2)

    def test_no_selected_neighbors_never_absence(self):
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status":"complete","hits":[]}), patch(
                "scripts.property_snapshot_match._match", return_value={}) as matcher:
            result = neighbor_run(self.f)
        self.assertEqual(matcher.call_count, 2)
        self.assertEqual(layer(result, "adjacent")["presence"], "unknown")
        self.assertEqual(result["status"], "partial")


class ActualNeighborTests(unittest.TestCase):
    def test_shared_edge_point_overlap_and_distant(self):
        f = Fixture()
        add_neighbor(f, "point", polygon(10, 10))
        add_neighbor(f, "overlap", polygon(5, 5))
        add_neighbor(f, "outside", polygon(100))
        result = neighbor_run(f)
        self.assertEqual(result["neighbor_membership"]["relation_counts"],
                         {"shared_boundary":1,"point_contact":1,"overlap_review":1,
                          "nearby":0,"outside":1})
        self.assertEqual(layer(result, "adjacent")["evidence"]["parcel_feature_count"], 1)
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("fixture-ref-", str(result))

    def test_multicomponent_own_shared_boundary_on_second_area(self):
        f = Fixture()
        key = ("own", "property")
        f.docs[key]["records"].append({"id":"fixture-own-second",
                                      "reference":"fixture-ref-own",
                                      "geometry":polygon(30)})
        f.pin(key)
        key = ("adjacent","property")
        f.docs[key]["records"][0]["geometry"] = polygon(40)
        f.pin(key)
        result = neighbor_run(f)
        self.assertEqual(result["neighbor_membership"]["relation_counts"]["shared_boundary"], 1)
        self.assertEqual(layer(result)["evidence"]["parcel_feature_count"], 2)

    def test_cross_boundary_and_multiple_neighbor_references(self):
        f = Fixture()
        key = ("adjacent", "property")
        f.docs[key]["records"][0]["geometry"] = polygon(10, 0, 5)
        f.pin(key)
        add_neighbor(f, "upper", polygon(10, 5, 5))
        for zone in ("own", "adjacent"):
            key = (zone, "planned")
            f.docs[key]["records"] = [{"id":"fixture-cross","geometry":polygon(9,4,2)}]
            f.pin(key)
        result = neighbor_run(f)
        own = layer(result)
        near = layer(result, "adjacent")
        self.assertEqual(own["evidence"]["status_counts"], {"matched":1})
        self.assertEqual(near["evidence"]["status_counts"], {"multiple_matches_review":1})
        self.assertEqual([p["evidence"]["status_counts"] for p in near["properties"]],
                         [{"matched":1},{"matched":1}])
        self.assertEqual(near["presence"], "unknown")

    def test_invalid_neighbor_topology_preserves_own(self):
        f = Fixture()
        key = ("adjacent","property")
        f.docs[key]["records"][0]["geometry"] = {"type":"Polygon",
             "coordinates":[[[0,0],[10,10],[0,10],[10,0],[0,0]]]}
        f.pin(key)
        result = neighbor_run(f)
        self.assertEqual(result["neighbor_membership"]["status"], "unknown")
        self.assertEqual(layer(result)["status"], "fixture_matched")
        self.assertEqual(layer(result, "adjacent")["status"], "unknown")
