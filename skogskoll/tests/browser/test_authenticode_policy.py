import copy
import unittest

import authenticode_policy as m


class AuthenticodePolicyTests(unittest.TestCase):
    def setUp(self):
        self.now = 200000
        self.plan = dict(scope=m.SCOPE, artifact_sha256="a"*64, bytes=12345,
                         leaf_sha256="b"*64, publisher="Synthetic publisher",
                         issuer="Synthetic issuer", serial="0123AB",
                         signer_root_sha256="c"*64, timestamp_root_sha256="d"*64)
        file = dict(sha256="a"*64, bytes=12345, identity_sha256="e"*64,
                    regular_no_reparse=True)
        chain = dict(root_sha256="c"*64, root_independent=True, policy_valid=True,
                     eku_valid=True, not_before=1000, not_after=210000,
                     revocation="good", revocation_checked_at=199000)
        self.evidence = dict(scope=m.SCOPE, plan_sha256=m.digest(self.plan),
                             file_before=file, file_after=copy.deepcopy(file),
                             signature_kind="embedded", signature_count=1,
                             native_status=0, leaf_sha256="b"*64,
                             publisher=self.plan["publisher"], issuer=self.plan["issuer"],
                             serial=self.plan["serial"], timestamp_bound=True,
                             timestamp=190000, observed_at=199500, clock_verified=True,
                             cache_only=True, network_requests=0, signer_chain=chain,
                             timestamp_chain=dict(chain, root_sha256="d"*64))
        self.plan_pin = m.digest(self.plan)
        self.evidence_pin = m.digest(self.evidence)

    def check(self, ready=False, repin=True, reason=None):
        result = m.assess(self.plan, self.evidence, now=self.now,
                          expected_plan_sha256=self.plan_pin,
                          expected_evidence_sha256=(m.digest(self.evidence) if repin
                                                    else self.evidence_pin))
        self.assertEqual(result["decision"], "HOLD")
        self.assertIs(result["fixture_ready"], ready)
        for key in ("signature_verified", "provenance_verified", "acquisition_allowed",
                    "installation_allowed", "google_requests_allowed",
                    "browser_execution_allowed"):
            self.assertIs(result[key], False)
        if reason:
            self.assertEqual(result["reason"], reason)

    def test_complete_fixture_still_hold(self):
        self.check(ready=True)

    def test_plan_replacement(self):
        self.plan["publisher"] = self.evidence["publisher"] = "Other publisher"
        self.check(reason="pin_mismatch")

    def test_evidence_replacement(self):
        self.evidence["observed_at"] += 1
        self.check(repin=False, reason="pin_mismatch")

    def test_wrong_plan_binding(self):
        self.evidence["plan_sha256"] = "f"*64
        self.check(reason="plan_binding")

    def test_unknown_clock(self):
        self.evidence["clock_verified"] = False
        self.check()

    def test_nonfixture_scope(self):
        self.evidence["scope"] = "real"
        self.check()

    def test_file_identity_changed(self):
        self.evidence["file_after"]["identity_sha256"] = "f"*64
        self.check(reason="file_changed")

    def test_file_hash_changed(self):
        self.evidence["file_after"]["sha256"] = "f"*64
        self.check(reason="file_pin")

    def test_file_size_changed(self):
        self.evidence["file_before"]["bytes"] += 1
        self.check()

    def test_reparse(self):
        self.evidence["file_before"]["regular_no_reparse"] = False
        self.check()

    def test_oversize_plan(self):
        self.plan["bytes"] = m.MAX_BYTES + 1
        self.check(reason="size")

    def test_zero_size(self):
        self.plan["bytes"] = 0
        self.check(reason="size")

    def test_catalog(self):
        self.evidence["signature_kind"] = "catalog"
        self.check(reason="signature_scope")

    def test_multiple_signers(self):
        self.evidence["signature_count"] = 2
        self.check(reason="signature_scope")

    def test_native_error(self):
        self.evidence["native_status"] = 1
        self.check(reason="native_status")

    def test_boolean_status(self):
        self.evidence["native_status"] = False
        self.check(reason="integer")

    def test_wrong_leaf(self):
        self.evidence["leaf_sha256"] = "f"*64
        self.check(reason="signer_pin")

    def test_wrong_publisher(self):
        self.evidence["publisher"] = "Other publisher"
        self.check(reason="signer_pin")

    def test_wrong_issuer(self):
        self.evidence["issuer"] = "Other issuer"
        self.check(reason="signer_pin")

    def test_wrong_serial(self):
        self.evidence["serial"] = "00"
        self.check(reason="signer_pin")

    def test_wrong_signer_root(self):
        self.evidence["signer_chain"]["root_sha256"] = "f"*64
        self.check(reason="root_pin")

    def test_wrong_timestamp_root(self):
        self.evidence["timestamp_chain"]["root_sha256"] = "c"*64
        self.check(reason="root_pin")

    def test_unreviewed_root(self):
        self.evidence["signer_chain"]["root_independent"] = False
        self.check()

    def test_wrong_eku(self):
        self.evidence["signer_chain"]["eku_valid"] = False
        self.check()

    def test_timestamp_policy(self):
        self.evidence["timestamp_chain"]["policy_valid"] = False
        self.check()

    def test_unbound_timestamp(self):
        self.evidence["timestamp_bound"] = False
        self.check()

    def test_timestamp_future(self):
        self.evidence["timestamp"] = self.now + 1
        self.check(reason="timestamp")

    def test_signing_outside_validity(self):
        self.evidence["signer_chain"]["not_after"] = 189999
        self.check(reason="certificate_time")

    def test_timestamp_outside_validity(self):
        self.evidence["timestamp_chain"]["not_before"] = 190001
        self.check(reason="certificate_time")

    def test_revoked(self):
        self.evidence["signer_chain"]["revocation"] = "revoked"
        self.check(reason="revocation")

    def test_unknown_timestamp_revocation(self):
        self.evidence["timestamp_chain"]["revocation"] = "unknown"
        self.check(reason="revocation")

    def test_stale_revocation(self):
        self.evidence["signer_chain"]["revocation_checked_at"] = 100000
        self.check(reason="revocation_age")

    def test_future_revocation(self):
        self.evidence["timestamp_chain"]["revocation_checked_at"] = self.now
        self.check(reason="revocation_age")

    def test_stale_evidence(self):
        self.now += m.MAX_AGE
        self.check(reason="evidence_age")

    def test_future_evidence(self):
        self.now = 199499
        self.check(reason="evidence_age")

    def test_online_mode(self):
        self.evidence["cache_only"] = False
        self.check()

    def test_network_request(self):
        self.evidence["network_requests"] = 1
        self.check(reason="network")

    def test_extra_authority_field(self):
        self.evidence["installation_allowed"] = True
        self.check(reason="fields")

    def test_missing_chain(self):
        self.evidence["timestamp_chain"] = None
        self.check(reason="fields")


if __name__ == "__main__":
    unittest.main()
