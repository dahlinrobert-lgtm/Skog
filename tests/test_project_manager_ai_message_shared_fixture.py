"""Read-only acceptance of one fixed public synthetic artifact, never a provider receipt."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_message_mock_adapter import (
    Budget, FIXTURE_REVISION, FixturePin, rehearse,
)

FILE = Path(__file__).resolve().parents[1] / "docs/ai-reviews/fixtures/mock-shared-read-001.json"
# Independently retained reference values, not calculated from the received material.
SHA256 = "9f8d2351247b690e43f7b1114b05bc9bd958d5a976da7e1f533cffca227eb37a"
BYTE_COUNT = 287
BLOB_SHA = "e4919dbdce4c31448e1b814d9c8b364897dcb55d"
PIN = FixturePin("mock-shared-read-001", SHA256, BYTE_COUNT, "main_ai")


class SharedFixtureTests(unittest.TestCase):
    def setUp(self):
        self.raw = FILE.read_bytes()

    def observe(self, material):
        fetch = Mock(return_value=material)
        result = rehearse((PIN,), (PIN,), FIXTURE_REVISION, FIXTURE_REVISION,
                          Budget(1, BYTE_COUNT), fetch)
        fetch.assert_called_once_with(PIN)
        self.assertEqual(result.status, "HOLD")
        self.assertIs(result.execution_allowed, False)
        self.assertIs(result.identity_verified, False)
        self.assertIs(result.provenance_verified, False)
        return result

    def assert_rejected(self, material):
        result = self.observe(material)
        self.assertFalse(result.complete)
        self.assertEqual(result.history, ())
        self.assertEqual(result.observations[0].status, "REJECT")
        self.assertFalse(result.observations[0].byte_verified)

    def test_exact_published_candidate_bytes_and_blob(self):
        self.assertEqual(len(self.raw), BYTE_COUNT)
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), SHA256)
        self.assertEqual(hashlib.sha1(b"blob 287\0" + self.raw).hexdigest(), BLOB_SHA)
        self.assertTrue(self.raw.endswith(b"\n"))
        self.assertNotIn(b"\r", self.raw)
        payload = json.loads(self.raw)
        self.assertEqual(payload["work_id"], "PM-036-PCP-MOCK-001")
        self.assertEqual(payload["message_id"], PIN.message_id)
        self.assertEqual(payload["project_revision"], FIXTURE_REVISION)
        self.assertEqual(payload["sender_role"], PIN.sender_role)
        self.assertIsNone(payload["parent"])
        self.assertTrue(payload["body"].endswith("ÅÄÖ-47."))

    def test_two_separate_reads_no_persistent_dedup(self):
        for copy in (self.raw, FILE.read_bytes()):
            result = self.observe(copy)
            self.assertTrue(result.complete)
            self.assertEqual(result.history, (PIN,))
            self.assertTrue(result.observations[0].byte_verified)
            self.assertEqual(result.observations[0].status, "MATERIAL_ONLY")

    def test_summary_is_not_bytes(self):
        for material in ("mock-shared-read-001: ett syntetiskt läsprov",
                         self.raw.decode("utf-8"), None,
                         b"mock-shared-read-001: synthetic read",
                         {"message_id": PIN.message_id, "sha256": SHA256}):
            with self.subTest(kind=type(material)):
                self.assert_rejected(material)

    def test_semantically_equivalent_json_is_not_same_artifact(self):
        payload = json.loads(self.raw)
        for alternate in (json.dumps(payload, sort_keys=True).encode(),
                          json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(),
                          self.raw.replace(b"\n", b"\r\n"),
                          self.raw.rstrip(b"\n")):
            with self.subTest(length=len(alternate)):
                self.assertEqual(json.loads(alternate), payload)
                self.assertNotEqual(alternate, self.raw)
                self.assert_rejected(alternate)

    def test_same_size_changed_text_fails_digest(self):
        alternate = self.raw.replace(b"47.", b"48.")
        self.assertEqual(len(alternate), BYTE_COUNT)
        result = self.observe(alternate)
        self.assertFalse(result.complete)
        self.assertEqual(result.history, ())
        self.assertEqual(result.observations[0].reason, "integrity")
        self.assertFalse(result.observations[0].byte_verified)

    def test_same_size_equivalent_order_or_whitespace_fails_digest(self):
        alternate = self.raw.replace(b'"parent": null', b'"parent" :null')
        self.assertEqual(len(alternate), BYTE_COUNT)
        self.assertEqual(json.loads(alternate), json.loads(self.raw))
        self.assert_rejected(alternate)

    def test_missing_byte_material_no_retry(self):
        fetch = Mock(side_effect=RuntimeError("unavailable"))
        result = rehearse((PIN,), (PIN,), FIXTURE_REVISION, FIXTURE_REVISION,
                          Budget(1, BYTE_COUNT), fetch)
        fetch.assert_called_once_with(PIN)
        self.assertFalse(result.complete)
        self.assertEqual(result.history, ())
        self.assertEqual(result.observations[0].reason, "read_unavailable")
        self.assertFalse(result.execution_allowed)
        self.assertFalse(result.identity_verified)
        self.assertFalse(result.provenance_verified)


if __name__ == "__main__":
    unittest.main()
