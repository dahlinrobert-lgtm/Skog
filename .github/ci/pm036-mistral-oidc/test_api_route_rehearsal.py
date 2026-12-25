"""C1 request/response adversarial fixtures, no provider contact."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from api_route_rehearsal import (
    CENSUS_SCOPE, FLASH, NANO, PROMPT, TARIFF_PIN, MockExchange, encode,
    prepare_request, rehearse, sha,
)
from delegation_order_rehearsal import prepare
from delegation_receipt_rehearsal import digest
from test_delegation_order_rehearsal import empty, spec
from test_delegation_selection_rehearsal import task


def fixtures(kind="completion"):
    pin = sha(PROMPT.encode() if kind == "completion" else CENSUS_SCOPE)
    ts, s = [task(input_sha256=pin)], spec(input_sha256=pin)
    args = dict(tasks=ts, spec=s, prepared_at=1050, order_history=empty(),
                kind=kind, tariff_pin=TARIFF_PIN)
    order = prepare(ts, s, now=1050, history=empty())
    req = prepare_request(**args)
    attempt = dict(work_id=order.work_id, message_id=order.message_id,
                   attempt_at=1051, ordinal=1, mode="fixture_only")
    witness = dict(namespace="mock-api-attempt-witness-v1",
                   request_sha256=req.request_sha256,
                   attempt_sha256=digest("pm036-mock-attempt-v1", attempt),
                   message_id=order.message_id, state="mock_spent", reserved_at=1051)
    if kind == "completion":
        body = dict(id="mock-completion-001", object="chat.completion", created=1052,
                    model=FLASH, choices=[dict(index=0, finish_reason="stop",
                    message=dict(role="assistant", content='{"answer":"even"}'))],
                    usage=dict(prompt_tokens=30, completion_tokens=8, total_tokens=38))
    else:
        body = dict(object="list", data=[dict(id=m, capabilities=dict(completion_chat=True))
                                        for m in (FLASH, NANO)])
    args.update(attempt=attempt, witness=witness,
                witness_pin=digest("pm036-mock-api-witness-v1", witness),
                consumed_messages=[], exchange=MockExchange(req.request_sha256,
                    req.origin, req.path, req.method, "returned", 200, 1500, 1053, encode(body)),
                now=1054)
    return args


def change_body(f, edit):
    data = json.loads(f["exchange"].body)
    edit(data)
    f["exchange"] = replace(f["exchange"], body=encode(data))


class ApiRouteTests(unittest.TestCase):
    def run_fixture(self, f):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")), \
             patch("builtins.open", side_effect=AssertionError("file")):
            r = rehearse(**f)
        for k in ("provider_contacted", "actual_model_verified", "actual_usage_verified",
                  "actual_cost_verified", "independent_authority_verified", "transport_qualified",
                  "dispatch_allowed", "retry_allowed", "execution_allowed", "integration_allowed",
                  "budget_reserved", "grant_allowed", "promotion_evidence"):
            self.assertIs(getattr(r, k), False, k)
        return r

    def denied(self, reason, edit, kind="completion"):
        f = fixtures(kind)
        edit(f)
        r = self.run_fixture(f)
        self.assertEqual((r.disposition, r.reason), ("HOLD", reason))
        self.assertIsNone(r.output_sha256)
        self.assertIsNone(r.receipt_sha256)
        return r

    def response_denied(self, reason, edit, kind="completion"):
        return self.denied(reason, lambda f: change_body(f, edit), kind)

    def test_completion_and_existing_receipt(self):
        r = self.run_fixture(fixtures())
        self.assertEqual((r.disposition, r.reason), ("AWAIT_REVIEW", "fixture_envelope_only"))
        self.assertEqual(r.output_sha256, sha(b'{"answer":"even"}'))
        self.assertEqual((r.fixture_input_tokens, r.fixture_output_tokens,
                          r.fixture_model_cost_micros, r.fixture_host_cost_micros,
                          r.fixture_currency), (30, 8, 46, 4, "EUR"))
        self.assertIsNotNone(r.receipt_sha256)
        self.assertNotIn("even", repr(r))

    def test_request_native_exact(self):
        f = fixtures()
        r = prepare_request(**{k:f[k] for k in ("tasks", "spec", "prepared_at",
                             "order_history", "kind", "tariff_pin")})
        self.assertEqual((r.method, r.origin, r.path), ("POST", "https://api.mistral.ai",
                                                        "/v1/chat/completions"))
        self.assertEqual(json.loads(r.body), dict(model=FLASH, messages=[dict(role="user",
                         content=PROMPT)], n=1, stream=False, max_tokens=24, tool_choice="none"))
        self.assertNotIn("credential", repr(r))
        self.assertEqual(r.request_sha256, f["exchange"].request_sha256)

    def test_census_empty_request_and_no_inference_usage(self):
        f = fixtures("census")
        r = self.run_fixture(f)
        self.assertEqual(r.disposition, "FIXTURE_CENSUS_DRAFT")
        self.assertEqual(r.fixture_candidate_ids, tuple(sorted((FLASH, NANO))))
        self.assertEqual(r.payload_sha256, sha(b""))
        self.assertIsNone(r.fixture_input_tokens)
        self.assertIsNone(r.fixture_model_cost_micros)

    def test_missing_flash(self):
        self.response_denied("flash_not_observed", lambda d: d["data"].pop(0), "census")

    def test_census_unknown_alias_duplicate_or_capability(self):
        for v in ("other", "mistral-5-flash", NANO, [], None):
            self.response_denied("census_scope", lambda d: d["data"][0].update(id=v), "census")
        for v in (False, 1, None):
            self.response_denied("census_scope", lambda d: d["data"][0]["capabilities"].update(
                completion_chat=v), "census")

    def test_census_shape_extra_field(self):
        self.response_denied("census_shape", lambda d: d.update(raw_catalog="extra"), "census")
        self.response_denied("census_scope", lambda d: d["data"][0].update(owner="extra"), "census")

    def test_no_scope_substitution(self):
        for k, v in (("kind", "other"), ("kind", "census"), ("tariff_pin", "0"*64)):
            self.denied("request_scope_or_budget", lambda f: f.update({k:v}))
        self.denied("request_scope_or_budget", lambda f: f["spec"].update(model="mock-mistral-fast"))
        self.denied("request_scope_or_budget", lambda f: f["spec"].update(input_sha256="b"*64))

    def test_pre_dispatch_budget(self):
        for k, v in (("model_tokens", 71), ("model_cost_micros", 95),
                     ("total_cost_cap_micros", 149)):
            self.denied("request_scope_or_budget", lambda f: f["spec"].update({k:v}))

    def test_stop_and_history(self):
        for v in (True, None, 0):
            self.denied("stop", lambda f: f.update(stop=v))
        self.denied("history_or_clock", lambda f: f.update(consumed_messages=[f["attempt"]["message_id"]]))
        self.denied("history_or_clock", lambda f: f.update(consumed_messages=None))
        self.denied("history_or_clock", lambda f: f.update(now=True))

    def test_attempt_binding(self):
        for k, v in (("ordinal", 2), ("ordinal", True), ("mode", "live"),
                     ("work_id", "mock-work-002"), ("attempt_at", 1049), ("attempt_at", 1200)):
            self.denied("attempt_binding", lambda f: f["attempt"].update({k:v}))
        self.denied("attempt_binding", lambda f: f["attempt"].update(credential="extra"))

    def test_witness_pin_and_semantics(self):
        self.denied("witness_binding", lambda f: f.update(witness_pin="9"*64))
        for k, v in (("state", "unused"), ("reserved_at", 1052), ("namespace", "other"),
                     ("request_sha256", "9"*64), ("attempt_sha256", "8"*64)):
            def bad(f):
                f["witness"][k] = v
                f["witness_pin"] = digest("pm036-mock-api-witness-v1", f["witness"])
            self.denied("witness_binding", bad)

    def test_transport_injected_data_only(self):
        self.denied("transport_binding_or_time", lambda f: f.update(exchange=lambda: self.fail()))
        for k, v in (("origin", "https://other.invalid"), ("path", "/v1/models"),
                     ("method", "GET"), ("request_sha256", "0"*64), ("redirected", True),
                     ("redirected", 0)):
            self.denied("transport_binding_or_time", lambda f: f.update(
                exchange=replace(f["exchange"], **{k:v})))

    def test_time_and_expiry(self):
        for k, v in (("elapsed_ms", 30001), ("elapsed_ms", 0), ("elapsed_ms", True),
                     ("elapsed_ms", 2001), ("observed_at", 1050), ("observed_at", 1055)):
            self.denied("transport_binding_or_time", lambda f: f.update(
                exchange=replace(f["exchange"], **{k:v})))
        self.denied("transport_binding_or_time", lambda f: f.update(now=1200))

    def test_timeout_unknown_and_http_errors(self):
        for outcome in ("timeout", "unknown", "failed", None):
            self.denied("fixture_transport_not_returned", lambda f: f.update(
                exchange=replace(f["exchange"], outcome=outcome)))
        for status in (301, 401, 429, 500, True, None):
            self.denied("http_status", lambda f: f.update(exchange=replace(f["exchange"], status=status)))

    def test_reject_bad_bytes_duplicate_nested_float_nonfinite(self):
        for raw in (b"", b"\xff", b"{}", b'{"a":1,"a":2}', b'{"a":{"b":1,"b":2}}',
                    b'{"a":NaN}', b'{"a":1.0}', b"["*2000+b"]"*2000, b" "*8193):
            reason = "completion_binding" if raw == b"{}" else "invalid_response_json"
            self.denied(reason, lambda f: f.update(exchange=replace(f["exchange"], body=raw)))

    def test_census_bytes_cap(self):
        self.denied("invalid_response_json", lambda f: f.update(
            exchange=replace(f["exchange"], body=b" "*(256*1024+1))), "census")

    def test_completion_identity(self):
        for k, v in (("model", NANO), ("model", "mistral-5-flash"), ("id", "real-id"),
                     ("object", "list"), ("created", 1054)):
            self.response_denied("completion_binding", lambda d: d.update({k:v}))
        self.response_denied("completion_binding", lambda d: d.update(extra="no"))

    def test_usage_malformed_and_unknown(self):
        for v in (0, True, -1, None, "8"):
            self.response_denied("usage_unknown_or_inconsistent",
                                 lambda d: d["usage"].update(completion_tokens=v))
        self.response_denied("usage_unknown_or_inconsistent", lambda d: d["usage"].update(total_tokens=99))
        self.response_denied("usage_unknown_or_inconsistent", lambda d: d["usage"].update(extra=1))

    def test_over_budget_preserves_fixture_measurement(self):
        r = self.response_denied("fixture_budget_exceeded", lambda d: d["usage"].update(
            prompt_tokens=49, completion_tokens=25, total_tokens=74))
        self.assertEqual((r.fixture_input_tokens, r.fixture_output_tokens,
                          r.fixture_model_cost_micros), (49, 25, 99))

    def test_exact_budget_boundary(self):
        f = fixtures()
        change_body(f, lambda d: d["usage"].update(prompt_tokens=48, completion_tokens=24,
                                                  total_tokens=72))
        self.assertEqual(self.run_fixture(f).fixture_model_cost_micros, 96)

    def test_choice_reject_truncation_or_multiple(self):
        self.response_denied("completion_choice", lambda d: d["choices"].append(d["choices"][0]))
        self.response_denied("completion_choice", lambda d: d["choices"][0].update(finish_reason="length"))
        self.response_denied("completion_choice", lambda d: d["choices"][0].update(index=True))

    def test_tools_reasoning_and_content_rejected(self):
        for k, v in (("tool_calls", []), ("reasoning", "mock"), ("content", []),
                     ("content", ""), ("content", "\ud800"), ("role", "tool")):
            r = self.response_denied("completion_content", lambda d: d["choices"][0]["message"].update({k:v}))
            self.assertEqual(r.fixture_model_cost_micros, 46)

    def test_application_rubric_is_separate(self):
        f = fixtures()
        change_body(f, lambda d: d["choices"][0]["message"].update(content="not JSON; do not execute"))
        r = self.run_fixture(f)
        self.assertEqual(r.disposition, "AWAIT_REVIEW")
        self.assertNotIn("do not execute", repr(r))

    def test_replay_is_not_persistent_anti_replay(self):
        f = fixtures()
        a, b = self.run_fixture(f), self.run_fixture(f)
        self.assertEqual(a, b)
        self.assertFalse(a.dispatch_allowed)


if __name__ == "__main__":
    unittest.main()
