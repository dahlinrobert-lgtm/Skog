import copy
from dataclasses import FrozenInstanceError
import hashlib
import json
import unittest
from unittest.mock import patch

from scripts.diary_aiv_observation_model import (
    MAX_BYTES, MAX_ROWS, assess, sha,
)


def ref(kind, layer=None, local_id="synthetic-shared"):
    return {"kind": kind, "layer": layer or kind, "local_id": local_id}


def node(kind, layer=None, local_id="synthetic-shared", **kw):
    d = {"ref": ref(kind, layer, local_id), "evidence_sha256": "a"*64,
         "status": "unknown" if kind == "action" else None,
         "reported_completion_date": None, "crs": "unknown" if kind == "geometry" else None}
    d.update(kw)
    return d


def relation(child, parent):
    return {"child": child, "parent": parent,
            "assertion": "synthetic-explicit-parent", "evidence_sha256": "b"*64}


def fixture():
    return {"schema": "synthetic-aiv-observation-v1", "source": "synthetic-aiv",
            "scope": "synthetic-scope", "observation": "synthetic-v1",
            "observed_at": "2026-01-02T00:00:00Z", "complete": True,
            "nodes": [node("project"), node("initiative"), node("action"),
                      node("geometry", "point"), node("geometry", "line", crs="EPSG:3006"),
                      node("geometry", "polygon", crs="EPSG:3006")],
            "relations": [relation(ref("initiative"), ref("project")),
                          relation(ref("action"), ref("initiative"))]
                         + [relation(ref("geometry", layer), ref("action"))
                            for layer in ("point", "line", "polygon")]}


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


class ObservationModel(unittest.TestCase):
    def assert_flags(self, result):
        self.assertFalse(any((result.source_schema_verified, result.stable_identity_verified,
                              result.actual_coverage_verified, result.actual_work_verified,
                              result.actual_geometry_verified, result.diary_link_verified,
                              result.admission_allowed, result.publication_allowed,
                              result.alerts_allowed)))

    def check(self, obj, decision="SYNTHETIC_MODEL_ONLY", reason=None):
        data = raw(obj)
        result = assess(data, hashlib.sha256(data).hexdigest())
        self.assertEqual(result.decision, decision)
        self.assert_flags(result)
        if decision == "HOLD":
            self.assertIsNone(result.graph)
        if reason is not None:
            self.assertEqual(result.reason, reason)
        return result

    def hold(self, obj, reason=None):
        return self.check(obj, "HOLD", reason)

    def test_graph_explicit_hierarchy_and_cross_layer_id(self):
        r = self.check(fixture())
        self.assertEqual(len(r.graph.nodes), 6)
        self.assertEqual(len(r.graph.relations), 5)
        self.assertEqual(r.graph.unlinked, ())
        self.assertEqual(len({n.key for n in r.graph.nodes}), 6)
        self.assertEqual({n.key.local_id for n in r.graph.nodes}, {"synthetic-shared"})
        geometry = [n for n in r.graph.nodes if n.key.kind == "geometry"]
        self.assertEqual({n.key.layer for n in geometry}, {"point", "line", "polygon"})
        self.assertEqual(len({x.parent for x in r.graph.relations if x.child.kind == "geometry"}), 1)
        self.assertEqual(r.graph.pin, sha(raw(fixture())))

    def test_no_inferred_links_even_identical_ids(self):
        obj = fixture()
        obj["relations"] = []
        graph = self.check(obj).graph
        self.assertEqual(len(graph.unlinked), 5)
        self.assertEqual(graph.relations, ())

    def test_many_actions_per_initiative_and_initiatives_per_project(self):
        obj = fixture()
        for kind, parent in (("initiative", "project"), ("action", "initiative")):
            obj["nodes"].append(node(kind, local_id="synthetic-second"))
            obj["relations"].append(relation(ref(kind, local_id="synthetic-second"), ref(parent)))
        r = self.check(obj)
        self.assertEqual((len(r.graph.nodes), len(r.graph.relations)), (8, 7))

    def test_unknown_status_and_date_independent_no_performed_claim(self):
        for status in ("unknown", "reported_planned", "reported_complete"):
            obj = fixture()
            obj["nodes"][2]["status"] = status
            obj["nodes"][2]["reported_completion_date"] = "2025-12-31"
            selected = next(n for n in self.check(obj).graph.nodes if n.key.kind == "action")
            self.assertEqual((selected.status, selected.reported_completion_date), (status, "2025-12-31"))

    def test_no_stable_id_across_versions_or_scope(self):
        original = self.check(fixture()).graph
        for field in ("observation", "scope"):
            obj = fixture()
            obj[field] = "synthetic-other"
            graph = self.check(obj).graph
            self.assertTrue(set(n.key for n in original.nodes).isdisjoint(n.key for n in graph.nodes))

    def test_deterministic_graph_and_exact_distinct_input_pins(self):
        obj = fixture()
        first = self.check(obj).graph
        obj["nodes"].reverse()
        obj["relations"].reverse()
        second = self.check(obj).graph
        self.assertEqual((first.nodes, first.relations), (second.nodes, second.relations))
        self.assertNotEqual(first.pin, second.pin)
        with self.assertRaises(FrozenInstanceError):
            first.nodes[0].status = "performed"

    def test_duplicate_node_hold_not_dedup(self):
        obj = fixture()
        obj["nodes"].append(copy.deepcopy(obj["nodes"][0]))
        self.hold(obj, "node_identity_or_evidence")

    def test_ambiguous_parent_or_duplicate_relation_hold(self):
        obj = fixture()
        obj["nodes"].append(node("project", local_id="synthetic-second"))
        obj["relations"].append(relation(ref("initiative"), ref("project", local_id="synthetic-second")))
        self.hold(obj, "relation_or_conflict")
        obj = fixture()
        obj["relations"].append(copy.deepcopy(obj["relations"][0]))
        self.hold(obj, "relation_or_conflict")

    def test_wrong_parent_dangling_hint_or_foreign_ref_hold(self):
        for replacement in (relation(ref("action"), ref("project")),
                            relation(ref("action"), ref("initiative", local_id="synthetic-missing")),
                            dict(relation(ref("action"), ref("initiative")), assertion="same-place"),
                            relation(dict(ref("action"), observation="synthetic-v2"), ref("initiative"))):
            obj = fixture()
            obj["relations"][1] = replacement
            self.hold(obj)

    def test_unverified_fields_never_silently_admitted(self):
        for field, value in (("guid", "synthetic-id"), ("diary_number", "synthetic-case"),
                             ("coordinates", [0, 0]), ("performed", True)):
            obj = fixture()
            obj["nodes"][2][field] = value
            self.hold(obj, "shape")
        obj = fixture()
        obj["nodes"][2]["status"] = "performed"
        self.hold(obj, "action_semantics")
        obj = fixture()
        obj["nodes"][3]["crs"] = "EPSG:9999"
        self.hold(obj, "geometry_semantics")

    def test_partial_invalid_scope_and_dates_hold(self):
        for field, value in (("complete", False), ("complete", 1), ("source", "lansstyrelsen"),
                             ("scope", "real"), ("observed_at", "2026-02-30T00:00:00Z")):
            obj = fixture()
            obj[field] = value
            self.hold(obj)
        obj = fixture()
        obj["nodes"][2]["reported_completion_date"] = "2026-02-30"
        self.hold(obj, "date")
        obj = fixture()
        obj["nodes"][0]["status"] = "reported_complete"
        self.hold(obj, "entity_semantics")

    def test_empty_graph_is_not_coverage_removal_or_alert(self):
        obj = fixture()
        obj["nodes"], obj["relations"] = [], []
        r = self.check(obj)
        self.assertEqual((r.graph.nodes, r.graph.relations), ((), ()))

    def test_pin_byte_and_row_bounds(self):
        data = raw(fixture())
        for content, pin in ((data, "0"*64), (b"x"*(MAX_BYTES+1), sha(b"x"*(MAX_BYTES+1))),
                             (bytearray(data), sha(data))):
            r = assess(content, pin)
            self.assertEqual(r.decision, "HOLD")
            self.assert_flags(r)
        obj = fixture()
        obj["nodes"] = [node("project", local_id=f"synthetic-{i}") for i in range(MAX_ROWS+1)]
        obj["relations"] = []
        self.hold(obj, "row_cap")

    def test_malformed_json_and_duplicate_keys_hold(self):
        for data in (b'{"schema":1,"schema":2}', b'{"a":NaN}', b"\xff", b"["*5000):
            r = assess(data, sha(data))
            self.assertEqual(r.decision, "HOLD")
            self.assertIsNone(r.graph)
            self.assert_flags(r)

    def test_no_io_and_input_unchanged(self):
        obj = fixture()
        data = raw(obj)
        with patch("builtins.open", side_effect=AssertionError("file")), \
             patch("socket.socket", side_effect=AssertionError("net")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("dns")):
            r = assess(data, sha(data))
        self.assertEqual(r.decision, "SYNTHETIC_MODEL_ONLY")
        self.assertEqual(raw(obj), data)


if __name__ == "__main__":
    unittest.main()
