"""Synthetic no-GIS link projection tests; actual geometry tests in separate module."""
import ast
from copy import deepcopy
import json
import unittest

from scripts.samrad_history_links import compare_spatial_links
from test_samrad_history_parity import builder_identity_fixture, feature, payload, ROOT


def fixture_builder():
    env = builder_identity_fixture()
    source = ast.parse((ROOT / "scripts/build_harvest_event_bundle.py").read_text())
    nodes = [n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "build_bundle"]
    assert len(nodes) == 1
    env.update(PLANNED_SOURCE="skogsstyrelsen.harvest_notifications",
               INTERPRETATION_VERSION="planned-harvest-event-v2")
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<synthetic-builder-links>", "exec"), env)
    return env["build_bundle"]


def planned():
    return {"checked_at": "2000-01-03T00:00:00Z", "area": {"name": "Synthetic"},
            "cutting_notifications": {"status": "ok", "url": "https://example.test/query",
                "features": [feature(8, Beteckn="Case A", Kommun="TEST",
                                     Inkomdatum="2000-01-02T00:00:00Z")]}}


def snapshots():
    return [("synthetic-1", payload(1, [feature(9, Beteckn="Case A", Kommun="TEST",
                                               Inkomdatum="2000-01-01T00:00:00Z")]))]


class LinkProjectionTests(unittest.TestCase):
    def setUp(self):
        self.bundle = fixture_builder()(planned(), {}, samrad_snapshots=snapshots())

    def test_exact_case_and_scoped_link_pass_without_authority(self):
        self.assertEqual(len(self.bundle["relationships"]), 1)
        self.assertEqual(self.bundle["relationships"][0]["match_method"], "exact_case_reference")
        retained = deepcopy(self.bundle)
        for k in ("source_runs", "observations", "events", "evidence", "relationships", "chains"):
            retained[k].reverse()
        report = compare_spatial_links(self.bundle, retained)
        self.assertEqual(report["status"], "PASS_SCOPED_LINK_SUPPORT_ONLY")
        self.assertFalse(report["computed_geometry_verified"])
        self.assertFalse(report["causality_authorized"])
        self.assertFalse(report["publication_authorized"])

    def test_planned_context_must_match_exactly(self):
        retained = deepcopy(self.bundle)
        retained["events"][0]["summary"] = "different"
        self.assertEqual(compare_spatial_links(self.bundle, retained)["reason"], "planned_context_mismatch")

    def test_changed_relationship_and_chain_fields_detected(self):
        for section, field, value in (("relationships", "match_method", "other"),
                ("relationships", "review_status", "needs_review"), ("chains", "summary", "private-sentinel")):
            retained = deepcopy(self.bundle)
            retained[section][0][field] = value
            report = compare_spatial_links(self.bundle, retained)
            self.assertEqual(report["status"], "HOLD")
            self.assertEqual(report["counts"][section]["changed"], 1)
            self.assertNotIn("private-sentinel", json.dumps(report))

    def test_missing_link_and_chain_membership_hold(self):
        retained = deepcopy(self.bundle)
        retained["relationships"].clear()
        retained["chains"][0]["event_ids"].pop()
        report = compare_spatial_links(self.bundle, retained)
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["counts"]["relationships"]["missing_from_retained"], 1)

    def test_wrong_evidence_or_invalid_chain_graph_holds(self):
        for change in (
                lambda b: b["relationships"][0]["evidence_refs"].reverse(),
                lambda b: b["relationships"][0].update(to_event_id="missing"),
                lambda b: b["chains"][0]["event_ids"].pop(),
                lambda b: b["chains"][0].update(primary_area_ref="observation:missing"),
                lambda b: b["relationships"].append(b["relationships"][0])):
            retained = deepcopy(self.bundle)
            change(retained)
            self.assertEqual(compare_spatial_links(self.bundle, retained)["status"], "HOLD")

    def test_native_semantic_hold_cannot_be_overridden(self):
        retained = deepcopy(self.bundle)
        retained["events"][-1]["last_observed_at"] = "different"
        self.assertEqual(compare_spatial_links(self.bundle, retained)["status"], "HOLD")


if __name__ == "__main__":
    unittest.main()
