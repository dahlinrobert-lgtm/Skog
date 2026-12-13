import unittest
from dataclasses import replace
from unittest.mock import Mock
from scripts.private_property_identity_contract import FixtureClaims, decide_fixture, verify_fixture_subject

class IdentityContractTests(unittest.TestCase):
    def setUp(self):
        self.claims = FixtureClaims("fixture-issuer", "fixture-property", "alice", 101)
        self.resolve = Mock(return_value=self.claims)
        self.entitlement = Mock(side_effect=lambda subject, product: subject == "alice" and product == "fixture-property")
    def decide(self, token="fixture:opaque"):
        return decide_fixture(token, resolve=self.resolve, entitlement=self.entitlement, now=100)
    def test_allowed(self):
        self.assertEqual(self.decide(), 200)
        self.entitlement.assert_called_once_with("alice", "fixture-property")
    def test_invalid_claims(self):
        for changes in ({"issuer":"other"}, {"audience":"other"}, {"expires":100},
                        {"expires":99}, {"expires":True}, {"subject":""}, {"subject":123}):
            with self.subTest(changes=changes):
                self.resolve.return_value = replace(self.claims, **changes)
                self.assertEqual(self.decide(), 401)
        self.entitlement.assert_not_called()
    def test_subject_separation(self):
        self.resolve.return_value = replace(self.claims, subject="bob")
        self.assertEqual(self.decide(), 403)
        self.entitlement.assert_called_once_with("bob", "fixture-property")
    def test_no_truthy_entitlement(self):
        self.entitlement.side_effect = None
        self.entitlement.return_value = 1
        self.assertEqual(self.decide(), 403)
    def test_resolver_failure(self):
        self.resolve.side_effect = RuntimeError("fixture failure")
        self.assertEqual(self.decide(), 503)
        self.entitlement.assert_not_called()
    def test_entitlement_failure(self):
        self.entitlement.side_effect = RuntimeError("fixture failure")
        self.assertEqual(self.decide(), 503)
    def test_nonfixture_token(self):
        self.assertEqual(self.decide("not-a-fixture"), 401)
        self.resolve.assert_not_called()
    def test_untyped_claims(self):
        self.resolve.return_value = {"subject":"alice"}
        self.assertEqual(self.decide(), 401)
        self.entitlement.assert_not_called()

    def test_shared_subject_verifier_returns_only_synthetic_subject(self):
        self.assertEqual(verify_fixture_subject("fixture:opaque", resolve=self.resolve, now=100),
                         (200, "alice"))
        self.resolve.return_value = replace(self.claims, issuer="wrong")
        self.assertEqual(verify_fixture_subject("fixture:opaque", resolve=self.resolve, now=100),
                         (401, None))

    def test_shared_verifier_fault_does_not_authorize(self):
        self.resolve.side_effect = RuntimeError("secret")
        self.assertEqual(verify_fixture_subject("fixture:opaque", resolve=self.resolve, now=100),
                         (503, None))
        self.entitlement.assert_not_called()
