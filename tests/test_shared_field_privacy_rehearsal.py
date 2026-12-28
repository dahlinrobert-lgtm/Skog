"""Fixed-document and purely invented review metadata tests; no data access."""
from dataclasses import replace
from pathlib import Path
import copy
import hashlib
import json
import unittest

from scripts import lansstyrelsen_production_field_register as p1b
from scripts import shared_field_privacy_rehearsal as m

ROOT = Path(__file__).resolve().parents[1]
P0 = ROOT / "docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json"


def fixture(source=m.PROFILES[0], view="diary_state", field="status",
            cls="scoped_context", operation="persist"):
    key = m.UseKey(source, m.FIXTURE_VERSION, view, field, m.CLASSES[cls][0],
                   operation, m.FIXTURE_SURFACE)
    receipts = tuple((name, hashlib.sha256(("invented:" + name).encode()).hexdigest())
                     for name in m.REQUIREMENTS)
    return m.UseReview(key, m.POLICY_SHA256, cls, (field,), "minimized_metadata_only",
                       (), receipts, 2, 20, 15)


class SharedFieldPrivacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with P0.open("rb") as stream:
            cls.raw = stream.read(m.MAX_BYTES + 1)
        with p1b.REGISTER.open("rb") as stream:
            cls.inherited = stream.read(p1b.MAX_BYTES + 1)
        cls.body = json.loads(cls.raw)
        cls.register = p1b.decode(cls.inherited)

    def authority_false(self, result):
        self.assertEqual(result.decision, "HOLD")
        self.assertTrue(all(v is False for k, v in vars(result).items()
                            if k.endswith("_allowed") or k == "authority_verified"))

    def review(self, expected, candidate=None, as_of=10):
        result = m.review_use(self.raw, self.inherited, expected,
                              expected if candidate is None else candidate, as_of)
        self.authority_false(result)
        return result

    def reject(self, expected, changed, reason, as_of=10):
        r = self.review(expected, changed, as_of)
        self.assertEqual((r.classification, r.reason), ("unverified", reason))
        self.assertNotIn("invented:", repr(r))

    def test_exact_policy_and_inherited_coverage(self):
        r = m.inspect_policy(self.raw, self.inherited)
        self.authority_false(r)
        self.assertEqual(r.classification, "documentary_structure_consistent")
        index = m._validate(self.body, self.register)
        self.assertEqual(len(index), 57)
        self.assertEqual(sum(k[0] == m.PROFILES[0] for k in index), 51)
        self.assertEqual(sum(v[1] == "example_only" for v in index.values()), 6)

    def test_policy_pin_and_bounds(self):
        for raw in (b"", b"x" * (m.MAX_BYTES + 1), self.raw + b"\n", self.raw.decode()):
            with self.subTest(raw_type=type(raw).__name__):
                r = m.inspect_policy(raw, self.inherited)
                self.authority_false(r)
                self.assertEqual(r.reason, "policy_pin")

    def test_inherited_pin(self):
        for raw in (b"", self.inherited + b"\n", self.inherited.decode()):
            r = m.inspect_policy(self.raw, raw)
            self.authority_false(r)
            self.assertEqual(r.reason, "inherited_pin")

    def test_structural_field_missing_duplicate_and_lane(self):
        for mutate in (
            lambda p: p[0]["fields"].pop(),
            lambda p: p[0]["fields"].append(p[0]["fields"][0]),
            lambda p: p[0]["fields"][0].update(prior_lane="derived_candidate"),
            lambda p: p[0]["fields"][0].update(path="fixture-other"),
            lambda p: p[0]["fields"][0].update(privacy_class="unknown"),
        ):
            b = copy.deepcopy(self.body)
            mutate(b["profiles"])
            with self.assertRaises(ValueError):
                m._validate(b, self.register)

    def test_structural_authority_and_legal_basis(self):
        for k, v in (("legal_basis", "interest"), ("retention_days", 365),
                     ("customer_authorized", True), ("raw_customer", "allowed"),
                     ("purpose_candidate", "marketing"), ("actual_population", "known")):
            b = copy.deepcopy(self.body)
            b["profiles"][0]["fields"][0][k] = v
            with self.subTest(field=k), self.assertRaises(ValueError):
                m._validate(b, self.register)

    def test_global_authority_example_mutation_and_wrong_source(self):
        for mutate in (
            lambda b: b.update(all_authority=True),
            lambda b: b["common"].update(retention_days=1),
            lambda b: b["profiles"][1].update(actual_data_read=True),
            lambda b: b["profiles"][1]["categories"][0].update(privacy_class="scoped_context"),
            lambda b: b["profiles"][2].update(source_id="lantmateriet.fastighetsindelning_direkt"),
        ):
            b = copy.deepcopy(self.body)
            mutate(b)
            with self.assertRaises(ValueError):
                m._validate(b, self.register)

    def test_duplicate_json_key_rejected(self):
        with self.assertRaises(ValueError):
            json.loads('{"key":1,"key":2}', object_pairs_hook=m._pairs)

    def test_changed_valid_document_still_fails_pin(self):
        b = copy.deepcopy(self.body)
        b["common"]["classes"]["scoped_context"]["risk"] = "different"
        raw = json.dumps(b).encode()
        r = m.inspect_policy(raw, self.inherited)
        self.authority_false(r)
        self.assertEqual(r.reason, "policy_pin")

    def test_two_profiles_same_inspector_consistency_not_permission(self):
        for f in (fixture(), fixture(m.PROFILES[1], m.FIXTURE_GROUP_VIEW,
                                  "dates_status_type_area_county_municipality")):
            self.assertEqual(self.review(f, replace(f)).classification,
                             "synthetic_use_metadata_consistent")

    def test_cadastral_example_same_restricted_rule(self):
        f = fixture(m.PROFILES[2], m.FIXTURE_GROUP_VIEW, "property_geometry",
                    "location_linkage")
        self.reject(f, f, "restricted_or_unimplemented_lane")

    def test_unknown_field_or_cross_source(self):
        f = fixture()
        for key in (replace(f.key, field_path="not_listed"),
                    replace(f.key, view="diary_detail"),
                    replace(f.key, source_id=m.PROFILES[1]),
                    replace(f.key, source_id="lantmateriet.fastighetsindelning_direkt")):
            self.reject(f, replace(f, key=key), "unknown_field_or_scope")

    def test_example_not_actual_schema(self):
        f = fixture(m.PROFILES[1], m.FIXTURE_GROUP_VIEW,
                    "dates_status_type_area_county_municipality")
        self.reject(f, replace(f, key=replace(f.key, view="actual_schema")),
                    "unknown_field_or_scope")

    def test_wrong_version_surface_and_policy_pin(self):
        f = fixture()
        for key in (replace(f.key, product_version="production"),
                    replace(f.key, recipient_or_surface="customer"),
                    replace(f.key, recipient_or_surface="ai_inbox")):
            self.reject(f, replace(f, key=key), "fixture_context_only")
        self.reject(f, replace(f, policy_sha256="0" * 64), "use_policy_pin")

    def test_purpose_and_class(self):
        f = fixture()
        self.reject(f, replace(f, key=replace(f.key, purpose_id="marketing")), "purpose_mismatch")
        self.reject(f, replace(f, privacy_class="free_text"), "class_mismatch")

    def test_restricted_identity_text_container_and_detail(self):
        for view, path, cls in (
            ("diary_state", "diary_number", "linked_identity"),
            ("diary_state", "title", "free_text"),
            ("diary_state", "columns", "opaque_container"),
            ("diary_detail", "case.status", "restricted_context"),
        ):
            f = fixture(view=view, field=path, cls=cls)
            self.reject(f, f, "restricted_or_unimplemented_lane")

    def test_minimized_fields_and_opaque_payload(self):
        f = fixture()
        for changed in (replace(f, selected_fields=()),
                        replace(f, selected_fields=("status", "title")),
                        replace(f, selected_fields=["status"]),
                        replace(f, selected_fields=("other",)),
                        replace(f, payload_mode="raw_payload")):
            self.reject(f, changed, "minimization")

    def test_join_requires_separate_review_even_with_receipts(self):
        f = fixture()
        self.reject(f, replace(f, join_scope=(m.PROFILES[2],)), "join_separate_gate")

    def test_sensitive_operations_never_admitted(self):
        f = fixture()
        for operation in ("customer_display", "export", "log", "backup_restore", "erase_or_correct"):
            self.reject(f, replace(f, key=replace(f.key, operation=operation)),
                        "operation_separate_gate")
        self.reject(f, replace(f, key=replace(f.key, operation="ai_train")), "unknown_operation")

    def test_missing_and_reordered_review(self):
        f = fixture()
        self.reject(f, replace(f, review_receipts=f.review_receipts[:-1]), "review_coverage")
        self.reject(f, replace(f, review_receipts=f.review_receipts[::-1]), "review_receipt")

    def test_receipt_type_and_duplicate(self):
        f = fixture()
        rows = list(f.review_receipts)
        rows[0] = (rows[0][0], "not-a-digest")
        self.reject(f, replace(f, review_receipts=tuple(rows)), "review_receipt")
        rows = list(f.review_receipts)
        rows[0] = (rows[0][0], rows[1][1])
        self.reject(f, replace(f, review_receipts=tuple(rows)), "duplicate_receipt")

    def test_current_evidence_change_even_when_well_formed(self):
        f = fixture()
        rows = list(f.review_receipts)
        rows[0] = (rows[0][0], hashlib.sha256(b"new invented digest").hexdigest())
        self.reject(f, replace(f, review_receipts=tuple(rows)), "current_context_mismatch")

    def test_current_operation_and_scope_change(self):
        f = fixture()
        self.reject(f, replace(f, key=replace(f.key, operation="derive")),
                    "current_context_mismatch")
        other = fixture(m.PROFILES[1], m.FIXTURE_GROUP_VIEW,
                        "dates_status_type_area_county_municipality")
        self.reject(f, other, "current_context_mismatch")

    def test_retention_and_stale_review_boundary(self):
        f = fixture()
        for changed in (replace(f, retention_start_tick=11),
                        replace(f, retention_end_tick=10),
                        replace(f, review_until_tick=10),
                        replace(f, retention_end_tick=True),
                        replace(f, retention_end_tick=1_000_001),
                        replace(f, retention_end_tick=None)):
            self.reject(f, changed, "fixture_time_or_retention")
        self.reject(f, f, "fixture_time_or_retention", as_of=15)
        self.reject(f, f, "fixture_time_or_retention", as_of=True)

    def test_retention_change_requires_current_envelope(self):
        f = fixture()
        self.reject(f, replace(f, retention_end_tick=21), "current_context_mismatch")

    def test_malformed_input_and_untrusted_expected(self):
        f = fixture()
        self.reject(f, {"key": f.key}, "review_shape")
        bad = replace(f, key=replace(f.key, field_path="not_listed"))
        self.reject(bad, f, "unknown_field_or_scope")

    def test_result_contains_no_input_fields_or_receipts(self):
        f = fixture()
        r = self.review(f)
        self.assertNotIn(f.key.source_id, repr(r))
        self.assertNotIn(f.review_receipts[0][1], repr(r))
        self.assertNotIn(f.key.field_path, repr(r))


if __name__ == "__main__":
    unittest.main()
