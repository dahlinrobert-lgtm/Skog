"""No external dependencies, network, real properties or production authorization."""
from dataclasses import replace
import hashlib
import unittest

from scripts.property_snapshot_handoff import (
    FixtureInput, FixturePin, MAX_FIXTURE_BYTES, verify_fixture_handoff,
)


class SnapshotHandoffTests(unittest.TestCase):
    def setUp(self):
        self.generation = "1" * 40
        self.own = "a" * 64
        self.adjacent = "b" * 64
        # The independent fixture specification exists before input assembly.
        self.payloads = {(z, s): f"fixture:{z}:{s}".encode()
                         for z in ("own", "adjacent")
                         for s in ("property", "planned", "completed")}
        self.expected = {
            (z, s): FixturePin(s, self.own if z == "own" else self.adjacent,
                               self.generation, {"property": self.generation,
                               "planned": "2" * 40, "completed": "3" * 40}[s],
                               100, True, True, hashlib.sha256(raw).hexdigest())
            for (z, s), raw in self.payloads.items()}
        self.observed = {key: FixtureInput(replace(pin), self.payloads[key])
                         for key, pin in self.expected.items()}

    def review(self, **kw):
        args = dict(generation=self.generation, own_scope=self.own,
                    adjacent_scope=self.adjacent, earliest=90, latest=110,
                    expected=self.expected, observed=self.observed)
        return verify_fixture_handoff(**(args | kw))

    def layer(self, result, zone="own", source="planned"):
        return result["zones"][zone]["layers"][source]

    def test_exact_inputs_never_claim_presence_or_authority(self):
        result = self.review()
        self.assertEqual(result["status"], "verified_fixture_inputs")
        for zone in ("own", "adjacent"):
            for source in ("planned", "completed"):
                self.assertTrue(self.layer(result, zone, source)["eligible_for_fixture_matching"])
                self.assertEqual(self.layer(result, zone, source)["presence"], "unknown")
            self.assertEqual(result["zones"][zone]["ongoing_harvest"], "unknown")
        self.assertEqual(result["decision"], "HOLD")
        for key in ("absence_verified", "matching_performed", "customer_publication", "live_authorized"):
            self.assertIs(result[key], False)

    def test_missing_layer_preserves_independent_others(self):
        del self.observed["own", "completed"]
        result = self.review()
        self.assertEqual(result["status"], "partial")
        self.assertFalse(self.layer(result, source="completed")["eligible_for_fixture_matching"])
        self.assertTrue(self.layer(result)["eligible_for_fixture_matching"])
        self.assertTrue(self.layer(result, "adjacent", "completed")["eligible_for_fixture_matching"])

    def test_missing_property_blocks_both_layers_of_that_scope(self):
        del self.observed["adjacent", "property"]
        result = self.review()
        self.assertTrue(self.layer(result)["eligible_for_fixture_matching"])
        for source in ("planned", "completed"):
            self.assertFalse(self.layer(result, "adjacent", source)["eligible_for_fixture_matching"])

    def test_metadata_mutations(self):
        key = ("own", "planned")
        original = self.observed[key]
        for field, value in (("source", "completed"), ("scope", self.adjacent),
                             ("generation", "9" * 40), ("revision", "9" * 40),
                             ("observed_at", 99), ("complete", 1),
                             ("qa_passed", False), ("sha256", "0" * 64)):
            with self.subTest(field=field):
                self.observed[key] = replace(original, pin=replace(original.pin, **{field: value}))
                self.assertEqual(self.layer(self.review())["input_status"], "pin_mismatch")

    def test_payload_mutation_and_self_reported_digest(self):
        key = ("own", "planned")
        original = self.observed[key]
        raw = b"changed"
        self.observed[key] = replace(original, payload=raw)
        self.assertEqual(self.layer(self.review())["input_status"], "payload_mismatch")
        self.observed[key] = FixtureInput(replace(original.pin, sha256=hashlib.sha256(raw).hexdigest()), raw)
        self.assertEqual(self.layer(self.review())["input_status"], "pin_mismatch")

    def test_source_and_scope_substitution(self):
        key = ("own", "planned")
        for other in (("own", "completed"), ("adjacent", "planned")):
            with self.subTest(other=other):
                self.observed[key] = self.observed[other]
                self.assertFalse(self.layer(self.review())["eligible_for_fixture_matching"])

    def test_incomplete_or_unreviewed_even_if_exact(self):
        key = ("own", "planned")
        original = self.observed[key]
        for field in ("complete", "qa_passed"):
            with self.subTest(field=field):
                pin = replace(original.pin, **{field: False})
                self.expected[key] = pin
                self.observed[key] = replace(original, pin=pin)
                self.assertEqual(self.layer(self.review())["input_status"], "incomplete_or_unreviewed")

    def test_window_and_invalid_request(self):
        for bounds in (dict(earliest=101), dict(latest=99)):
            self.assertEqual(self.layer(self.review(**bounds))["input_status"], "outside_window")
        for change in (dict(earliest=True), dict(latest=89), dict(adjacent_scope=self.own),
                       dict(own_scope="unknown"), dict(generation="latest")):
            self.assertEqual(self.review(**change)["status"], "blocked")

    def test_foreign_or_missing_expected_slot(self):
        foreign = self.observed | {("other", "planned"): self.observed["own", "planned"]}
        self.assertEqual(self.review(observed=foreign)["status"], "blocked")
        del self.expected["own", "completed"]
        self.assertEqual(self.review()["status"], "blocked")

    def test_invalid_payload_types_and_bound(self):
        key = ("own", "planned")
        original = self.observed[key]
        for raw in (b"", bytearray(original.payload), b"x" * (MAX_FIXTURE_BYTES + 1)):
            self.observed[key] = replace(original, payload=raw)
            self.assertEqual(self.layer(self.review())["input_status"], "invalid_payload")

    def test_no_adjacent_scope_not_a_negative_result(self):
        own_expected = {k: v for k, v in self.expected.items() if k[0] == "own"}
        own_observed = {k: v for k, v in self.observed.items() if k[0] == "own"}
        result = self.review(adjacent_scope=None, expected=own_expected, observed=own_observed)
        self.assertEqual(result["zones"]["adjacent"]["status"], "not_requested")
        self.assertEqual(result["zones"]["adjacent"]["layers"], {})
        self.assertFalse(result["absence_verified"])
        self.assertEqual(self.review(adjacent_scope=None)["status"], "blocked")

    def test_mixed_expected_source_epoch_rejected(self):
        key = ("adjacent", "planned")
        original = self.observed[key]
        for field, value in (("revision", "9" * 40), ("observed_at", 99)):
            with self.subTest(field=field):
                pin = replace(original.pin, **{field: value})
                self.expected[key] = pin
                self.observed[key] = replace(original, pin=pin)
                self.assertEqual(self.review()["reason"], "mixed_snapshot_epoch")
