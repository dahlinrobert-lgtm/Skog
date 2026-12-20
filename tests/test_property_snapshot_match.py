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


def independent_inventories(f):
    from scripts.property_snapshot_match import FixtureInventory
    # In this synthetic fixture the intended census exists before observation;
    # caller assertions would not suffice for a real source.
    return {key: FixtureInventory(pin, tuple(r["id"] for r in f.docs[key]["records"]), True)
            for key, pin in f.expected.items()}


def covered_run(f, inventories, **kwargs):
    from scripts.property_snapshot_match import match_covered_fixture_handoff
    args = dict(expected_reference="fixture-ref-own", generation=f.generation,
                own_scope=f.scopes["own"], adjacent_scope=f.scopes["adjacent"],
                as_of=110, max_age_by_source={"property":20,"planned":20,"completed":20},
                max_layer_skew=5, expected=f.expected, observed=f.observed,
                inventories=inventories)
    return match_covered_fixture_handoff(**(args | kwargs))


def set_observation(f, source, timestamp):
    for zone in f.scopes:
        key = zone, source
        f.expected[key] = replace(f.expected[key], observed_at=timestamp)
        f.observed[key] = replace(f.observed[key], pin=f.expected[key])


def mock_no_intersection(parcels, events, pin):
    count = len(events)
    return {"event_count":count,"parcel_feature_count":len(parcels),
            "status_counts":{"unmatched":count} if count else {}}


class CoveragePolicyTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def run_mock(self, inventories=None, **kw):
        if inventories is None:
            inventories = independent_inventories(self.f)
        hits = [{"reference":"fixture-ref-adjacent","relation":"shared_boundary"}]
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status":"complete","hits":hits}), patch(
                "scripts.property_snapshot_match._match", side_effect=mock_no_intersection):
            return covered_run(self.f, inventories, **kw)

    def test_complete_fixture_no_intersection_never_actual_absence(self):
        r = self.run_mock()
        self.assertEqual(layer(r)["fixture_outcome"], "no_intersection_in_complete_fixture_scope")
        self.assertEqual(layer(r)["properties"][0]["fixture_outcome"],
                         "no_intersection_in_complete_fixture_scope")
        self.assertEqual(layer(r)["presence"], "unknown")
        self.assertFalse(r["absence_verified"])
        self.assertFalse(r["coverage_verified"])
        self.assertEqual(r["decision"], "HOLD")
        self.assertEqual(r["zones"]["own"]["comparison_status"], "fixture_time_window_compatible")

    def test_missing_inventory_preserves_other_scope_and_layer(self):
        inv = independent_inventories(self.f)
        del inv["own","planned"]
        r = self.run_mock(inv)
        self.assertEqual(r["slot_status"]["own"]["planned"], "missing_inventory")
        self.assertEqual(layer(r)["fixture_outcome"], "unknown")
        self.assertEqual(layer(r, source="completed")["fixture_outcome"],
                         "no_intersection_in_complete_fixture_scope")
        self.assertEqual(layer(r, "adjacent")["status"], "fixture_matched")

    def test_inventory_identity_count_and_duplicate_mismatch(self):
        key = ("own","planned")
        inv = independent_inventories(self.f)
        original = inv[key]
        for change in (dict(record_ids=()),dict(record_ids=("fixture-hit","fixture-hit","fixture-miss")),
                       dict(record_ids=("fixture-hit","fixture-touch","fixture-other")),
                       dict(complete=False),dict(pin=self.f.expected["adjacent","planned"]),
                       dict(pin=replace(original.pin, observed_at=100.0)),
                       dict(pin=replace(original.pin, complete=1))):
            with self.subTest(change=change):
                inv[key] = replace(original, **change)
                r = self.run_mock(inv)
                self.assertEqual(r["slot_status"]["own"]["planned"], "inventory_unverified")
                self.assertEqual(layer(r)["fixture_outcome"], "unknown")

    def test_stale_future_and_exact_age_boundary(self):
        for timestamp, status in ((89,"stale_snapshot"),(111,"future_snapshot"),
                                  (90,"complete_fresh_fixture_slot")):
            with self.subTest(timestamp=timestamp):
                set_observation(self.f,"planned",timestamp)
                r = self.run_mock()
                self.assertEqual(r["slot_status"]["own"]["planned"],status)
                if timestamp != 90:
                    self.assertEqual(layer(r)["fixture_outcome"], "unknown")
                self.assertEqual(layer(r,source="completed")["status"], "fixture_matched")

    def test_independent_fresh_layers_skew_blocks_comparison_only(self):
        set_observation(self.f,"planned",94)
        r = self.run_mock()
        self.assertEqual(layer(r)["fixture_outcome"], "no_intersection_in_complete_fixture_scope")
        self.assertEqual(r["zones"]["own"]["comparison_status"], "snapshot_time_skew")
        self.assertEqual(r["status"], "partial")
        self.assertEqual(r["zones"]["own"]["ongoing_harvest"], "unknown")

    def test_unqualified_property_blocks_neighbor_without_false_absence(self):
        inv = independent_inventories(self.f)
        del inv["adjacent","property"]
        r = self.run_mock(inv)
        self.assertEqual(layer(r,"adjacent")["fixture_outcome"],"unknown")
        self.assertEqual(layer(r)["status"],"fixture_matched")
        del inv["own","property"]
        r = self.run_mock(inv)
        self.assertEqual(r["status"],"blocked")
        self.assertFalse(r["absence_verified"])

    def test_incomplete_slot_and_mutated_bytes_not_matched(self):
        key = ("own","planned")
        self.f.expected[key] = replace(self.f.expected[key], complete=False)
        self.f.observed[key] = replace(self.f.observed[key],pin=self.f.expected[key])
        r = self.run_mock()
        self.assertEqual(r["slot_status"]["own"]["planned"],"incomplete_or_unreviewed")
        key = ("own","completed")
        self.f.observed[key] = replace(self.f.observed[key],payload=b"changed")
        r = self.run_mock()
        self.assertEqual(r["slot_status"]["own"]["completed"],"payload_mismatch")
        self.assertEqual(layer(r,source="completed")["fixture_outcome"],"unknown")

    def test_invalid_policy_and_foreign_inventory(self):
        for kw in (dict(as_of=True),dict(max_layer_skew=-1),dict(max_age_by_source={"planned":20})):
            self.assertEqual(self.run_mock(**kw)["reason"],"invalid_fixture_policy")
        inv=independent_inventories(self.f)
        inv["foreign","property"]=inv["own","property"]
        self.assertEqual(self.run_mock(inv)["reason"],"foreign_inventory_slot")

    def test_invalid_match_count_never_no_intersection(self):
        with patch("scripts.property_snapshot_match._match",return_value={
                "event_count":3,"parcel_feature_count":1,"status_counts":{"unmatched":2}}):
            r=covered_run(self.f,independent_inventories(self.f),adjacent_scope=None,
                expected={k:v for k,v in self.f.expected.items() if k[0]=="own"},
                observed={k:v for k,v in self.f.observed.items() if k[0]=="own"})
        # Foreign inventory must be rejected; then test the exact own-only request.
        self.assertEqual(r["reason"],"foreign_inventory_slot")
        with patch("scripts.property_snapshot_match._match",return_value={
                "event_count":3,"parcel_feature_count":1,"status_counts":{"unmatched":2}}):
            inv={k:v for k,v in independent_inventories(self.f).items() if k[0]=="own"}
            r=covered_run(self.f,inv,adjacent_scope=None,
                expected={k:v for k,v in self.f.expected.items() if k[0]=="own"},
                observed={k:v for k,v in self.f.observed.items() if k[0]=="own"})
        self.assertEqual(layer(r)["fixture_outcome"],"unknown")

    def test_neighbor_overlap_review_withholds_even_fixture_no_hit(self):
        add_neighbor(self.f,"overlap",polygon(5,5))
        hits=[{"reference":"fixture-ref-adjacent","relation":"shared_boundary"},
              {"reference":"fixture-ref-overlap","relation":"overlap_review"}]
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status":"complete","hits":hits}), patch(
                "scripts.property_snapshot_match._match",side_effect=mock_no_intersection):
            r=covered_run(self.f,independent_inventories(self.f))
        self.assertEqual(layer(r,"adjacent")["fixture_outcome"],"review_required")
        self.assertEqual(layer(r,"adjacent")["properties"][0]["fixture_outcome"],"review_required")
        self.assertEqual(r["status"],"partial")


class ActualCoverageTests(unittest.TestCase):
    def test_positive_boundary_and_empty_inventory(self):
        f=Fixture()
        f.docs["own","completed"]["records"]=[]
        f.pin(("own","completed"))
        f.docs["adjacent","completed"]["records"]=[{"id":"fixture-touch","geometry":polygon(20)}]
        f.pin(("adjacent","completed"))
        r=covered_run(f,independent_inventories(f))
        self.assertEqual(layer(r)["fixture_outcome"],"fixture_positive_intersection")
        self.assertEqual(layer(r,source="completed")["fixture_outcome"],
                         "no_intersection_in_complete_fixture_scope")
        self.assertEqual(layer(r,"adjacent","completed")["fixture_outcome"],
                         "fixture_boundary_contact_only")
        self.assertFalse(r["absence_verified"])

    def test_empty_observation_without_independent_census_is_unknown(self):
        f=Fixture()
        expected_inventory=independent_inventories(f)
        f.docs["own","planned"]["records"]=[]
        f.pin(("own","planned"))
        r=covered_run(f,expected_inventory)
        self.assertEqual(layer(r)["fixture_outcome"],"unknown")
        self.assertEqual(layer(r,source="completed")["fixture_outcome"],"fixture_positive_intersection")

    def test_multiple_neighbor_review_not_individual_no_hit(self):
        f=Fixture()
        key=("adjacent","property")
        f.docs[key]["records"][0]["geometry"]=polygon(10,0,5)
        f.pin(key)
        add_neighbor(f,"upper",polygon(10,5,5))
        key=("adjacent","planned")
        f.docs[key]["records"]=[{"id":"fixture-cross","geometry":polygon(9,4,2)}]
        f.pin(key)
        r=covered_run(f,independent_inventories(f))
        self.assertEqual(layer(r,"adjacent")["fixture_outcome"],"review_required")
        self.assertTrue(all(p["fixture_outcome"]=="review_required"
                            for p in layer(r,"adjacent")["properties"]))


def rotated_fixture(old, generation="4"*40):
    from copy import deepcopy
    f = deepcopy(old)
    f.generation = generation
    for key, doc in f.docs.items():
        doc["generation"] = generation
        rev = generation if key[1] == "property" else doc["revision"]
        doc["revision"] = rev
        f.expected[key] = replace(f.expected[key], generation=generation, revision=rev)
        f.pin(key)
    return f


def bundle(f):
    from scripts.property_snapshot_match import FixtureGenerationBundle
    return FixtureGenerationBundle(f.generation, f.expected, f.observed,
                                   independent_inventories(f))


def rehearse(old, new, **kw):
    from scripts.property_snapshot_match import rehearse_fixture_generation_switch
    pins = tuple(old.expected[z,"property"] for z in ("own","adjacent"))
    args = dict(predecessor=bundle(old),candidate=bundle(new),
                expected_active_pins=pins,observed_before_pins=pins,
                observed_after_pins=pins,candidate_predecessor_pins=pins,
                expected_reference="fixture-ref-own",own_scope=old.scopes["own"],
                adjacent_scope=old.scopes["adjacent"],as_of=110,
                max_age_by_source={"property":20,"planned":20,"completed":20},
                max_layer_skew=5)
    return rehearse_fixture_generation_switch(**(args | kw))


class RotationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.old = Fixture()
        self.new = rotated_fixture(self.old)

    def simulate(self, **kw):
        hits = [{"reference":"fixture-ref-adjacent","relation":"shared_boundary"}]
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status":"complete","hits":hits}), patch(
                "scripts.property_snapshot_match._match",side_effect=mock_no_intersection) as matcher:
            result = rehearse(self.old,self.new,**kw)
        return result, matcher.call_count

    def test_complete_rebinding_only_models_switch_and_silent_baseline(self):
        before = (self.old.observed.copy(),self.new.observed.copy())
        r, count = self.simulate()
        self.assertEqual(count,8)
        self.assertEqual(r["status"],"fixture_switch_eligible")
        self.assertEqual(r["modeled_selection"],"candidate")
        self.assertTrue(r["predecessor_fixture_qualified"])
        self.assertTrue(r["rebaseline_required"])
        self.assertFalse(r["comparison_eligible"])
        self.assertFalse(r["activation_performed"])
        self.assertFalse(r["pointer_write_performed"])
        self.assertFalse(r["live_authorized"])
        self.assertEqual(r["events_emitted"],0)
        self.assertEqual(before,(self.old.observed,self.new.observed))

    def test_incomplete_candidate_preserves_qualified_predecessor(self):
        del self.new.observed["own","planned"]
        r,_ = self.simulate()
        self.assertEqual(r["reason"],"candidate_fixture_unqualified")
        self.assertEqual(r["modeled_selection"],"predecessor")
        self.assertFalse(r["fixture_switch_eligible"])
        self.assertFalse(r["rebaseline_required"])

    def test_invalid_predecessor_never_switches_or_guesses(self):
        del self.old.observed["own","property"]
        r,count = self.simulate()
        self.assertEqual(count,0)
        self.assertEqual(r["reason"],"predecessor_fixture_unqualified")
        self.assertEqual(r["modeled_selection"],"unknown")

    def test_pointer_pin_mismatch_or_drift_no_match_dispatch(self):
        old_pins = tuple(self.old.expected[z,"property"] for z in ("own","adjacent"))
        new_pins = tuple(self.new.expected[z,"property"] for z in ("own","adjacent"))
        wrong_type = (replace(old_pins[0],observed_at=100.0), old_pins[1])
        for kw in (dict(observed_before_pins=new_pins),dict(observed_after_pins=new_pins),
                   dict(observed_after_pins=wrong_type),dict(expected_active_pins=old_pins[:1])):
            with self.subTest(kw=kw):
                r,count=self.simulate(**kw)
                self.assertEqual(count,0)
                self.assertEqual(r["reason"],"active_fixture_pin_mismatch_or_drift")

    def test_wrong_predecessor_link_blocks_candidate(self):
        r,count=self.simulate(candidate_predecessor_pins=tuple(
            self.new.expected[z,"property"] for z in ("own","adjacent")))
        self.assertEqual(count,4)
        self.assertEqual(r["reason"],"candidate_predecessor_mismatch")
        self.assertEqual(r["modeled_selection"],"predecessor")

    def test_reused_generation_and_unbound_old_snapshot(self):
        r,count=self.simulate(candidate=bundle(self.old))
        self.assertEqual(count,4)
        self.assertEqual(r["reason"],"invalid_or_reused_candidate_generation")
        self.new.observed["own","planned"]=self.old.observed["own","planned"]
        r,_=self.simulate()
        self.assertEqual(r["reason"],"candidate_fixture_unqualified")

    def test_same_revision_different_event_geometry_is_not_rebinding(self):
        key=("own","planned")
        self.new.docs[key]["records"][0]["geometry"]=polygon(500)
        self.new.pin(key)
        r,_=self.simulate()
        self.assertEqual(r["reason"],"source_snapshot_changed_during_fixture_rotation")
        self.assertFalse(r["fixture_switch_eligible"])
        self.assertEqual(r["events_emitted"],0)

    def test_snapshot_revision_and_time_must_not_change(self):
        for field in ("revision","observed_at"):
            with self.subTest(field=field):
                self.new=rotated_fixture(self.old)
                for zone in self.new.scopes:
                    key=zone,"planned"
                    if field=="revision":
                        self.new.docs[key]["revision"]="9"*40
                        self.new.expected[key]=replace(self.new.expected[key],revision="9"*40)
                    else:
                        self.new.expected[key]=replace(self.new.expected[key],observed_at=101)
                    self.new.pin(key)
                r,_=self.simulate()
                self.assertEqual(r["reason"],"source_snapshot_changed_during_fixture_rotation")

    def test_reordered_event_rows_same_snapshot_allowed(self):
        key=("own","planned")
        self.new.docs[key]["records"].reverse()
        self.new.pin(key)
        r,_=self.simulate()
        self.assertTrue(r["fixture_switch_eligible"])
        self.assertEqual(r["events_emitted"],0)


class ActualRotationTests(unittest.TestCase):
    def test_geometry_change_with_identical_events_is_silent_rebaseline(self):
        old=Fixture()
        new=rotated_fixture(old)
        new.docs["own","property"]["records"][0]["geometry"]=polygon(1000)
        new.docs["adjacent","property"]["records"][0]["geometry"]=polygon(1010)
        new.pin(("own","property"))
        new.pin(("adjacent","property"))
        # Same fixture event bytes (apart from generation envelope), changed parcel geometry.
        before=covered_run(old,independent_inventories(old))
        after=covered_run(new,independent_inventories(new))
        self.assertEqual(layer(before)["fixture_outcome"],"fixture_positive_intersection")
        self.assertEqual(layer(after)["fixture_outcome"],"no_intersection_in_complete_fixture_scope")
        r=rehearse(old,new)
        self.assertTrue(r["fixture_switch_eligible"])
        self.assertTrue(r["rebaseline_required"])
        self.assertEqual(r["events_emitted"],0)
        self.assertFalse(r["absence_verified"])

    def test_bad_candidate_topology_preserves_old(self):
        old=Fixture()
        new=rotated_fixture(old)
        new.docs["own","property"]["records"][0]["geometry"]={
            "type":"Polygon","coordinates":[[[0,0],[10,10],[0,10],[10,0],[0,0]]]}
        new.pin(("own","property"))
        r=rehearse(old,new)
        self.assertEqual(r["reason"],"candidate_fixture_unqualified")
        self.assertEqual(r["modeled_selection"],"predecessor")
        self.assertTrue(r["predecessor_fixture_qualified"])
