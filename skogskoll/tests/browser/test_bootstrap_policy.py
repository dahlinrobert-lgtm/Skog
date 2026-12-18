import copy
import unittest

import bootstrap_policy as m


def fixtures():
    def sha(i):
        return f"{i:064x}"
    plan = dict(scope=m.SCOPE, target_id="synthetic-owner", architecture="AMD64",
                manifest_sha256=sha(1), limits=dict(m.LIMITS),
                artifacts={role: dict(payload_sha256=sha(10 + i),
                                      signature_ref_sha256=sha(20 + i))
                           for i, role in enumerate(m.ARTIFACTS)})
    context = dict(scope=m.SCOPE, verifier_host_id="synthetic-host",
                   reviewer_id="synthetic-reviewer", image_sha256=sha(2),
                   host_provenance_sha256=sha(3), reviewed_at=100, expires_at=1500,
                   tools={role: dict(executable_sha256=sha(30 + i),
                                     dependency_sha256=sha(40 + i),
                                     origin_evidence_sha256=sha(50 + i),
                                     security_review_sha256=sha(60 + i),
                                     supported=True, isolated=True)
                          for i, role in enumerate(m.ROLES)},
                   anchors={
                       "gnupg": dict(scheme="openpgp", primary_fingerprint="A" * 40,
                                     key_sha256=sha(70), anchor_evidence_sha256=sha(71)),
                       "curl": dict(scheme="openpgp", primary_fingerprint="B" * 40,
                                    key_sha256=sha(72), anchor_evidence_sha256=sha(73)),
                       "python": dict(scheme="sigstore", identity="hugo@python.org",
                                      issuer="https://github.com/login/oauth",
                                      trusted_root_sha256=sha(74), anchor_evidence_sha256=sha(75)),
                   })
    approval = dict(scope=m.SCOPE, owner_id=plan["target_id"], plan_sha256=m.digest(plan),
                    context_sha256=m.digest(context), approved=True, issued_at=200, expires_at=500)
    return plan, context, approval


class BootstrapPolicyTests(unittest.TestCase):
    def setUp(self):
        self.plan, self.context, self.approval = fixtures()
        self.plan_pin, self.context_pin = m.digest(self.plan), m.digest(self.context)

    def evaluate(self, now=250, *, repin=False):
        if repin:
            self.plan_pin, self.context_pin = m.digest(self.plan), m.digest(self.context)
            self.approval.update(plan_sha256=self.plan_pin, context_sha256=self.context_pin)
        result = m.assess(self.plan, self.context, self.approval, now=now,
                          expected_plan_sha256=self.plan_pin, expected_context_sha256=self.context_pin)
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["google_requests"], 0)
        self.assertTrue(all(result[k] is False for k in ("acquisition_allowed",
                        "installation_allowed", "google_requests_allowed", "browser_execution_allowed")))
        return result

    def rejected(self, reason, **kwargs):
        result = self.evaluate(**kwargs)
        self.assertFalse(result["fixture_ready"])
        self.assertEqual(result["reason"], reason)

    def test_complete_rehearsal_never_authorizes(self):
        self.assertTrue(self.evaluate()["fixture_ready"])

    def test_unknown_gpg_digest(self):
        self.plan["artifacts"]["gnupg"]["payload_sha256"] = None
        self.rejected("invalid_digest", repin=True)

    def test_missing_tool(self):
        del self.context["tools"]["sigstore"]
        self.rejected("unexpected_fields", repin=True)

    def test_unsupported_tool(self):
        self.context["tools"]["openpgp"]["supported"] = False
        self.rejected("missing_positive_evidence", repin=True)

    def test_truthy_not_boolean(self):
        self.context["tools"]["https"]["isolated"] = 1
        self.rejected("missing_positive_evidence", repin=True)

    def test_same_host(self):
        self.context["verifier_host_id"] = self.plan["target_id"]
        self.rejected("nonindependent_context", repin=True)

    def test_tool_is_payload(self):
        self.context["tools"]["openpgp"]["executable_sha256"] = self.plan["artifacts"]["gnupg"]["payload_sha256"]
        self.rejected("candidate_or_mixed_verifier", repin=True)

    def test_mixed_tool(self):
        self.context["tools"]["sigstore"]["executable_sha256"] = self.context["tools"]["openpgp"]["executable_sha256"]
        self.rejected("candidate_or_mixed_verifier", repin=True)

    def test_swapped_pgp_anchor(self):
        self.context["anchors"]["curl"]["primary_fingerprint"] = self.context["anchors"]["gnupg"]["primary_fingerprint"]
        self.rejected("mixed_anchors", repin=True)

    def test_short_key_id(self):
        self.context["anchors"]["gnupg"]["primary_fingerprint"] = "ABCDEF12"
        self.rejected("wrong_anchor", repin=True)

    def test_wrong_sigstore_issuer(self):
        self.context["anchors"]["python"]["issuer"] = "https://example.invalid"
        self.rejected("wrong_anchor", repin=True)

    def test_missing_root(self):
        self.context["anchors"]["python"]["trusted_root_sha256"] = None
        self.rejected("invalid_digest", repin=True)

    def test_pin_drift(self):
        self.context["image_sha256"] = "a" * 64
        self.rejected("pin_mismatch")

    def test_changed_manifest(self):
        self.plan["manifest_sha256"] = "b" * 64
        self.rejected("pin_mismatch")

    def test_approval_binding(self):
        self.approval["context_sha256"] = "c" * 64
        self.rejected("approval_binding")

    def test_expired_approval(self):
        self.rejected("stale_approval", now=500)

    def test_context_expiry(self):
        self.rejected("stale_context", now=1500)

    def test_future_review(self):
        self.rejected("stale_context", now=99)

    def test_wrong_scope(self):
        self.approval["scope"] = "real_acquisition"
        self.rejected("wrong_scope")

    def test_missing_approval(self):
        self.approval = None
        self.rejected("unexpected_fields")

    def test_wrong_owner(self):
        self.approval["owner_id"] = "synthetic-other-owner"
        self.rejected("wrong_owner")

    def test_boolean_clock(self):
        self.rejected("invalid_time_or_limit", now=True)

    def test_excess_requests(self):
        self.plan["limits"]["requests"] = 7
        self.rejected("changed_limits", repin=True)

    def test_wrong_architecture(self):
        self.plan["architecture"] = "ARM64"
        self.rejected("wrong_scope", repin=True)

    def test_extra_authorization_field(self):
        self.approval["execution_allowed"] = True
        self.rejected("unexpected_fields")

    def test_cross_plan_approval(self):
        original = copy.deepcopy(self.approval)
        self.plan["manifest_sha256"] = "d" * 64
        self.plan_pin = m.digest(self.plan)
        self.approval = original
        self.rejected("approval_binding")


if __name__ == "__main__":
    unittest.main()
