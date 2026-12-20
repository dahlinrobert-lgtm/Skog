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


# Test-only composition of the existing custody reader, CAS and match gates.
# The archive member below is JSON, NOT a real GPKG. The existing fake QA
# auditor is deliberately used; neither this bridge nor its baseline is an API.
class IntegratedRotationTests(unittest.TestCase):
    def setUp(self):
        from scripts.lantmateriet_pinned_activation import Predecessor
        from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare
        from tests.test_lantmateriet_active_version_reader import active
        self.store = VersionStore()
        self.old = Fixture()
        self.new = rotated_fixture(self.old)
        for zone, x in (("own", 1000), ("adjacent", 1010)):
            self.new.docs[zone, "property"]["records"][0]["geometry"] = polygon(x)
            self.new.pin((zone, "property"))
        self.old_approval = prepare(self.store, self.old.generation, raw=self.archive(self.old))
        self.old_pin = active(self.store, self.old_approval)
        self.predecessor = Predecessor(self.old.generation, self.old_pin.pointer_sha256,
                                       self.old_pin.pointer_etag)
        self.new_approval = prepare(self.store, self.new.generation, self.predecessor,
                                    raw=self.archive(self.new))
        self.store.writes.clear()
        self.store.reads.clear()
        self.baseline = None
        self.target_pin = None

    @staticmethod
    def archive(f):
        from tests.test_lantmateriet_pinned_version_custody import archive
        # Hex encoding preserves the exact bytes that the existing match gate
        # expects; payload is not regenerated from a parsed geometry.
        return archive(json.dumps({z: f.observed[z, "property"].payload.hex()
                                   for z in ("own", "adjacent")}, sort_keys=True).encode())

    def bind(self, package, approval, fixture):
        import io
        import zipfile
        from scripts.lantmateriet_pinned_activation import ActivationRejected, _json
        from scripts.property_snapshot_match import FixtureGenerationBundle
        if (approval.activation.delivery_id != fixture.generation
                or hashlib.sha256(package).hexdigest() != approval.package.sha256
                or len(package) != approval.package.size):
            raise ActivationRejected("test delivery binding mismatch")
        with zipfile.ZipFile(io.BytesIO(package)) as z:
            if z.namelist() != ["fixture.gpkg"] or z.infolist()[0].file_size > 4 * 1024 * 1024:
                raise ActivationRejected("test archive shape")
            decoded = _json(z.read("fixture.gpkg"))
        if set(decoded) != {"own", "adjacent"}:
            raise ActivationRejected("test scope binding mismatch")
        # Expected pins and event inputs are fixed independently in fixture;
        # never take property bytes from fixture.observed after the read.
        observed = {k:v for k,v in fixture.observed.items() if k[1] != "property"}
        for zone in ("own", "adjacent"):
            key = zone, "property"
            pin = fixture.expected[key]
            raw = bytes.fromhex(decoded[zone])
            if hashlib.sha256(raw).hexdigest() != pin.sha256:
                raise ActivationRejected("test property bytes mismatch")
            observed[key] = FixtureInput(pin, raw)
        return FixtureGenerationBundle(fixture.generation, fixture.expected.copy(),
                                       observed, independent_inventories(fixture))

    def active_bundle(self, pin, fixture):
        from scripts.lantmateriet_active_version_reader import read_active_version
        result = read_active_version(self.store, pin)
        return self.bind(result.package, result.pin.approval, fixture)

    @staticmethod
    def property_pins(b):
        return tuple(b.observed[z, "property"].pin for z in ("own", "adjacent"))

    def run_chain(self):
        from scripts.lantmateriet_active_version_reader import (
            ActiveReadPin, _read_approved_delivery,
        )
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        from scripts.lantmateriet_pinned_version_custody import (
            _VersionAdapter, _validate_approval, activate_version_pinned,
        )
        from scripts.property_snapshot_match import (
            rehearse_fixture_generation_switch, match_covered_fixture_handoff,
        )
        # First old observation, then separately verify exact staged target
        # versions via the same manifest/package reader, without a pointer read.
        previous = self.active_bundle(self.old_pin, self.old)
        a = self.new_approval
        if a.activation.predecessor != self.predecessor:
            raise ActivationRejected("test predecessor link mismatch")
        _validate_approval(self.store, a)
        raw, _ = _read_approved_delivery(_VersionAdapter(self.store, a), a)
        target = self.bind(raw, a, self.new)
        after = self.active_bundle(self.old_pin, self.old)
        pins = tuple(self.old.expected[z, "property"] for z in ("own", "adjacent"))
        kwargs = dict(expected_reference="fixture-ref-own", own_scope=self.old.scopes["own"],
                      adjacent_scope=self.old.scopes["adjacent"], as_of=110,
                      max_age_by_source={"property":20,"planned":20,"completed":20},
                      max_layer_skew=5)
        model = rehearse_fixture_generation_switch(
            predecessor=previous, candidate=target, expected_active_pins=pins,
            observed_before_pins=self.property_pins(previous),
            observed_after_pins=self.property_pins(after),
            candidate_predecessor_pins=pins, **kwargs)
        if not model["fixture_switch_eligible"]:
            return model
        # Exactly one existing in-memory CAS; any exception escapes, no
        # fallback/retry or baseline installation on ambiguous outcome.
        receipt = activate_version_pinned(self.store, a)
        target_pin = ActiveReadPin(a, receipt["pointer_sha256"], receipt["committed_etag"])
        confirmed = self.active_bundle(target_pin, self.new)
        result = match_covered_fixture_handoff(
            generation=confirmed.generation, expected=confirmed.expected,
            observed=confirmed.observed, inventories=confirmed.inventories, **kwargs)
        if result["status"] != "fixture_matched":
            raise ActivationRejected("test post-commit fixture unqualified")
        # In-memory, test-only baseline receipt recording the exact generation,
        # package, pointer and snapshot pins. No change detector/publication.
        self.baseline = (confirmed.generation, a.package, target_pin,
                         tuple(sorted(confirmed.expected.items())))
        self.target_pin = target_pin
        return model

    def simulate(self):
        hits = [{"reference":"fixture-ref-adjacent","relation":"shared_boundary"}]
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status":"complete","hits":hits}), patch(
                "scripts.property_snapshot_match._match",side_effect=mock_no_intersection):
            return self.run_chain()

    def test_exact_custody_gate_cas_readback_and_silent_baseline(self):
        from tests.test_lantmateriet_pinned_version_custody import POINTER
        history = self.store.versions.copy()
        r = self.simulate()
        self.assertTrue(r["rebaseline_required"])
        self.assertEqual(r["events_emitted"], 0)
        self.assertFalse(r["comparison_eligible"])
        self.assertEqual(self.store.writes, [(POINTER, self.old_pin.pointer_etag)])
        self.assertEqual(self.store.versions, history)
        self.assertEqual(self.baseline[0], self.new.generation)
        self.assertEqual(self.baseline[1], self.new_approval.package)
        self.assertEqual(dict(self.baseline[3]), self.new.expected)
        self.assertFalse(r["live_authorized"])

    def test_old_inflight_reader_finishes_across_fake_cas(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        def interleave(name, value):
            self.store.override = None
            self.assertTrue(self.simulate()["fixture_switch_eligible"])
            return value
        self.store.override = interleave
        old_result = self.active_bundle(self.old_pin, self.old)
        self.assertEqual(old_result.observed["own","property"], self.old.observed["own","property"])
        self.assertEqual(self.active_bundle(self.target_pin,self.new).observed["own","property"],
                         self.new.observed["own","property"])
        with self.assertRaises(ActivationRejected):
            self.active_bundle(self.old_pin,self.old)
        self.assertEqual(len(self.store.writes),1)

    def test_source_change_withholds_before_cas(self):
        self.new.docs["own","planned"]["records"][0]["geometry"] = polygon(500)
        self.new.pin(("own","planned"))
        r = self.simulate()
        self.assertEqual(r["reason"],"source_snapshot_changed_during_fixture_rotation")
        self.assertEqual(self.store.writes,[])
        self.assertIsNone(self.baseline)

    def test_self_consistent_wrong_package_cannot_replace_expected_fixture(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        from tests.test_lantmateriet_pinned_version_custody import prepare
        self.new_approval = prepare(self.store, self.new.generation, self.predecessor,
                                    raw=self.archive(self.old))
        with self.assertRaisesRegex(ActivationRejected,"test property bytes mismatch"):
            self.simulate()
        self.assertEqual(self.store.writes,[])
        self.assertIsNone(self.baseline)

    def test_deleted_candidate_version_never_follows_latest(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        p = self.new_approval.package
        self.store.put_version(p.name, self.archive(self.new))
        del self.store.versions[p.scope,p.name,p.version_id]
        with self.assertRaises(ActivationRejected):
            self.simulate()
        self.assertEqual(self.store.writes,[])
        self.assertIsNone(self.baseline)

    def test_pointer_epoch_changes_before_model_no_cas(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        from tests.test_lantmateriet_pinned_version_custody import POINTER
        def drift(name, value):
            if name == self.new_approval.package.name:
                self.store.put(POINTER,self.store.store[POINTER].raw)
            return value
        self.store.override = drift
        with self.assertRaises(ActivationRejected):
            self.simulate()
        self.assertEqual(self.store.writes,[])
        self.assertIsNone(self.baseline)

    def test_competing_cas_never_retries_or_rebaselines(self):
        from scripts.lantmateriet_pinned_activation import ActivationConflict
        from tests.test_lantmateriet_pinned_version_custody import POINTER
        self.store.before_write = lambda: self.store.put(POINTER,b"fixture-winner")
        with self.assertRaises(ActivationConflict):
            self.simulate()
        self.assertEqual(len(self.store.writes),1)
        self.assertEqual(self.store.store[POINTER].raw,b"fixture-winner")
        self.assertIsNone(self.baseline)

    def test_unknown_commit_no_retry_or_baseline(self):
        from scripts.lantmateriet_pinned_activation import ActivationOutcomeUnknown
        self.store.unknown = True
        with self.assertRaises(ActivationOutcomeUnknown):
            self.simulate()
        self.assertEqual(len(self.store.writes),1)
        self.assertIsNone(self.baseline)
        self.assertIsNone(self.target_pin)

    def test_postcommit_version_loss_no_baseline_even_after_successful_cas(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        p = self.new_approval.package
        self.store.after_write = lambda: self.store.versions.pop((p.scope,p.name,p.version_id))
        with self.assertRaises(ActivationRejected):
            self.simulate()
        self.assertEqual(len(self.store.writes),1)
        self.assertIsNone(self.baseline)


class ActualIntegratedRotationTests(unittest.TestCase):
    def test_actual_matcher_changed_geometry_silent_after_fake_cas(self):
        case = IntegratedRotationTests()
        case.setUp()
        before = case.active_bundle(case.old_pin,case.old)
        # Match only bytes passed through the reader, not original fixture dict.
        r = covered_run(case.old, before.inventories, observed=before.observed)
        self.assertEqual(layer(r)["fixture_outcome"],"fixture_positive_intersection")
        model = case.run_chain()
        self.assertTrue(model["fixture_switch_eligible"])
        self.assertTrue(model["rebaseline_required"])
        self.assertEqual(model["events_emitted"],0)
        after = case.active_bundle(case.target_pin,case.new)
        r = covered_run(case.new, after.inventories, observed=after.observed)
        self.assertEqual(layer(r)["fixture_outcome"],"no_intersection_in_complete_fixture_scope")
        self.assertFalse(r["absence_verified"])
        self.assertEqual(case.baseline[0],case.new.generation)
        self.assertEqual(len(case.store.writes),1)


def history_run(f, history=(), head=None, **kw):
    from scripts.property_snapshot_match import rehearse_fixture_snapshot_history
    return rehearse_fixture_snapshot_history(**(
        dict(bundle=bundle(f), history=history, expected_head_sha256=head,
             expected_reference="fixture-ref-own", own_scope=f.scopes["own"],
             adjacent_scope=f.scopes["adjacent"], as_of=110,
             max_age_by_source={"property":20,"planned":20,"completed":20},
             max_layer_skew=5) | kw))


def refresh_source(f, source="planned", revision="8"*40, timestamp=101):
    for zone in f.scopes:
        key = zone, source
        f.docs[key]["revision"] = revision
        f.expected[key] = replace(f.expected[key], revision=revision, observed_at=timestamp)
        f.pin(key)


class SnapshotHistoryTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def simulate(self, *args, **kw):
        hits = [{"reference":"fixture-ref-adjacent","relation":"shared_boundary"}]
        with patch("scripts.property_snapshot_match._classify_neighbors",
                   return_value={"status":"complete","hits":hits}), patch(
                "scripts.property_snapshot_match._match",side_effect=mock_no_intersection):
            return history_run(self.f,*args,**kw)

    def baseline(self):
        r = self.simulate()
        self.assertEqual(r["status"],"silent_baseline")
        return (r["checkpoint"],), r["checkpoint_sha256"]

    def test_silent_initial_baseline_and_exact_replay(self):
        h, head = self.baseline()
        self.assertNotIn(b"fixture-hit", h[0])
        self.assertNotIn(b"coordinates", h[0])
        r = self.simulate(h,head)
        self.assertEqual(r["status"],"unchanged")
        self.assertIsNone(r["checkpoint"])
        self.assertEqual(r["events_emitted"],0)

    def test_complete_refresh_counts_and_restart_from_exact_bytes(self):
        import tempfile
        from pathlib import Path
        h, head = self.baseline()
        key = "own","planned"
        records = self.f.docs[key]["records"]
        records[0]["geometry"] = polygon(500)
        records.pop()
        records.append({"id":"fixture-new","geometry":polygon(3,3,2)})
        refresh_source(self.f)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"checkpoint.json"
            p.write_bytes(h[0])
            r = self.simulate((p.read_bytes(),),head)
        self.assertEqual(r["status"],"fixture_refresh")
        self.assertEqual(r["source_counts"]["own/planned"],
                         {"added_source_records":1,"changed_source_records":1,"missing_source_records":1})
        self.assertEqual(r["source_counts"]["own/completed"],
                         {"added_source_records":0,"changed_source_records":0,"missing_source_records":0})
        self.assertEqual(r["events_emitted"],0)
        self.assertFalse(r["absence_verified"])
        self.assertEqual(self.simulate(h+(r["checkpoint"],),r["checkpoint_sha256"])["status"],"unchanged")

    def test_partial_or_stale_never_proposes_checkpoint(self):
        h, head = self.baseline()
        refresh_source(self.f)
        inv = independent_inventories(self.f)
        del inv["own","planned"]
        r = self.simulate(h,head,bundle=replace(bundle(self.f),inventories=inv))
        self.assertEqual(r["reason"],"fixture_snapshot_unqualified")
        self.assertIsNone(r["checkpoint"])
        r = self.simulate(h,head,as_of=200)
        self.assertIsNone(r["checkpoint"])
        self.assertEqual(r["source_counts"],{})

    def test_corruption_rollback_and_missing_head_rejected(self):
        h, head = self.baseline()
        refresh_source(self.f)
        r = self.simulate(h,head)
        chain = h+(r["checkpoint"],)
        new_head = r["checkpoint_sha256"]
        for history, expected in (((),new_head),(h,new_head),(chain,head),
                                  ((h[0]+b" ",chain[1]),new_head),
                                  ((chain[1],),new_head),(h,None)):
            with self.subTest(history_len=len(history),expected=expected):
                out = self.simulate(history,expected)
                self.assertEqual(out["status"],"blocked")
                self.assertIsNone(out["checkpoint"])

    def test_same_revision_rebinding_time_or_geometry_rejected(self):
        h, head = self.baseline()
        self.f.docs["own","planned"]["records"][0]["geometry"] = polygon(500)
        refresh_source(self.f,revision="2"*40,timestamp=101)
        r = self.simulate(h,head)
        self.assertEqual(r["reason"],"source_revision_or_time_not_advanced")
        self.assertIsNone(r["checkpoint"])

    def test_older_revision_replay_with_new_timestamp_rejected(self):
        h, head = self.baseline()
        refresh_source(self.f)
        r = self.simulate(h,head)
        refresh_source(self.f,revision="2"*40,timestamp=102)
        r = self.simulate(h+(r["checkpoint"],),r["checkpoint_sha256"])
        self.assertEqual(r["reason"],"source_revision_or_time_not_advanced")

    def test_generation_or_same_generation_property_change_requires_rebaseline(self):
        h, head = self.baseline()
        self.f.docs["own","property"]["records"][0]["geometry"] = polygon(1)
        self.f.pin(("own","property"))
        r = self.simulate(h,head)
        self.assertEqual(r["reason"],"property_pin_changed_rebaseline_required")
        self.f = rotated_fixture(self.f)
        r = self.simulate(h,head)
        self.assertEqual(r["reason"],"invalid_history_chain_or_context")
        self.assertIsNone(r["checkpoint"])

    def test_new_revision_with_nonadvancing_time_rejected(self):
        h, head = self.baseline()
        refresh_source(self.f,timestamp=100)
        r = self.simulate(h,head)
        self.assertEqual(r["reason"],"source_revision_or_time_not_advanced")

    def test_checkpoint_history_cap_no_truncation(self):
        from scripts.property_snapshot_match import MAX_HISTORY_ENTRIES
        h, head = self.baseline()
        for i in range(1, MAX_HISTORY_ENTRIES):
            refresh_source(self.f,revision=f"{100+i:040x}",timestamp=100+i)
            r = self.simulate(h,head,as_of=116,max_layer_skew=20)
            self.assertEqual(r["status"],"fixture_refresh")
            h, head = h+(r["checkpoint"],), r["checkpoint_sha256"]
        refresh_source(self.f,revision="f"*40,timestamp=116)
        r = self.simulate(h,head,as_of=116,max_layer_skew=20)
        self.assertEqual(r["reason"],"history_capacity_reached")
        self.assertIsNone(r["checkpoint"])


class ActualSnapshotHistoryTests(unittest.TestCase):
    def test_actual_matcher_same_generation_refresh_no_alert(self):
        f = Fixture()
        first = history_run(f)
        self.assertEqual(first["status"],"silent_baseline")
        f.docs["own","planned"]["records"][0]["geometry"] = polygon(500)
        refresh_source(f)
        result = history_run(f,(first["checkpoint"],),first["checkpoint_sha256"])
        self.assertEqual(result["status"],"fixture_refresh")
        self.assertEqual(result["source_counts"]["own/planned"]["changed_source_records"],1)
        self.assertEqual(result["events_emitted"],0)
        self.assertFalse(result["customer_publication"])


def rebaseline_args(old, new, history, head):
    pins = tuple(old.expected[z,"property"] for z in ("own","adjacent"))
    return dict(predecessor=bundle(old), candidate=bundle(new), history=history,
                expected_head_sha256=head, expected_active_pins=pins,
                observed_before_pins=pins, observed_after_pins=pins,
                candidate_predecessor_pins=pins, expected_reference="fixture-ref-own",
                own_scope=old.scopes["own"], adjacent_scope=old.scopes["adjacent"],
                as_of=110, max_age_by_source={"property":20,"planned":20,"completed":20},
                max_layer_skew=5)


class HistoryRebaselineTests(unittest.TestCase):
    def setUp(self):
        self.old = Fixture()
        hits = [{"reference":"fixture-ref-adjacent","relation":"shared_boundary"}]
        for target, options in (
            ("_classify_neighbors", dict(return_value={"status":"complete","hits":hits})),
            ("_match", dict(side_effect=mock_no_intersection))):
            patcher = patch("scripts.property_snapshot_match."+target, **options)
            patcher.start()
            self.addCleanup(patcher.stop)
        first = history_run(self.old)
        refresh_source(self.old)
        second = history_run(self.old,(first["checkpoint"],),first["checkpoint_sha256"])
        self.history = (first["checkpoint"],second["checkpoint"])
        self.head = second["checkpoint_sha256"]
        self.new = rotated_fixture(self.old)
        for z,x in (("own",1000),("adjacent",1010)):
            self.new.docs[z,"property"]["records"][0]["geometry"] = polygon(x)
            self.new.pin((z,"property"))

    def inputs(self, **kw):
        return rebaseline_args(self.old,self.new,self.history,self.head) | kw

    def propose(self, **kw):
        from scripts.property_snapshot_match import rehearse_fixture_history_rebaseline
        return rehearse_fixture_history_rebaseline(**self.inputs(**kw))

    def verify(self, transition, checkpoint, expected, **kw):
        from scripts.property_snapshot_match import verify_fixture_history_rebaseline
        return verify_fixture_history_rebaseline(
            observed_transition=transition, observed_checkpoint=checkpoint,
            expected_transition_sha256=expected, **self.inputs(**kw))

    def test_silent_proposal_links_exact_old_head_and_new_genesis(self):
        before = self.history
        r = self.propose()
        self.assertEqual(r["status"],"silent_rebaseline_proposed")
        link = json.loads(r["transition"])
        self.assertEqual(link["predecessor_head_sha256"],self.head)
        self.assertEqual(link["predecessor_entries"],2)
        self.assertEqual(link["candidate_genesis_sha256"],r["checkpoint_sha256"])
        self.assertEqual(link["predecessor_generation"],self.old.generation)
        self.assertEqual(link["candidate_generation"],self.new.generation)
        self.assertEqual(json.loads(r["checkpoint"])["sequence"],1)
        self.assertEqual(history_run(self.new,(r["checkpoint"],),r["checkpoint_sha256"])["status"],
                         "unchanged")
        self.assertEqual(self.history,before)
        self.assertEqual(r["events_emitted"],0)
        self.assertFalse(r["comparison_eligible"])
        self.assertEqual(r["source_counts"],{})

    def test_uncommitted_refresh_cannot_be_used_as_predecessor(self):
        refresh_source(self.old,revision="9"*40,timestamp=102)
        self.new = rotated_fixture(self.old)
        r = self.propose()
        self.assertEqual(r["reason"],"predecessor_history_not_exact")
        self.assertIsNone(r["checkpoint"])

    def test_truncated_history_wrong_anchor_or_no_history_blocks(self):
        for history, head in (((),None),(self.history[:1],self.head),
                              (self.history,"0"*64),
                              ((self.history[0]+b" ",self.history[1]),self.head)):
            with self.subTest(history_len=len(history),head=head):
                r = self.propose(history=history,expected_head_sha256=head)
                self.assertEqual(r["status"],"blocked")
                self.assertIsNone(r["transition"])

    def test_changed_source_snapshot_or_pointer_cannot_rebaseline(self):
        r = self.propose(observed_after_pins=tuple(
            self.new.expected[z,"property"] for z in ("own","adjacent")))
        self.assertEqual(r["reason"],"generation_switch_unqualified")
        self.new.docs["own","planned"]["records"][0]["geometry"]=polygon(500)
        self.new.pin(("own","planned"))
        r = self.propose()
        self.assertEqual(r["reason"],"generation_switch_unqualified")
        self.assertIsNone(r["checkpoint"])

    def test_incomplete_candidate_blocks_and_old_chain_remains(self):
        del self.new.observed["own","completed"]
        r = self.propose()
        self.assertEqual(r["reason"],"generation_switch_unqualified")
        self.assertEqual(history_run(self.old,self.history,self.head)["status"],"unchanged")

    def test_pair_readback_and_repeated_verification_never_emit_checkpoint(self):
        r = self.propose()
        for _ in range(2):
            v = self.verify(r["transition"],r["checkpoint"],r["transition_sha256"])
            self.assertTrue(v["pair_verified"])
            self.assertIsNone(v["checkpoint"])
            self.assertEqual(v["events_emitted"],0)
            self.assertFalse(v["comparison_eligible"])
        self.assertEqual(self.verify(None,None,r["transition_sha256"])["status"],"pair_not_observed")

    def test_partial_tampered_pair_or_wrong_pin_never_verified(self):
        r = self.propose()
        t,c,d = r["transition"],r["checkpoint"],r["transition_sha256"]
        for pair in ((t,None,d),(None,c,d),(t+b" ",c,d),(t,c+b" ",d),
                     (t,c,"0"*64),(t,c,None),(t,self.history[-1],d)):
            with self.subTest(pair_types=tuple(type(x).__name__ for x in pair)):
                v = self.verify(*pair)
                self.assertFalse(v["pair_verified"])
                self.assertEqual(v["status"],"blocked")
                self.assertIsNone(v["checkpoint"])

    def test_new_generation_refresh_does_not_compare_old_geometry(self):
        r = self.propose()
        refresh_source(self.new,revision="9"*40,timestamp=102)
        out = history_run(self.new,(r["checkpoint"],),r["checkpoint_sha256"])
        self.assertEqual(out["status"],"fixture_refresh")
        self.assertTrue(all(not any(c.values()) for c in out["source_counts"].values()))
        self.assertEqual(out["events_emitted"],0)

    def test_process_exit_before_and_after_sqlite_commit_reopens_exact_pair(self):
        # Test-only temporary SQLite transaction; NOT a production storage
        # adapter. Child exits without Python cleanup at three boundaries.
        import sqlite3
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        r = self.propose()
        child = """
import json, os, sqlite3, sys
p=json.load(sys.stdin)
db=sqlite3.connect(sys.argv[1])
db.execute("BEGIN IMMEDIATE")
db.execute("INSERT INTO pair VALUES (?,?)",("transition",bytes.fromhex(p["transition"])))
if sys.argv[2]=="after_transition":
    os._exit(17)
db.execute("INSERT INTO pair VALUES (?,?)",("checkpoint",bytes.fromhex(p["checkpoint"])))
if sys.argv[2]=="before_commit":
    os._exit(17)
db.commit()
os._exit(18)
"""
        for boundary, code in (("after_transition",17),("before_commit",17),("after_commit",18)):
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"fixture.db"
                db = sqlite3.connect(path)
                db.execute("CREATE TABLE old_history (seq INTEGER PRIMARY KEY, raw BLOB NOT NULL)")
                db.execute("CREATE TABLE pair (slot TEXT PRIMARY KEY, raw BLOB NOT NULL)")
                db.executemany("INSERT INTO old_history VALUES (?,?)", enumerate(self.history,1))
                db.commit()
                db.close()
                run = subprocess.run([sys.executable,"-I","-c",child,str(path),boundary],
                                     input=json.dumps({"transition":r["transition"].hex(),
                                                       "checkpoint":r["checkpoint"].hex()}),
                                     text=True,capture_output=True,timeout=10)
                self.assertEqual(run.returncode,code,run.stderr)
                db = sqlite3.connect(path)
                try:
                    old = tuple(x[0] for x in db.execute("SELECT raw FROM old_history ORDER BY seq"))
                    pair = dict(db.execute("SELECT slot,raw FROM pair"))
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                finally:
                    db.close()
                self.assertEqual(old,self.history)
                if boundary=="after_commit":
                    self.assertEqual(set(pair),{"transition","checkpoint"})
                else:
                    self.assertEqual(pair,{})
                result = self.verify(pair.get("transition"),pair.get("checkpoint"),
                                     r["transition_sha256"],history=old)
                self.assertEqual(result["pair_verified"],boundary=="after_commit")
                self.assertIsNone(result["checkpoint"])
                self.assertEqual(result["events_emitted"],0)


class ActualHistoryRebaselineTests(unittest.TestCase):
    def test_actual_matcher_changed_property_geometry_rebaseline_pair(self):
        from scripts.property_snapshot_match import (
            rehearse_fixture_history_rebaseline, verify_fixture_history_rebaseline,
        )
        old = Fixture()
        initial = history_run(old)
        new = rotated_fixture(old)
        for z,x in (("own",1000),("adjacent",1010)):
            new.docs[z,"property"]["records"][0]["geometry"] = polygon(x)
            new.pin((z,"property"))
        args = rebaseline_args(old,new,(initial["checkpoint"],),initial["checkpoint_sha256"])
        r = rehearse_fixture_history_rebaseline(**args)
        self.assertEqual(r["status"],"silent_rebaseline_proposed")
        v = verify_fixture_history_rebaseline(observed_transition=r["transition"],
                observed_checkpoint=r["checkpoint"],expected_transition_sha256=r["transition_sha256"],
                **args)
        self.assertTrue(v["pair_verified"])
        self.assertEqual(v["events_emitted"],0)
        self.assertFalse(v["live_authorized"])


# Test-only composition. The pointer CAS and SQLite transaction are separate,
# NOT distributed atomic commit. No production recovery/activation API.
class LinkedHistoryRotationFixture:
    def __init__(self, path):
        import sqlite3
        self.path = path
        self.case = IntegratedRotationTests()
        self.case.setUp()
        c = self.case
        before = c.active_bundle(c.old_pin,c.old)
        r = history_run(c.old,bundle=before)
        if r["status"] != "silent_baseline":
            raise AssertionError("initial fixture history not qualified")
        self.head = r["checkpoint_sha256"]
        self.old_history = (r["checkpoint"],)
        db = sqlite3.connect(path)
        try:
            with db:
                db.execute("CREATE TABLE old_history (seq INTEGER PRIMARY KEY, raw BLOB NOT NULL)")
                db.execute("CREATE TABLE pair (slot TEXT PRIMARY KEY, raw BLOB NOT NULL)")
                db.execute("INSERT INTO old_history VALUES (?,?)",(1,r["checkpoint"]))
        finally:
            db.close()
        self.attempted = False
        self.inputs = None
        self.proposal = None
        self.target_pin = None
        self.binding = None
        self.expected_binding_sha256 = None
        c.store.writes.clear()

    def readback(self):
        import sqlite3
        # Explicit close, no process-global database/cache.
        db = sqlite3.connect(self.path)
        try:
            old = tuple(x[0] for x in db.execute("SELECT raw FROM old_history ORDER BY seq"))
            pair = dict(db.execute("SELECT slot,raw FROM pair"))
            return old,pair
        finally:
            db.close()

    def run(self, stop=None):
        import sqlite3
        from dataclasses import asdict
        from scripts.lantmateriet_active_version_reader import ActiveReadPin, _read_approved_delivery
        from scripts.lantmateriet_pinned_activation import (
            ActivationRejected, _canonical, _hash, _pointer_payload,
        )
        from scripts.lantmateriet_pinned_version_custody import (
            _VersionAdapter, _validate_approval, _version_pointer_fields, activate_version_pinned,
        )
        from scripts.property_snapshot_match import rehearse_fixture_history_rebaseline
        if self.attempted:
            raise ActivationRejected("test one-shot already consumed")
        self.attempted = True
        c = self.case
        previous = c.active_bundle(c.old_pin,c.old)
        a = c.new_approval
        if a.activation.predecessor != c.predecessor:
            raise ActivationRejected("test predecessor link mismatch")
        _validate_approval(c.store,a)
        raw,_ = _read_approved_delivery(_VersionAdapter(c.store,a),a)
        target = c.bind(raw,a,c.new)
        after = c.active_bundle(c.old_pin,c.old)
        old,pair = self.readback()
        if pair:
            raise ActivationRejected("test prior transition observed")
        # Expected pins come from independent fixture expectations and exact
        # historical SHA, never reconstructed from the stored pair.
        self.inputs = rebaseline_args(c.old,c.new,old,self.head) | dict(
            predecessor=previous,candidate=target,
            observed_before_pins=c.property_pins(previous),
            observed_after_pins=c.property_pins(after))
        p = rehearse_fixture_history_rebaseline(**self.inputs)
        if p["status"] != "silent_rebaseline_proposed":
            return p
        self.proposal = p
        expected_pointer_hash = _hash(_canonical(_pointer_payload(a.activation,_version_pointer_fields(a))))
        # Single fake CAS only; unknown commit has no usable receipt/pin.
        receipt = activate_version_pinned(c.store,a)
        if receipt["pointer_sha256"] != expected_pointer_hash:
            raise ActivationRejected("test target pointer hash mismatch")
        pin = ActiveReadPin(a,expected_pointer_hash,receipt["committed_etag"])
        confirmed = c.active_bundle(pin,c.new)
        # Recompute using confirmed, exact active reader bytes, not staged
        # content or a caller-provided matcher report.
        confirmed_inputs = self.inputs | {"candidate":confirmed}
        verified = rehearse_fixture_history_rebaseline(**confirmed_inputs)
        if verified != p:
            raise ActivationRejected("test target history proposal mismatch")
        self.inputs = confirmed_inputs
        self.target_pin = pin
        self.binding = _canonical(dict(schema=1,kind="synthetic_active_history_binding",
            predecessor=asdict(c.old_pin),target=asdict(pin),
            predecessor_history_sha256=self.head,transition_sha256=p["transition_sha256"],
            checkpoint_sha256=p["checkpoint_sha256"]))
        # Test fixture expects the binding independently of the SQLite
        # observation; actual ETag is receipt-derived, not external authority.
        self.expected_binding_sha256 = _hash(self.binding)
        if stop == "after_cas":
            return {"status":"fixture_pending","events_emitted":0}
        db = sqlite3.connect(self.path)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("INSERT INTO pair VALUES (?,?)",("transition",p["transition"]))
                if stop == "before_history_commit":
                    raise RuntimeError("test interrupted transaction")
                db.execute("INSERT INTO pair VALUES (?,?)",("checkpoint",p["checkpoint"]))
                db.execute("INSERT INTO pair VALUES (?,?)",("binding",self.binding))
        finally:
            db.close()
        return self.recover()

    def recover(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash
        from scripts.property_snapshot_match import verify_fixture_history_rebaseline
        blocked = dict(status="fixture_hold",pair_verified=False,events_emitted=0,
                       comparison_eligible=False,customer_publication=False,live_authorized=False)
        if self.target_pin is None or self.expected_binding_sha256 is None:
            return blocked | {"reason":"missing_exact_target_receipt"}
        old,pair = self.readback()
        if not pair:
            return blocked | {"reason":"history_pair_not_observed"}
        if (set(pair) != {"transition","checkpoint","binding"}
                or _hash(pair["binding"]) != self.expected_binding_sha256
                or pair["binding"] != self.binding):
            return blocked | {"reason":"history_binding_mismatch"}
        try:
            confirmed = self.case.active_bundle(self.target_pin,self.case.new)
        except ActivationRejected:
            return blocked | {"reason":"active_target_unverified"}
        # No retry, rebase or write here; receipt-era old observation is
        # historical. Replay candidate and persisted old chain separately.
        return verify_fixture_history_rebaseline(
            observed_transition=pair["transition"],observed_checkpoint=pair["checkpoint"],
            expected_transition_sha256=self.proposal["transition_sha256"],
            **(self.inputs | dict(candidate=confirmed,history=old)))


class LinkedHistoryRotationTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        hits = [{"reference":"fixture-ref-adjacent","relation":"shared_boundary"}]
        for target, options in (
            ("_classify_neighbors",dict(return_value={"status":"complete","hits":hits})),
            ("_match",dict(side_effect=mock_no_intersection))):
            patcher = patch("scripts.property_snapshot_match."+target,**options)
            patcher.start()
            self.addCleanup(patcher.stop)
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.f = LinkedHistoryRotationFixture(Path(t.name)/"rehearsal.db")

    def change_db(self,sql,args=()):
        import sqlite3
        db = sqlite3.connect(self.f.path)
        try:
            with db:
                db.execute(sql,args)
        finally:
            db.close()

    def test_exact_cas_and_history_pair_reopen_no_alerts(self):
        from tests.test_lantmateriet_pinned_version_custody import POINTER
        f = self.f
        before = f.case.store.versions.copy()
        r = f.run()
        self.assertTrue(r["pair_verified"])
        self.assertEqual(f.case.store.writes,[(POINTER,f.case.old_pin.pointer_etag)])
        old,pair = f.readback()
        self.assertEqual(old,f.old_history)
        self.assertEqual(f.case.store.versions,before)
        self.assertEqual(set(pair),{"transition","checkpoint","binding"})
        self.assertEqual(r["events_emitted"],0)
        self.assertFalse(r["comparison_eligible"])
        self.assertEqual(f.recover(),r)
        self.assertEqual(len(f.case.store.writes),1)

    def test_corrupt_old_history_blocks_before_cas(self):
        self.change_db("UPDATE old_history SET raw=?",(b"damaged",))
        r = self.f.run()
        self.assertEqual(r["reason"],"predecessor_history_not_exact")
        self.assertEqual(self.f.case.store.writes,[])
        self.assertEqual(self.f.readback()[1],{})

    def test_changed_source_snapshot_blocks_before_cas(self):
        c = self.f.case
        c.new.docs["own","planned"]["records"][0]["geometry"]=polygon(500)
        c.new.pin(("own","planned"))
        r = self.f.run()
        self.assertEqual(r["reason"],"generation_switch_unqualified")
        self.assertEqual(c.store.writes,[])
        self.assertEqual(self.f.readback()[1],{})

    def test_conflict_no_history_or_retry(self):
        from scripts.lantmateriet_pinned_activation import ActivationConflict, ActivationRejected
        from tests.test_lantmateriet_pinned_version_custody import POINTER
        c = self.f.case
        c.store.before_write = lambda:c.store.put(POINTER,b"fixture-winner")
        with self.assertRaises(ActivationConflict):
            self.f.run()
        self.assertEqual(self.f.readback(),(self.f.old_history,{}))
        self.assertFalse(self.f.recover()["pair_verified"])
        with self.assertRaises(ActivationRejected):
            self.f.run()
        self.assertEqual(len(c.store.writes),1)

    def test_unknown_commit_no_history_even_if_target_was_written(self):
        from scripts.lantmateriet_pinned_activation import ActivationOutcomeUnknown
        c = self.f.case
        c.store.unknown = True
        with self.assertRaises(ActivationOutcomeUnknown):
            self.f.run()
        self.assertEqual(self.f.readback(),(self.f.old_history,{}))
        self.assertEqual(self.f.recover()["reason"],"missing_exact_target_receipt")
        self.assertEqual(len(c.store.writes),1)

    def test_target_version_loss_after_cas_no_history(self):
        from scripts.lantmateriet_pinned_activation import ActivationRejected
        c = self.f.case
        p = c.new_approval.package
        c.store.after_write = lambda:c.store.versions.pop((p.scope,p.name,p.version_id))
        with self.assertRaises(ActivationRejected):
            self.f.run()
        self.assertEqual(self.f.readback(),(self.f.old_history,{}))
        self.assertFalse(self.f.recover()["pair_verified"])
        self.assertEqual(len(c.store.writes),1)

    def test_after_cas_before_local_commit_stays_hold(self):
        r = self.f.run(stop="after_cas")
        self.assertEqual(r["status"],"fixture_pending")
        self.assertEqual(self.f.readback(),(self.f.old_history,{}))
        self.assertEqual(self.f.recover()["reason"],"history_pair_not_observed")
        self.assertEqual(len(self.f.case.store.writes),1)

    def test_local_transaction_interruption_no_partial_pair(self):
        with self.assertRaisesRegex(RuntimeError,"interrupted transaction"):
            self.f.run(stop="before_history_commit")
        self.assertEqual(self.f.readback(),(self.f.old_history,{}))
        self.assertFalse(self.f.recover()["pair_verified"])
        self.assertEqual(len(self.f.case.store.writes),1)

    def test_recovery_rejects_pair_tamper_and_active_pointer_epoch(self):
        from tests.test_lantmateriet_pinned_version_custody import POINTER
        self.assertTrue(self.f.run()["pair_verified"])
        old,pair = self.f.readback()
        self.change_db("UPDATE pair SET raw=? WHERE slot='binding'",(b"wrong",))
        self.assertEqual(self.f.recover()["reason"],"history_binding_mismatch")
        self.change_db("UPDATE pair SET raw=? WHERE slot='binding'",(pair["binding"],))
        self.change_db("UPDATE pair SET raw=? WHERE slot='checkpoint'",(old[0],))
        self.assertEqual(self.f.recover()["reason"],"transition_or_genesis_mismatch")
        self.change_db("UPDATE pair SET raw=? WHERE slot='checkpoint'",(pair["checkpoint"],))
        c = self.f.case
        c.store.put(POINTER,c.store.store[POINTER].raw)
        self.assertEqual(self.f.recover()["reason"],"active_target_unverified")
        self.assertEqual(len(c.store.writes),1)


class ActualLinkedHistoryRotationTests(unittest.TestCase):
    def test_actual_matcher_full_chain_new_baseline_no_false_alert(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            f = LinkedHistoryRotationFixture(Path(tmp)/"rehearsal.db")
            r = f.run()
            self.assertTrue(r["pair_verified"])
            self.assertEqual(r["events_emitted"],0)
            self.assertFalse(r["live_authorized"])
            self.assertTrue(f.recover()["pair_verified"])
            self.assertEqual(len(f.case.store.writes),1)
