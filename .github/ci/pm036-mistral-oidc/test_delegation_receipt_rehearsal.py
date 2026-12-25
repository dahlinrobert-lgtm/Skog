"""Synthetic fixture-only receipt tests; no actual Mistral or reviewer."""
import unittest
from unittest.mock import patch

from delegation_order_rehearsal import prepare
from delegation_receipt_rehearsal import observe, digest
from test_delegation_order_rehearsal import spec, empty
from test_delegation_selection_rehearsal import task


def fixtures():
    ts, s = [task()], spec()
    order = prepare(ts, s, now=1050, history=empty())
    a = dict(work_id=order.work_id, message_id=order.message_id, attempt_at=1051,
             ordinal=1, mode="fixture_only")
    r = dict(attempt_sha256=digest("pm036-mock-attempt-v1", a),
             work_id=order.work_id, message_id=order.message_id,
             provider=s["provider"], model=s["model"], input_sha256=s["input_sha256"],
             source_commit=s["source_commit"], status="returned", observed_at=1060,
             output_sha256="9"*64, tokens=70, cost_micros=80, currency="EUR")
    v = dict(response_sha256=digest("pm036-mock-response-v1", r),
             reviewer=s["reviewer"], rubric_sha256=s["rubric_sha256"],
             reviewed_at=1070, decision="pass", tokens=30, cost_micros=40, currency="EUR")
    return dict(tasks=ts, spec=s, prepared_at=1050, order_history=empty(),
                attempt=a, response=r, review=v, consumed_messages=[], now=1071)


class Receipts(unittest.TestCase):
    def run_fixture(self, edits=None, rebind=False):
        f = fixtures()
        if edits:
            edits(f)
        if rebind:
            f["review"]["response_sha256"] = digest("pm036-mock-response-v1", f["response"])
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            z = observe(**f)
        for k in ("provider_contacted", "actual_usage_verified", "actual_model_verified",
                  "actual_review_verified", "dispatch_allowed", "retry_allowed",
                  "execution_allowed", "integration_allowed", "budget_reserved",
                  "grant_allowed", "promotion_evidence", "transport_qualified"):
            self.assertIs(getattr(z, k), False)
        return z

    def denial(self, reason, edits, rebind=False):
        z = self.run_fixture(edits, rebind)
        self.assertEqual((z.disposition, z.reason), ("HOLD", reason))
        return z

    def test_success_fixture_only(self):
        z = self.run_fixture()
        self.assertEqual(z.disposition, "REVIEWED_FIXTURE_DRAFT")
        self.assertEqual(z.mock_model, "mock-mistral-general")
        self.assertEqual((z.model_tokens, z.model_cost_micros, z.review_tokens,
                          z.review_cost_micros), (70, 80, 30, 40))
        self.assertEqual(z.review_status, "pass")
        self.assertTrue(z.response_sha256)

    def test_no_review_yet(self):
        z = self.run_fixture(lambda f: f.update(review=None))
        self.assertEqual(z.disposition, "AWAIT_REVIEW")
        self.assertIsNone(z.review_tokens)

    def test_order_recomputed(self):
        self.denial("order_not_eligible", lambda f: f["tasks"][0].update(stop_clear="no"))

    def test_unknown_history(self):
        for h in (None, {}, ["bad"], ["mock-msg-"+"a"*64]*2):
            self.denial("history_unknown", lambda f: f.update(consumed_messages=h))

    def test_duplicate(self):
        self.denial("duplicate_response", lambda f: f.update(
            consumed_messages=[f["attempt"]["message_id"]]))

    def test_attempt_binding(self):
        for k, v in (("ordinal", True), ("ordinal", 2), ("mode","live"),
                     ("work_id","mock-work-002"), ("attempt_at",1049),
                     ("attempt_at",1200), ("message_id","bad")):
            self.denial("attempt_binding", lambda f: f["attempt"].update({k:v}))

    def test_response_shape(self):
        for key in ("raw_output", "tool_call", "credential"):
            self.denial("response_shape", lambda f: f["response"].update({key:"x"}))

    def test_response_correlation(self):
        for k,v in (("attempt_sha256","8"*64), ("work_id","mock-work-002"),
                    ("message_id","mock-msg-"+"8"*64), ("model","mock-mistral-fast"),
                    ("provider","other"), ("input_sha256","8"*64), ("source_commit","8"*40)):
            self.denial("response_binding", lambda f: f["response"].update({k:v}), True)

    def test_bad_output_or_time(self):
        for k,v in (("status","success"), ("output_sha256",None),
                    ("observed_at",1050), ("observed_at",1072), ("observed_at",True)):
            self.denial("response_semantics", lambda f: f["response"].update({k:v}), True)

    def test_non_return_outcomes_preserve_usage(self):
        for status in ("failed","timeout","unknown"):
            z = self.denial("provider_fixture_"+status, lambda f: f["response"].update(
                status=status, output_sha256=None), True)
            self.assertEqual(z.model_tokens,70)
            self.assertEqual(z.model_cost_micros,80)
            self.assertIsNone(z.review_status)

    def test_timeout_unknown_never_zero(self):
        z = self.denial("provider_fixture_timeout", lambda f: f["response"].update(
            status="timeout", output_sha256=None, tokens=None, cost_micros=None), True)
        self.assertIsNone(z.model_tokens)
        self.assertIsNone(z.model_cost_micros)

    def test_non_return_cannot_have_output(self):
        self.denial("response_semantics", lambda f: f["response"].update(status="timeout"))

    def test_unknown_model_usage(self):
        for key,v in (("tokens",None), ("tokens",True), ("cost_micros",-1), ("currency","USD")):
            z = self.denial("model_usage_unknown", lambda f: f["response"].update({key:v}), True)
            if key == "currency":
                self.assertIsNone(z.model_cost_micros)
                self.assertEqual(z.model_tokens,70)

    def test_over_budget_preserved(self):
        z = self.denial("model_budget_exceeded", lambda f: f["response"].update(tokens=101), True)
        self.assertEqual(z.model_tokens,101)

    def test_expiry_preserves_accounting(self):
        z = self.denial("expired", lambda f: f.update(now=1200))
        self.assertEqual(z.model_cost_micros,80)
        self.assertEqual(z.review_cost_micros,40)

    def test_review_accounting_survives_model_hold(self):
        z = self.denial("model_usage_unknown", lambda f: f["response"].update(tokens=None), True)
        self.assertIsNone(z.model_tokens)
        self.assertEqual(z.review_cost_micros,40)
        z = self.denial("model_budget_exceeded", lambda f: f["response"].update(tokens=101), True)
        self.assertEqual(z.review_tokens,30)

    def test_review_bound_to_exact_response(self):
        self.denial("review_binding", lambda f: f["response"].update(output_sha256="8"*64))
        for key,value in (("reviewer","mock-mistral"), ("rubric_sha256","8"*64),
                          ("response_sha256","8"*64)):
            self.denial("review_binding", lambda f: f["review"].update({key:value}))

    def test_review_shape(self):
        self.denial("review_shape", lambda f: f["review"].update(instructions="merge"))

    def test_review_time_or_decision(self):
        for key,value in (("reviewed_at",1059), ("reviewed_at",1072), ("decision","approved")):
            self.denial("review_semantics", lambda f: f["review"].update({key:value}))

    def test_review_usage_unknown(self):
        for key,value in (("tokens",True), ("cost_micros",None), ("currency","USD")):
            self.denial("review_usage_unknown", lambda f: f["review"].update({key:value}))

    def test_review_overrun_and_rejection(self):
        z = self.denial("review_or_total_budget_exceeded", lambda f: f["review"].update(tokens=51))
        self.assertEqual(z.review_tokens,51)
        for decision in ("reject","unknown"):
            z = self.denial("review_not_passed", lambda f: f["review"].update(decision=decision))
            self.assertEqual(z.review_cost_micros,40)

    def test_no_automatic_custody_claim(self):
        self.assertEqual(self.run_fixture(), self.run_fixture())


if __name__ == "__main__":
    unittest.main()
