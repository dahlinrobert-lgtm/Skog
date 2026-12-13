"""Synthetic-only denial matrix for the shared identity verifier and transport.

No JWT, network listener, real source data or Azure read is used.
"""
import json
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

from scripts.private_property_identity_contract import (
    FixtureClaims, decide_fixture, verify_fixture_subject,
)
from scripts.private_property_synthetic_transport import handle
from scripts.private_property_versioned_index import SyntheticIndexStore


class IdentityBoundaryMatrixTests(unittest.TestCase):
    def setUp(self):
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.request = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']
        self.claims = FixtureClaims("fixture-issuer", "fixture-property", "alice", 101)
        self.resolve = Mock(return_value=self.claims)
        self.entitled = Mock(return_value=True)
        self.admit = Mock(return_value=True)

    def send(self, token="fixture:opaque"):
        def verify(presented):
            status, subject = verify_fixture_subject(presented, resolve=self.resolve, now=100)
            if status == 503:
                raise RuntimeError("synthetic verifier unavailable")
            return subject if status == 200 else None

        status, headers, raw = handle(
            self.store, "POST", "application/json", token, self.request,
            verify=verify, entitled=self.entitled, admit=self.admit,
        )
        return status, headers, json.loads(raw)

    def assert_blocked(self, expected, token="fixture:opaque"):
        status, headers, body = self.send(token)
        self.assertEqual(status, expected)
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertEqual(body["status"], "blocked")
        self.assertIs(body["synthetic"], True)
        self.assertIs(body["customer_publication"], False)
        self.assertNotIn("references", body)

    def test_bad_claims_and_tokens_deny_before_entitlement_or_index_read(self):
        invalid_claims = (
            replace(self.claims, issuer="wrong"),
            replace(self.claims, audience="wrong"),
            replace(self.claims, subject=""),
            replace(self.claims, subject=123),
            replace(self.claims, subject="a" * 257),
            replace(self.claims, expires=100),
            replace(self.claims, expires=99),
            replace(self.claims, expires=True),
            {"issuer": "fixture-issuer", "subject": "alice"},
        )
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for claims in invalid_claims:
                with self.subTest(claims=type(claims).__name__, value=repr(claims)[:80]):
                    self.resolve.reset_mock()
                    self.entitled.reset_mock()
                    self.admit.reset_mock()
                    self.resolve.return_value = claims
                    self.assertEqual(
                        decide_fixture("fixture:opaque", resolve=self.resolve,
                                       entitlement=self.entitled, now=100), 401)
                    self.assert_blocked(401)
                    self.entitled.assert_not_called()
                    self.admit.assert_not_called()
            for token in ("bad-token", "fixture:" + "x" * 250):
                with self.subTest(token_length=len(token)):
                    self.resolve.reset_mock()
                    self.assert_blocked(401, token)
                    self.resolve.assert_not_called()
            search.assert_not_called()

    def test_subject_separation_and_entitlement_before_admission(self):
        self.resolve.return_value = replace(self.claims, subject="bob")
        self.entitled.side_effect = lambda subject: subject == "alice"
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            self.assert_blocked(403)
            self.entitled.assert_called_once_with("bob")
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_verifier_entitlement_and_admission_faults_deny_before_read(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for failure in ("resolver", "entitlement", "admission"):
                with self.subTest(failure=failure):
                    self.resolve.reset_mock(side_effect=True, return_value=True)
                    self.entitled.reset_mock(side_effect=True, return_value=True)
                    self.admit.reset_mock(side_effect=True, return_value=True)
                    self.resolve.return_value = self.claims
                    self.entitled.return_value = True
                    self.admit.return_value = True
                    if failure == "resolver":
                        self.resolve.side_effect = RuntimeError("sensitive resolver data")
                    elif failure == "entitlement":
                        self.entitled.side_effect = RuntimeError("sensitive entitlement data")
                    else:
                        self.admit.side_effect = RuntimeError("sensitive admission data")
                    status, headers, body = self.send()
                    self.assertEqual(status, 503)
                    self.assertEqual(headers["cache-control"], "no-store")
                    serialized = json.dumps(body)
                    self.assertNotIn("sensitive", serialized)
                    self.assertNotIn("references", body)
            search.assert_not_called()

    def test_true_only_entitlement_and_admission(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for value in (1, "true", [], None):
                with self.subTest(value=repr(value)):
                    self.entitled.return_value = value
                    self.assert_blocked(403)
                    self.admit.assert_not_called()
            self.entitled.return_value = True
            for value in (1, "true", [], None, False):
                with self.subTest(admission=repr(value)):
                    self.admit.return_value = value
                    self.assert_blocked(429)
            search.assert_not_called()

    def test_verified_identity_without_active_index_is_technical_failure(self):
        self.assertEqual(
            decide_fixture("fixture:opaque", resolve=self.resolve,
                           entitlement=lambda subject, product: True, now=100), 200)
        self.assert_blocked(503)


if __name__ == "__main__":
    unittest.main()
