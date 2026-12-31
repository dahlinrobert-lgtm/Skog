"""Synthetic only; exact builder functions with geometry calculation stubbed."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from scripts.samrad_history_semantic import compare_native_semantics
from scripts.samrad_history_parity import project_bundle
from test_samrad_history_parity import builder_identity_fixture, feature, payload


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.builder = builder_identity_fixture()
        self.a = feature(0, Beteckn="Case A", Inkomdatum="1999-12-30T12:00:00Z",
                         Status="registered", Kommun="Synthetic", Samradsatgard="one")
        self.b = feature(0, Beteckn="Case A", Inkomdatum="1999-12-29T12:00:00Z",
                         Status="updated", Kommun="Synthetic", Samradsatgard="two")
        self.other = feature(7, UUID="Case-B", Status="registered")
        self.native = [("synthetic-1", payload(1, [self.a, self.other])),
                       ("synthetic-2", payload(2, [self.a])),
                       ("synthetic-3", payload(3, [self.b])),
                       ("synthetic-4", payload(4))]
        self.replay = self.build(self.native)

    def build(self, rows):
        r, o, e, l, _ = self.builder["build_samrad_history"](rows)
        return dict(source_runs=r, observations=o, events=e, evidence=l)

    def test_exact_native_scope_and_order_independent(self):
        retained = deepcopy(self.replay)
        for rows in retained.values():
            rows.reverse()
        report = compare_native_semantics(self.replay, retained)
        self.assertEqual(report["status"], "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY")
        self.assertEqual([report["counts"][k]["retained"] for k in self.replay], [4, 3, 2, 3])
        for k in ("absence_authorized", "baseline_authorized", "event_authorized",
                  "publication_authorized", "computed_geometry_verified", "relationships_verified"):
            self.assertIs(report[k], False)

    def test_builder_preserves_versions_and_first_last_dates_independently(self):
        event = next(e for e in self.replay["events"] if e["title"] == "Samråd Case A")
        self.assertEqual(event["first_observed_at"], "2000-01-01T00:00:00Z")
        self.assertEqual(event["last_observed_at"], "2000-01-03T00:00:00Z")
        self.assertEqual(event["event_time_start"], "1999-12-29T00:00:00Z")
        self.assertIsNone(event["event_time_end"])
        self.assertEqual(event["event_status"], "registered_in_source")
        self.assertIn("two", event["summary"])
        self.assertIn("updated", event["summary"])
        self.assertEqual(event["geometry_ref"], "synthetic-3#/layers/points/features/0/geometry")
        versions = [o for o in self.replay["observations"] if o["source_record_id"] == "points:0"]
        self.assertEqual(len(versions), 2)
        self.assertEqual({o["observed_at"] for o in versions},
                         {"2000-01-01T00:00:00Z", "2000-01-03T00:00:00Z"})
        self.assertEqual({o["source_created_at"] for o in versions},
                         {"1999-12-30T12:00:00Z", "1999-12-29T12:00:00Z"})
        links = [l for l in self.replay["evidence"] if l["event_id"] == event["event_id"]]
        self.assertEqual({l["evidence_role"] for l in links}, {"primary", "corroborating"})

    def test_run_provenance_duplicate_replay_and_legitimate_empty(self):
        run = self.replay["source_runs"][0]
        self.assertEqual(run["snapshot_ref"], "synthetic-1")
        self.assertEqual(run["scope_hash"], "synthetic")
        self.assertEqual(run["source_snapshot_at"], "2000-01-01T00:00:00Z")
        self.assertEqual(run["records_seen"], 2)
        self.assertEqual(run["checksum"], "sha256:" + self.builder["canonical_hash"](self.native[0][1]))
        self.assertEqual(self.build(self.native + [self.native[0]]), self.replay)
        empty = self.build([("synthetic-empty", payload(1))])
        self.assertEqual(len(empty["source_runs"]), 1)
        self.assertEqual(compare_native_semantics(empty, empty)["status"],
                         "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY")

    def test_no_native_run_cannot_be_a_vacuous_pass(self):
        empty = dict(source_runs=[], observations=[], events=[], evidence=[])
        self.assertEqual(compare_native_semantics(empty, empty)["status"], "HOLD")

    def test_absence_and_partial_do_not_advance_last_seen(self):
        other = next(e for e in self.replay["events"] if e["title"] == "Samråd Case-B")
        self.assertEqual(other["last_observed_at"], "2000-01-01T00:00:00Z")
        partial = payload(5, [self.other])
        partial["status"] = "partial"
        self.assertEqual(self.build(self.native + [("partial", partial)]), self.replay)

    def test_legacy_presence_is_not_replayed_as_native(self):
        old = payload(1, [feature(8, Beteckn="Legacy")], legacy=True)
        self.assertFalse(self.builder["samrad_history_eligibility"](old))
        self.assertEqual(self.build(self.native + [("legacy", old)]), self.replay)

    def test_all_semantic_fields_detected_even_when_identity_matches(self):
        for section, field, value in (
            ("source_runs", "snapshot_ref", "other"),
            ("source_runs", "records_seen", 900),
            ("source_runs", "diagnostics", {}),
            ("observations", "attributes", {"secret-sentinel": 1}),
            ("observations", "source_created_at", None),
            ("observations", "geometry_ref", None),
            ("observations", "quality_status", "invalid"),
            ("events", "last_observed_at", "2000-01-02T00:00:00Z"),
            ("events", "event_status", "deleted"),
            ("events", "geometry_ref", None),
            ("events", "summary", "secret-sentinel"),
            ("evidence", "evidence_role", "other"),
            ("evidence", "match_score", True),
            ("evidence", "reason_codes", [])):
            with self.subTest(section=section, field=field):
                retained = deepcopy(self.replay)
                retained[section][0][field] = value
                self.assertEqual(project_bundle(retained), project_bundle(self.replay))
                report = compare_native_semantics(self.replay, retained)
                self.assertEqual(report["status"], "HOLD")
                self.assertEqual(report["counts"][section]["changed"], 1)
                self.assertNotIn("secret-sentinel", json.dumps(report))

    def test_extra_retained_history_holds_not_deletes(self):
        retained = self.build(self.native + [("extra", payload(5, [feature(99, Beteckn="Extra")]))])
        report = compare_native_semantics(self.replay, retained)
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["counts"]["events"]["retained_extra"], 1)
        self.assertFalse(report["absence_authorized"])

    def test_missing_native_history_holds(self):
        retained = self.build(self.native[1:])
        report = compare_native_semantics(self.replay, retained)
        self.assertEqual(report["status"], "HOLD")
        self.assertGreater(report["counts"]["events"]["missing_from_retained"], 0)

    def test_bad_run_provenance_duplicate_unknown_field_hold(self):
        for change in (
                lambda b: b["observations"][0].update(run_id="missing"),
                lambda b: b["observations"][0].update(observed_at="wrong"),
                lambda b: b["source_runs"].append(b["source_runs"][0]),
                lambda b: b["events"][0].update(unknown=True),
                lambda b: b["evidence"][0].pop("review_status")):
            retained = deepcopy(self.replay)
            change(retained)
            self.assertEqual(compare_native_semantics(self.replay, retained)["status"], "HOLD")

    def test_foreign_source_not_compared_but_cross_source_reference_rejected(self):
        retained = deepcopy(self.replay)
        retained["source_runs"].append({"run_id": "foreign", "source_id": "other"})
        retained["observations"].append({"observation_id": "foreign", "source_id": "other",
                                         "run_id": "foreign"})
        self.assertEqual(compare_native_semantics(self.replay, retained)["status"],
                         "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY")
        retained["observations"][-1]["run_id"] = retained["source_runs"][0]["run_id"]
        self.assertEqual(compare_native_semantics(self.replay, retained)["status"], "HOLD")

    def test_limits_fail_without_partial_counts(self):
        for field in ("MAX_ROW_BYTES", "MAX_SECTION_BYTES", "MAX_IDENTITIES"):
            with patch("scripts.samrad_history_semantic." + field, 1):
                report = compare_native_semantics(self.replay, self.replay)
                self.assertEqual(report["status"], "HOLD")
                self.assertEqual(report["counts"], {})


if __name__ == "__main__":
    unittest.main()
