from dataclasses import replace
import hashlib
import hmac
import json
import unittest

from scripts.sentinel_reference_scoped_result import (
    SCOPE_SCHEMA, SyntheticScopedResult, freeze_synthetic_result_scope,
    build_synthetic_scoped_result, verify_synthetic_scoped_result,
)
from scripts.sentinel_reference_evaluation_intent import freeze_synthetic_evaluation_intent
from test_sentinel_reference_evaluation_intent import reviewed, INTENT
from test_sentinel_reference_post_review import context, sha

KEY = b"k" * 32


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def prepared(ctx=None, key=KEY):
    ctx = reviewed(context()) if ctx is None else ctx
    intent = freeze_synthetic_evaluation_intent(**ctx)
    inputs = ctx | {"frozen_intent": intent, "expected_intent_sha256": sha(intent), "fixture_scope_key": key}
    scope = freeze_synthetic_result_scope(**inputs)
    results = tuple(SyntheticScopedResult(t, bytes([i])*32) for i, t in enumerate(json.loads(scope)["tokens"], 1))
    projected = {"scope": scope, "expected_scope_sha256": sha(scope), "results": results, "confirm_synthetic": True}
    claim = build_synthetic_scoped_result(**projected)
    return inputs | projected | {"claim": claim, "expected_claim_sha256": sha(claim)}


class ScopedResult(unittest.TestCase):
    def public(self, ctx, **changes):
        args = {k: ctx[k] for k in ("scope", "expected_scope_sha256", "results", "confirm_synthetic")}
        return build_synthetic_scoped_result(**(args | changes))

    def test_scope_exact_schema_opaque_tokens_and_fixed_test_count(self):
        c = prepared()
        obj = json.loads(c["scope"])
        self.assertEqual(set(obj), {"schema", "synthetic_only", "intent_sha256", "model_sha256",
                                    "protocol_sha256", "tokens", "token_count", "model_evaluation_authorized"})
        self.assertEqual(obj["token_count"], 2)
        private = json.loads(c["frozen_intent"])
        expected = sorted(hmac.new(KEY, canonical([SCOPE_SCHEMA, c["expected_intent_sha256"], gid]),
                                   hashlib.sha256).hexdigest() for gid in private["binary_test_group_ids"])
        self.assertEqual(expected, obj["tokens"])
        for forbidden in (b"reviewed_groups", b"group_id", b"row_id", b"positive_harvest",
                          b"negative_stable", b"duplicate", b"run-a", b"intent-a", b"other_change"):
            self.assertNotIn(forbidden, c["scope"])
        self.assertNotIn(KEY, c["scope"])

    def test_public_result_builder_has_no_private_inputs(self):
        c = prepared()
        obj = json.loads(self.public(c))
        self.assertEqual(obj["result_count"], 2)
        self.assertEqual(obj["scope_sha256"], c["expected_scope_sha256"])
        self.assertEqual(obj["intent_sha256"], c["expected_intent_sha256"])
        self.assertEqual(obj["model_sha256"], INTENT.model_sha256)
        self.assertEqual(obj["protocol_sha256"], INTENT.protocol_sha256)
        self.assertEqual(obj["results"], [{"token": r.token, "dummy_payload_sha256": sha(r.dummy_payload)}
                                          for r in c["results"]])
        self.assertFalse(obj["model_evaluation_authorized"])
        self.assertNotIn("reviewed_fixture_class", str(obj))
        self.assertNotIn("accuracy", obj)

    def test_exact_private_rebuild_and_false_authority_flags(self):
        c = prepared()
        obj = verify_synthetic_scoped_result(**c)
        self.assertTrue(obj["exact_rebuild_verified"])
        self.assertTrue(obj["complete_dummy_token_set_verified"])
        for flag in ("actual_blinding_verified", "actual_model_execution_verified",
                     "one_use_consumption_verified", "real_reference_verified", "model_evaluation_authorized"):
            self.assertIs(obj[flag], False)

    def test_missing_extra_duplicate_and_unknown_results(self):
        c = prepared()
        a, b = c["results"]
        for results in ((a,), (), (a,b,b), (a,a), (a,replace(b,token="0"*64))):
            with self.subTest(results=results), self.assertRaises(ValueError):
                self.public(c, results=results)

    def test_wrong_payload_type_or_size(self):
        c = prepared()
        a, b = c["results"]
        for payload in (b"", b"x"*31, b"x"*33, bytearray(32), "x"*32, None):
            with self.assertRaises(ValueError):
                self.public(c, results=(a, replace(b,dummy_payload=payload)))
        with self.assertRaises(ValueError):
            self.public(c, results=[a,b])

    def test_order_invariant_and_identical_dummy_payload_allowed(self):
        c = prepared()
        self.assertEqual(self.public(c, results=tuple(reversed(c["results"]))), c["claim"])
        a, b = c["results"]
        raw = self.public(c, results=(a, replace(b, dummy_payload=a.dummy_payload)))
        self.assertEqual(json.loads(raw)["result_count"], 2)
        self.assertNotEqual(raw, c["claim"])

    def test_changed_key_or_run_changes_every_token(self):
        c = prepared()
        changed_key = prepared(key=b"z"*32)
        new_run = prepared(reviewed(context()) | {"intent": replace(INTENT,run_id="run-b")})
        original = set(json.loads(c["scope"])["tokens"])
        for x in (changed_key, new_run):
            self.assertFalse(original & set(json.loads(x["scope"])["tokens"]))
            with self.assertRaises(ValueError):
                self.public(x, results=c["results"])
        with self.assertRaises(ValueError):
            verify_synthetic_scoped_result(**(c | {"fixture_scope_key": b"z"*32}))

    def test_scope_tampering_and_repin_private_rebuild(self):
        c = prepared()
        obj = json.loads(c["scope"])
        obj["tokens"][0] = "0"*64
        obj["tokens"].sort()
        modified = canonical(obj)
        with self.assertRaises(ValueError):
            self.public(c, scope=modified)
        # A caller can create a locally self-consistent fake public scope;
        # private verification must compare with the actual expected intent.
        new_results = tuple(SyntheticScopedResult(t,b"x"*32) for t in obj["tokens"])
        fake_claim = self.public(c, scope=modified,expected_scope_sha256=sha(modified),results=new_results)
        with self.assertRaises(ValueError):
            verify_synthetic_scoped_result(**(c | {"scope":modified, "expected_scope_sha256":sha(modified),
                "results":new_results,"claim":fake_claim,"expected_claim_sha256":sha(fake_claim)}))

    def test_malformed_scope_schema_and_canonical_encoding(self):
        c = prepared()
        obj = json.loads(c["scope"])
        for changes in ({"token_count": True}, {"token_count": 1}, {"tokens": list(reversed(obj["tokens"]))},
                        {"tokens": [obj["tokens"][0]]*2}, {"model_evaluation_authorized": True},
                        {"reviewed_fixture_class": "positive_harvest"}, {"model_sha256": "bad"}):
            raw = canonical(obj | changes)
            with self.assertRaises(ValueError):
                self.public(c, scope=raw, expected_scope_sha256=sha(raw))
        for raw in (c["scope"]+b" ",b"{}",b"[",b"\xff",b"x"*(128*1024+1)):
            with self.assertRaises(ValueError):
                self.public(c, scope=raw, expected_scope_sha256=sha(raw))

    def test_swapped_dummy_payloads_and_claim_rehash_rejected(self):
        c = prepared()
        a,b = c["results"]
        swapped = (replace(a,dummy_payload=b.dummy_payload),replace(b,dummy_payload=a.dummy_payload))
        modified = self.public(c, results=swapped)
        self.assertNotEqual(modified,c["claim"])
        # Old claim fails against changed expected submissions, and rehashed
        # replacement claim fails against originally expected submissions.
        for patch in ({"results":swapped},
                      {"claim":modified,"expected_claim_sha256":sha(modified)},
                      {"claim":modified,"results":swapped}):
            with self.assertRaises(ValueError):
                verify_synthetic_scoped_result(**(c | patch))

    def test_substituted_intent_or_upstream_inputs_rejected(self):
        c = prepared()
        changed = prepared(reviewed(context()) | {"intent":replace(INTENT, model_sha256="c"*64)})
        for patch in ({"frozen_intent":changed["frozen_intent"],"expected_intent_sha256":changed["expected_intent_sha256"],
                      "intent":changed["intent"]},
                      {"expected_report_sha256":"0"*64},
                      {"submissions":c["submissions"][:-1]}):
            with self.assertRaises(ValueError):
                verify_synthetic_scoped_result(**(c | patch))

    def test_duplicate_json_key_and_claim_flag_manipulation(self):
        c = prepared()
        duplicate = c["scope"].replace(b'"synthetic_only":true', b'"synthetic_only":false,"synthetic_only":true')
        with self.assertRaises(ValueError):
            self.public(c,scope=duplicate,expected_scope_sha256=sha(duplicate))
        obj = json.loads(c["claim"])
        obj["model_evaluation_authorized"] = True
        changed = canonical(obj)
        with self.assertRaises(ValueError):
            verify_synthetic_scoped_result(**(c | {"claim":changed,"expected_claim_sha256":sha(changed)}))

    def test_repeat_verification_is_not_one_use_consumption(self):
        c = prepared()
        self.assertEqual(self.public(c), self.public(c))
        first = verify_synthetic_scoped_result(**c)
        second = verify_synthetic_scoped_result(**c)
        self.assertEqual(first, second)
        self.assertFalse(second["one_use_consumption_verified"])

    def test_confirmation_and_key_validation(self):
        c = prepared()
        for key in (None, b"x"*31, b"x"*33, bytearray(32), "x"*32):
            with self.assertRaises(ValueError):
                verify_synthetic_scoped_result(**(c | {"fixture_scope_key":key}))
        for confirm in (False,None,1):
            with self.assertRaises(ValueError):
                self.public(c, confirm_synthetic=confirm)
            with self.assertRaises(ValueError):
                verify_synthetic_scoped_result(**(c | {"confirm_synthetic":confirm}))


if __name__ == "__main__":
    unittest.main()
