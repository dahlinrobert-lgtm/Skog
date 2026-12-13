"""Socket-free parity between fixture identity decisions and transport's deny-before-read.

This is NOT JWT authentication: the resolver is a trusted synthetic test fixture.
"""
import json
import unittest
from unittest.mock import Mock, patch

from scripts.private_property_identity_contract import FixtureClaims, decide_fixture
from scripts.private_property_synthetic_transport import handle
from scripts.private_property_versioned_index import SyntheticIndexStore


class IdentityTransportParityTests(unittest.TestCase):
    def setUp(self):
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.request = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']
        self.claims = FixtureClaims("fixture-issuer", "fixture-property", "alice", 101)
        self.resolve = Mock(return_value=self.claims)
        self.entitlement = Mock(return_value=True)
        self.admit = Mock(return_value=True)

    def send(self, token="fixture:opaque"):
        # Keep a single fixture resolver/entitlement for both paths; use a
        # transport verifier that explicitly narrows the accepted claims.
        def verify(presented):
            claims = self.resolve(presented)
            if (type(claims) is not FixtureClaims or claims.issuer != "fixture-issuer"
                    or claims.audience != "fixture-property" or
                    type(claims.subject) is not str or not claims.subject or
                    len(claims.subject) > 256 or type(claims.expires) is not int or
                    claims.expires <= 100):
                return None
            return claims.subject

        status, headers, raw = handle(
            self.store, "POST", "application/json", token, self.request,
            verify=verify,
            entitled=lambda subject: self.entitlement(subject, "fixture-property"),
            admit=self.admit,
        )
        return status, headers, json.loads(raw)

    def test_denial_parity_never_reads_synthetic_index(self):
        invalid = (
            ("issuer", FixtureClaims("wrong", "fixture-property", "alice", 101), 401),
            ("audience", FixtureClaims("fixture-issuer", "wrong", "alice", 101), 401),
            ("expired", FixtureClaims("fixture-issuer", "fixture-property", "alice", 100), 401),
            ("wrong subject", FixtureClaims("fixture-issuer", "fixture-property", "bob", 101), 403),
        )
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for label, claims, expected in invalid:
                with self.subTest(case=label):
                    self.resolve.return_value = claims
                    self.entitlement.side_effect = lambda subject, product: subject == "alice"
                    self.assertEqual(decide_fixture("fixture:opaque", resolve=self.resolve,
                                                    entitlement=self.entitlement, now=100), expected)
                    status, headers, body = self.send()
                    self.assertEqual(status, expected)
                    self.assertEqual(body["status"], "blocked")
                    self.assertNotIn("references", body)
                    self.assertEqual(headers["cache-control"], "no-store")
            search.assert_not_called()

    def test_fixture_valid_but_missing_active_index_is_not_no_match(self):
        self.assertEqual(decide_fixture("fixture:opaque", resolve=self.resolve,
                                        entitlement=self.entitlement, now=100), 200)
        status, _, body = self.send()
        self.assertEqual(status, 503)
        self.assertEqual(body["status"], "blocked")
        self.assertNotIn("references", body)

    def test_fixture_entitlement_and_admission_are_separate(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            self.entitlement.return_value = False
            self.assertEqual(self.send()[0], 403)
            self.entitlement.return_value = True
            self.admit.return_value = False
            self.assertEqual(self.send()[0], 429)
            search.assert_not_called()

    def test_fixture_resolver_failure_fails_closed(self):
        self.resolve.side_effect = RuntimeError("sensitive exception")
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            self.assertEqual(decide_fixture("fixture:opaque", resolve=self.resolve,
                                            entitlement=self.entitlement, now=100), 503)
            status, _, body = self.send()
            self.assertEqual(status, 503)
            self.assertNotIn("sensitive exception", json.dumps(body))
            search.assert_not_called()
