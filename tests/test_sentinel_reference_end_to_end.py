"""Integrated synthetic acceptance rehearsal; no real source/model operation."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from scripts import sentinel_reference_result_custody as custody
from scripts.sentinel_reference_blind_batch import (
    freeze_synthetic_review_batch, reconcile_synthetic_review_batch,
)
from scripts.sentinel_reference_post_review import audit_synthetic_post_review
from scripts.sentinel_reference_evaluation_intent import freeze_synthetic_evaluation_intent
from scripts.sentinel_reference_scoped_result import (
    SyntheticScopedResult, freeze_synthetic_result_scope, build_synthetic_scoped_result,
    verify_synthetic_scoped_result,
)
from test_sentinel_reference_post_review import context, submission, sha
from test_sentinel_reference_evaluation_intent import INTENT
from test_sentinel_reference_scoped_result import KEY


def review_chain(ctx, votes):
    plan = freeze_synthetic_review_batch(**ctx)
    args = ctx | {"plan": plan, "expected_plan_sha256": sha(plan),
                  "submissions": votes}
    receipt = reconcile_synthetic_review_batch(**args)
    args |= {"receipt": receipt, "expected_receipt_sha256": sha(receipt)}
    report = audit_synthetic_post_review(**args)
    return args | {"report": report, "expected_report_sha256": sha(report), "intent": INTENT}


def reserve_chain(path, reviewed):
    intent = freeze_synthetic_evaluation_intent(**reviewed)
    private = reviewed | {"frozen_intent": intent, "expected_intent_sha256": sha(intent),
                          "fixture_scope_key": KEY}
    scope = freeze_synthetic_result_scope(**private)
    frozen = private | {"scope": scope, "expected_scope_sha256": sha(scope)}
    custody.initialize_synthetic_result_custody(path, **frozen)
    return frozen


def public_submission(scope, pin):
    """Stand-in for a separate result producer, sees no classes or raw group IDs."""
    tokens = json.loads(scope)["tokens"]
    values = tuple(SyntheticScopedResult(t, bytes([i])*32) for i,t in enumerate(tokens,1))
    claim = build_synthetic_scoped_result(scope, expected_scope_sha256=pin,
                                          results=values, confirm_synthetic=True)
    return {"results": values, "claim": claim, "expected_claim_sha256": sha(claim)}


class EndToEndAcceptance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "fixture.sqlite"
        self.ctx = context()
        self.votes = tuple(submission(a) for a in self.ctx["assignments"])

    def test_complete_ordered_fixture_from_frozen_frame_to_receipt(self):
        reviewed = review_chain(self.ctx, self.votes)
        report = json.loads(reviewed["report"])
        self.assertEqual(report["selected_row_count"], 6)
        self.assertEqual(report["selected_group_count"], 5)
        self.assertEqual(report["test_binary_candidate_group_count"], 2)
        frozen = reserve_chain(self.path, reviewed)
        # No dummy result or claim exists in the reservation inputs.
        self.assertNotIn("claim", frozen)
        self.assertNotIn("results", frozen)
        self.assertTrue(self.path.is_file())
        public = json.loads(frozen["scope"])
        self.assertEqual(public["token_count"], 2)
        self.assertFalse(set(public) & {"reviewed_groups", "group_id", "row_id", "class", "split"})
        # Only the scope and separately retained pin cross this fixture boundary.
        claims = public_submission(frozen["scope"], frozen["expected_scope_sha256"])
        chain = frozen | claims
        self.assertIsNone(custody.recover_synthetic_result_receipt(self.path, **chain))
        accepted = custody.consume_synthetic_result(self.path, **chain)
        self.assertEqual(custody.recover_synthetic_result_receipt(self.path, **chain), accepted)
        with self.assertRaises(ValueError):
            custody.consume_synthetic_result(self.path, **chain)
        for obj in (report, json.loads(frozen["frozen_intent"]), public,
                    json.loads(claims["claim"]), verify_synthetic_scoped_result(**chain),
                    json.loads(accepted)):
            self.assertIs(obj["model_evaluation_authorized"], False)
            for name in ("real_reference_verified", "actual_model_execution_verified",
                         "statistical_independence_verified", "trusted_time_verified",
                         "actual_blinding_verified"):
                if name in obj:
                    self.assertIs(obj[name], False)
        self.assertEqual(json.loads(accepted)["claim_sha256"], claims["expected_claim_sha256"])

    def test_missing_review_blocks_before_custody_creation(self):
        reviewed = review_chain(self.ctx, self.votes[:-1])
        self.assertTrue(json.loads(reviewed["report"])["blockers"])
        with self.assertRaises(ValueError):
            reserve_chain(self.path, reviewed)
        self.assertFalse(self.path.exists())

    def test_substituted_upstream_or_incomplete_results_never_consume(self):
        frozen = reserve_chain(self.path, review_chain(self.ctx, self.votes))
        chain = frozen | public_submission(frozen["scope"], frozen["expected_scope_sha256"])
        for patch in ({"expected_plan_sha256": "0"*64},
                      {"results": chain["results"][:-1]},
                      {"confirm_synthetic": False}):
            with self.assertRaises(ValueError):
                custody.consume_synthetic_result(self.path, **(chain | patch))
        self.assertIsNone(custody.recover_synthetic_result_receipt(self.path, **chain))
        receipt = custody.consume_synthetic_result(self.path, **chain)
        self.assertEqual(custody.recover_synthetic_result_receipt(self.path, **chain), receipt)


if __name__ == "__main__":
    unittest.main()
