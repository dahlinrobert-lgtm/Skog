"""Synthetic archive/bundle support rehearsal; no live data files or network."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from typing import Any

from scripts.samrad_completeness import assess
from scripts.samrad_history_parity import (SOURCE, Projection, project_bundle,
                                           project_positive_witnesses, compare_identity_support)

ROOT = Path(__file__).resolve().parents[1]
LAYERS = ("points", "lines", "areas")


def builder_identity_fixture():
    # Exercise exact production identity and history functions without loading
    # geospatial dependencies. Geometry is deliberately stubbed; this is not
    # full event, temporal, geometry, or relationship parity.
    source = ast.parse((ROOT / "scripts/build_harvest_event_bundle.py").read_text())
    names = {"canonical_hash", "timestamp", "date_value", "usable_case_number",
             "municipality_key", "samrad_snapshot_legacy_complete",
             "samrad_snapshot_is_complete", "samrad_history_eligibility", "build_samrad_history"}
    nodes = [node for node in source.body if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in nodes} != names:
        raise AssertionError("builder functions changed")
    env = {"Any": Any, "json": json, "hashlib": hashlib, "datetime": datetime, "timezone": timezone,
           "SAMRAD_SOURCE": SOURCE, "assess": assess, "projected_area_geometry": lambda _: None,
           "unary_union": lambda _: None}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<synthetic-builder-identity>", "exec"), env)
    return env


def feature(oid, **props):
    return {"id": oid, "properties": props, "geometry": {"type": "Point", "coordinates": [0, 0]}}


def payload(day, points=(), lines=(), areas=(), legacy=False):
    data = {"source_id": SOURCE, "status": "success", "checked_at": f"2000-01-{day:02d}T00:00:00Z",
            "scope_hash": "synthetic", "layers": {}, "counts": {}}
    for name, fs in zip(LAYERS, (points, lines, areas), strict=True):
        fs = list(fs)
        counters = {"pages": 1 if fs else 0, "records_fetched_in_envelope": len(fs),
                    "records_in_scope": len(fs)}
        if not legacy:
            counters.update(records_outside_scope=0, records_missing_geometry=0, records_geometry_error=0)
        data["counts"][name] = counters
        data["layers"][name] = {"status": "success", "features": fs}
    return data


class HistoryIdentityTests(unittest.TestCase):
    def setUp(self):
        self.builder = builder_identity_fixture()
        self.a = feature(0, Beteckn=" Synthetic-Case ")
        self.a2 = feature(0, Beteckn=" Synthetic-Case ", Status="updated")
        self.b = feature(0, UUID="Synthetic-UUID", Beteckn="saknas")
        self.c = feature("fallback", Beteckn="-")
        self.d = feature(5, Beteckn="legacy-only")
        self.native = [payload(2, [self.a], [self.b], [self.c]),
                       payload(3, [self.a2], [], [self.c])]
        self.legacy = [payload(1, [self.a, self.d], [], [], legacy=True)]

    def witness(self, rows):
        return project_positive_witnesses(rows, canonical_hash=self.builder["canonical_hash"],
                                          usable_case_number=self.builder["usable_case_number"])

    def bundle(self, rows):
        _, observations, events, evidence, _ = self.builder["build_samrad_history"](
            [(f"synthetic-{i}", p) for i, p in enumerate(rows)])
        return {"observations": observations, "events": events, "evidence": evidence}

    def projection(self, rows):
        return project_bundle(self.bundle(rows))

    def test_native_projection_matches_actual_builder_identity_flow(self):
        expected = self.projection(self.native)
        self.assertEqual(self.witness(self.native), expected)
        self.assertEqual(len(expected.versions), 4)
        self.assertEqual(len(expected.events), 3)
        self.assertEqual(len(expected.links), 4)

    def test_legacy_presence_is_not_a_complete_run_or_event(self):
        self.assertFalse(any(self.builder["samrad_history_eligibility"](p) for p in self.legacy))
        self.assertEqual(len(self.projection(self.legacy).events), 0)
        n, l = self.witness(self.native), self.witness(self.legacy)
        report = compare_identity_support(n, l, self.projection(self.native))
        self.assertEqual(report["status"], "PASS_IDENTITY_SUPPORT_ONLY")
        self.assertEqual(report["counts"]["events"]["legacy_only_not_in_retained"], 1)
        for key in ("absence_authorized", "baseline_authorized", "event_authorized",
                    "publication_authorized", "runner_attested", "source_total_reconciled"):
            self.assertIs(report[key], False)
        self.assertNotIn("Synthetic-Case", json.dumps(report))
        self.assertNotIn("samrad-case:", json.dumps(report))

    def test_retained_legacy_support_separate_without_removal(self):
        n, l = self.witness(self.native), self.witness(self.legacy)
        retained = Projection(n.versions | l.versions, n.events | l.events, n.links | l.links)
        report = compare_identity_support(n, l, retained)
        self.assertEqual(report["status"], "PASS_IDENTITY_SUPPORT_ONLY")
        self.assertEqual(report["counts"]["events"]["retained_legacy_only_supported"], 1)
        self.assertEqual(report["counts"]["versions"]["retained_legacy_only_supported"], 1)

    def test_native_missing_and_retained_unexplained_hold(self):
        native, legacy = self.witness(self.native), self.witness(self.legacy)
        retained = self.witness([payload(4, [self.a, feature(17, Beteckn="unknown-retained")])])
        report = compare_identity_support(native, legacy, retained)
        self.assertEqual(report["status"], "HOLD")
        self.assertGreater(report["counts"]["versions"]["native_missing_from_retained"], 0)
        self.assertGreater(report["counts"]["events"]["retained_unexplained"], 0)
        self.assertFalse(report["publication_authorized"])

    def test_malformed_bundle_graph_holds(self):
        for change in (
                lambda b: b["observations"].append(b["observations"][0]),
                lambda b: b["observations"][0].update(content_hash="sha256:" + "0"*64),
                lambda b: b["events"].append(b["events"][0]),
                lambda b: b["evidence"].append(b["evidence"][0]),
                lambda b: b["evidence"][0].update(event_id="samrad-case:" + "0"*20),
                lambda b: b["evidence"].pop(),
                lambda b: b["evidence"][0].update(observation_id="obs:foreign:1")):
            bundle = self.bundle(self.native)
            change(bundle)
            with self.assertRaises(ValueError):
                project_bundle(bundle)

    def test_invalid_or_duplicate_source_identity_stops(self):
        for fs in ([self.a, self.a], [feature(True)], [feature(None)]):
            with self.assertRaises(ValueError):
                self.witness([payload(4, fs)])

    def test_same_objectid_different_layers_and_case_grouping(self):
        p = payload(4, [feature(5, Beteckn=" A ")], [feature(5, Beteckn="a")])
        observed = self.witness([p])
        self.assertEqual(len(observed.versions), 2)
        self.assertEqual(len(observed.events), 1)
        self.assertEqual(len(observed.links), 2)
        self.assertEqual(observed, self.projection([p]))

    def test_cross_projection_truncated_hash_collision_hold(self):
        n = self.witness(self.native)
        v = next(iter(n.versions))
        other = (v[0], v[1], v[2][:16] + ("0" if v[2][16] != "0" else "1") + v[2][17:])
        l = Projection(frozenset({other}), frozenset({next(e for e,o in n.links if o == v[0])}),
                       frozenset({(next(e for e,o in n.links if o == v[0]), v[0])}))
        self.assertEqual(compare_identity_support(n, l, n)["status"], "HOLD")

    def test_identity_cardinality_bound_no_truncation(self):
        with patch("scripts.samrad_history_parity.MAX_IDENTITIES", 1):
            with self.assertRaises(ValueError):
                self.witness(self.native)
            with self.assertRaises(ValueError):
                self.projection(self.native)

    def test_unrelated_source_not_part_of_projection(self):
        b = self.bundle(self.native)
        p = project_bundle(b)
        b["observations"].append({"source_id": "unrelated", "observation_id": "obs:unrelated"})
        b["events"].append({"event_id": "unrelated-event", "event_type": "other"})
        b["evidence"].append({"event_id": "unrelated-event", "observation_id": "obs:unrelated"})
        self.assertEqual(project_bundle(b), p)


if __name__ == "__main__":
    unittest.main()
