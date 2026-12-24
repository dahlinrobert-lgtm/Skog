"""Finite presentation/receipt tests; never a model call or transport."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_message_text_view import (
    DISPLAY_ID, MAX_RECEIPT_BYTES, MESSAGE_ID, SOURCE, WORK_ID, prepare, review,
)
from project_manager_ai_message_mock_adapter import Rehearsal

FIXTURES = Path(__file__).resolve().parents[1] / "docs/ai-reviews/fixtures"
VIEW_SHA = "6299e57e490bb0013cb9c94135bb44239029e470d6473a1c84b5c43855792caf"
CHALLENGE = "A1E2E7946975"


def receipt(**changes):
    msg = dict(status="UTKAST", work_id=WORK_ID, message_id=MESSAGE_ID,
               display_id=DISPLAY_ID, challenge=CHALLENGE,
               reception_mode="text_only_or_summary")
    msg.update(changes)
    return json.dumps(msg).encode("utf-8")


class TextViewTests(unittest.TestCase):
    def setUp(self):
        self.raw = (FIXTURES / "mock-shared-read-001.json").read_bytes()
        self.view_bytes = (FIXTURES / "mock-shared-view-001.txt").read_bytes()
        self.text = self.view_bytes.decode("utf-8")

    def assert_inert(self, result):
        self.assertEqual(result.status, "HOLD")
        for flag in ("execution_allowed", "identity_verified", "provenance_verified"):
            self.assertIs(getattr(result, flag), False)
        if hasattr(result, "model_bytes_verified"):
            self.assertIs(result.model_bytes_verified, False)

    def evaluate(self, submissions, **kw):
        args = dict(raw=self.raw, observed_source=SOURCE, approved_source=SOURCE,
                    presented=self.text, submissions=submissions)
        args.update(kw)
        result = review(**args)
        self.assert_inert(result)
        return result

    def test_exact_published_view(self):
        result = prepare(self.raw, SOURCE, SOURCE)
        self.assert_inert(result)
        self.assertTrue(result.source_bytes_checked)
        self.assertEqual(result.content, self.text)
        self.assertEqual(result.challenge, CHALLENGE)
        self.assertEqual(len(self.view_bytes), 281)
        self.assertEqual(hashlib.sha256(self.view_bytes).hexdigest(), VIEW_SHA)
        self.assertIn("body: " + json.loads(self.raw)["body"], self.text)
        self.assertNotIn(SOURCE.sha256, self.text)
        self.assertNotIn(SOURCE.revision, self.text)

    def test_source_pins_missing_stale_or_conflicting(self):
        for bad in (None, replace(SOURCE, revision="a"*40),
                    replace(SOURCE, blob_sha="0"*40), replace(SOURCE, sha256="0"*64),
                    replace(SOURCE, byte_count=286)):
            for obs, approved in ((bad, SOURCE), (SOURCE, bad), (bad, bad)):
                with self.subTest(obs=obs, approved=approved):
                    r = prepare(self.raw, obs, approved)
                    self.assert_inert(r)
                    self.assertFalse(r.source_bytes_checked)
                    self.assertIsNone(r.content)

    def test_wrong_bytes_fail_even_semantic_equivalence(self):
        for raw in (None, self.raw.decode(), self.raw[:-1],
                    self.raw.replace(b"47.", b"48."),
                    json.dumps(json.loads(self.raw)).encode()):
            r = prepare(raw, SOURCE, SOURCE)
            self.assert_inert(r)
            self.assertFalse(r.source_bytes_checked)
            self.assertIsNone(r.content)

    def test_validator_failure_no_content(self):
        with patch("project_manager_ai_message_text_view.rehearse",
                   return_value=Rehearsal("partial")):
            r = prepare(self.raw, SOURCE, SOURCE)
            self.assert_inert(r)
            self.assertTrue(r.source_bytes_checked)
            self.assertIsNone(r.content)

    def test_missing_source_blocks_receipt_even_if_exact(self):
        r = self.evaluate((("main_ai", receipt()),), raw=None)
        self.assertFalse(r.source_bytes_checked)
        self.assertFalse(r.display_matches)
        self.assertEqual(r.observations, ())
        self.assertEqual(r.matched_slots, ())

    def test_changed_truncated_or_extracted_presentation(self):
        for text in (None, self.text.encode(), self.text.strip(),
                     self.text.replace("blå", "röd"), self.text.split("body:")[0],
                     self.text.replace(CHALLENGE, "0"*12), "summary"):
            r = self.evaluate((("main_ai", receipt()),), presented=text)
            self.assertTrue(r.source_bytes_checked)
            self.assertFalse(r.display_matches)
            self.assertEqual(r.observations, ())

    def test_two_matching_slots_are_text_only(self):
        r = self.evaluate((("main_ai", receipt()), ("reserve_ai", receipt())))
        self.assertTrue(r.source_bytes_checked)
        self.assertTrue(r.display_matches)
        self.assertEqual(r.matched_slots, ("main_ai", "reserve_ai"))
        self.assertEqual([x.classification for x in r.observations], ["TEXT_MATCH_ONLY"]*2)

    def test_exact_echo_not_model_byte_or_identity_proof(self):
        r = self.evaluate((("main_ai", receipt()),))
        self.assertEqual(r.matched_slots, ("main_ai",))
        self.assertFalse(r.model_bytes_verified)
        self.assertFalse(r.identity_verified)
        self.assertFalse(r.provenance_verified)

    def test_unknown_is_not_a_match(self):
        for fields in ({"message_id":"unknown"}, {"challenge":"unknown"},
                       {"reception_mode":"unknown"}, {"display_id":"unknown"}):
            r = self.evaluate((("reserve_ai", receipt(**fields)),))
            self.assertEqual(r.observations[0].classification, "UNKNOWN")
            self.assertEqual(r.matched_slots, ())

    def test_wrong_ids_and_challenge_not_a_match(self):
        for field in ("work_id", "message_id", "display_id", "challenge"):
            r = self.evaluate((("reserve_ai", receipt(**{field:"WRONG"})),))
            self.assertEqual(r.observations[0].reason, "metadata_mismatch")
            self.assertEqual(r.matched_slots, ())

    def test_digest_echo_and_extra_authority_fields_rejected(self):
        for fields in ({"sha256":SOURCE.sha256}, {"byte_count":287},
                       {"execution_allowed":True}, {"provider":"claimed"},
                       {"body":"arbitrary"}, {"reception_mode":"raw_bytes"},
                       {"status":"VERIFIED"}, {"challenge":SOURCE.sha256}):
            r = self.evaluate((("reserve_ai", receipt(**fields)),))
            self.assertEqual(r.observations[0].classification, "REJECT")
            self.assertEqual(r.matched_slots, ())

    def test_strict_schema_and_finite_receipt_budget(self):
        duplicate = receipt()[:-1] + b', "status":"UTKAST"}'
        for raw in (None, b"", b"x"*(MAX_RECEIPT_BYTES+1), receipt().decode(),
                    duplicate, b"[]", b"{}", receipt(challenge=None), b"\xff"):
            r = self.evaluate((("main_ai", raw),))
            self.assertNotEqual(r.observations[0].classification, "TEXT_MATCH_ONLY")
            self.assertEqual(r.matched_slots, ())

    def test_bad_scope_before_receipt_classification(self):
        for bad in ((), [("main_ai", receipt())], (("owner", receipt()),),
                    (("main_ai", receipt()),)*5, (("main_ai",),)):
            r = self.evaluate(bad)
            self.assertEqual(r.reason, "receipt_scope_invalid")
            self.assertEqual(r.observations, ())

    def test_exact_replay_counts_once_within_invocation(self):
        r = self.evaluate((("main_ai", receipt()), ("main_ai", receipt()),
                           ("reserve_ai", receipt())))
        self.assertEqual([x.classification for x in r.observations],
                         ["TEXT_MATCH_ONLY", "REPLAY", "TEXT_MATCH_ONLY"])
        self.assertEqual(r.matched_slots, ("main_ai", "reserve_ai"))

    def test_conflicting_submission_removes_match_without_overwrite(self):
        r = self.evaluate((("main_ai", receipt()), ("reserve_ai", receipt()),
                           ("main_ai", receipt(challenge="wrong")), ("main_ai", receipt())))
        self.assertEqual([x.classification for x in r.observations],
                         ["TEXT_MATCH_ONLY", "TEXT_MATCH_ONLY", "CONFLICT", "REPLAY"])
        self.assertEqual(r.matched_slots, ("reserve_ai",))

    def test_invalid_first_not_replaced_by_later_correct_receipt(self):
        r = self.evaluate((("main_ai", None), ("main_ai", receipt())))
        self.assertEqual([x.classification for x in r.observations], ["UNKNOWN", "CONFLICT"])
        self.assertEqual(r.matched_slots, ())

    def test_new_invocation_has_no_durable_dedup(self):
        for _ in range(2):
            r = self.evaluate((("main_ai", receipt()),))
            self.assertEqual(r.matched_slots, ("main_ai",))


if __name__ == "__main__":
    unittest.main()
