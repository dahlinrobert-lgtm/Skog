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
