"""Synthetic server-owned entitlement and municipality scope tests.

No real tokens, HTTP listener, Azure storage, or customer authorization.
"""
import json
import unittest
from unittest.mock import Mock, patch

from scripts.private_property_identity_contract import FixtureClaims, verify_fixture_subject
from scripts.private_property_synthetic_scope import FixtureEntitlement, authorize_fixture_scope
from scripts.private_property_synthetic_transport import handle
from scripts.private_property_versioned_index import SyntheticIndexStore


class SyntheticScopeContractTests(unittest.TestCase):
    def setUp(self):
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.claims = FixtureClaims("fixture-issuer", "fixture-property", "alice", 101)
        self.resolve = Mock(return_value=self.claims)
        self.entitlement = FixtureEntitlement(
            "alice", "tenant-a", "fixture-property", frozenset({"2580", "2582"}), True)
        self.lookup = Mock(return_value=self.entitlement)
        self.admit = Mock(return_value=True)
        self.request = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']

    def send(self, *, tenant="tenant-a", request=None):
        def verify(token):
            status, subject = verify_fixture_subject(token, resolve=self.resolve, now=100)
            if status == 503:
                raise RuntimeError("synthetic verifier failure")
            return subject if status == 200 else None

        def entitled(subject):
            # Still a synthetic product gate, separate from geographical scope.
            return subject == "alice"

        def scoped_entitled(subject, municipality):
            # Tenant is a trusted test fixture, never a request-body value.
            status = authorize_fixture_scope(
                subject, tenant=tenant, municipality=municipality, lookup=self.lookup)
            if status == 503:
                raise RuntimeError("synthetic scope ledger unavailable")
            return status == 200

        status, headers, raw = handle(
            self.store, "POST", "application/json", "fixture:opaque",
            self.request if request is None else request,
            verify=verify, entitled=entitled, admit=self.admit,
            scoped_entitled=scoped_entitled, require_scope=True,
        )
        return status, headers, json.loads(raw)

    def test_exact_authorized_scope(self):
        self.assertEqual(authorize_fixture_scope(
            "alice", tenant="tenant-a", municipality="2580", lookup=self.lookup), 200)
        self.lookup.assert_called_once_with("alice", "tenant-a")

    def test_cross_subject_tenant_product_and_inactive_denied(self):
        cases = (
            FixtureEntitlement("bob", "tenant-a", "fixture-property", frozenset({"2580"}), True),
            FixtureEntitlement("alice", "tenant-b", "fixture-property", frozenset({"2580"}), True),
            FixtureEntitlement("alice", "tenant-a", "other-product", frozenset({"2580"}), True),
            FixtureEntitlement("alice", "tenant-a", "fixture-property", frozenset({"2580"}), False),
        )
        for record in cases:
            with self.subTest(subject=record.subject, tenant=record.tenant,
                              product=record.product, active=record.active):
                self.lookup.return_value = record
                self.assertEqual(authorize_fixture_scope(
                    "alice", tenant="tenant-a", municipality="2580", lookup=self.lookup), 403)

    def test_geographical_scope_and_malformed_ledger_denied(self):
        self.assertEqual(authorize_fixture_scope(
            "alice", tenant="tenant-a", municipality="2480", lookup=self.lookup), 403)
        for record in (
            None, {"subject": "alice"}, True,
            FixtureEntitlement("alice", "tenant-a", "fixture-property", {"2580"}, True),
            FixtureEntitlement("alice", "tenant-a", "fixture-property", frozenset(), True),
            FixtureEntitlement("alice", "tenant-a", "fixture-property", frozenset({"junk"}), True),
        ):
            with self.subTest(record_type=type(record).__name__):
                self.lookup.return_value = record
                self.assertEqual(authorize_fixture_scope(
                    "alice", tenant="tenant-a", municipality="2580", lookup=self.lookup), 403)

    def test_ledger_failure_is_technical_and_never_grants(self):
        self.lookup.side_effect = RuntimeError("private customer entitlement data")
        self.assertEqual(authorize_fixture_scope(
            "alice", tenant="tenant-a", municipality="2580", lookup=self.lookup), 503)

    def test_denial_precedes_synthetic_index_read(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for record in (
                FixtureEntitlement("bob", "tenant-a", "fixture-property", frozenset({"2580"}), True),
                FixtureEntitlement("alice", "tenant-b", "fixture-property", frozenset({"2580"}), True),
                FixtureEntitlement("alice", "tenant-a", "fixture-property", frozenset({"2480"}), True),
                FixtureEntitlement("alice", "tenant-a", "fixture-property", frozenset({"2580"}), False),
            ):
                with self.subTest(record=record):
                    self.lookup.return_value = record
                    self.admit.reset_mock()
                    status, headers, result = self.send()
                    self.assertEqual(status, 403)
                    self.assertEqual(result["status"], "blocked")
                    self.assertEqual(headers["cache-control"], "no-store")
                    self.assertNotIn("references", result)
                    self.admit.assert_not_called()
            search.assert_not_called()

    def test_authorized_scope_does_not_override_missing_release(self):
        status, _, body = self.send()
        self.assertEqual(status, 503)
        self.assertNotIn("references", body)
        self.assertNotEqual(body["status"], "no_match_in_synthetic_scope")


    def test_requested_unauthorized_municipality_is_denied_before_read(self):
        request = [b'{"designation":{"kommunkod":"2480","trakt":"TEST","block":"1","enhet":1}}']
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, headers, body = self.send(request=request)
            self.assertEqual(status, 403)
            self.assertEqual(headers["cache-control"], "no-store")
            self.assertEqual(body["status"], "blocked")
            self.assertNotIn("references", body)
            self.lookup.assert_called_once_with("alice", "tenant-a")
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_second_allowed_municipality_is_not_rewritten_to_first(self):
        request = [b'{"designation":{"kommunkod":"2582","trakt":"TEST","block":"1","enhet":1}}']
        status, _, body = self.send(request=request)
        self.assertEqual(status, 503)
        self.assertEqual(body["status"], "blocked")
        self.assertNotIn("references", body)
        self.lookup.assert_called_once_with("alice", "tenant-a")
        self.admit.assert_called_once_with("alice")

    def test_client_cannot_inject_tenant_or_scope_metadata(self):
        request = [b'{"tenant":"tenant-a","designation":{"kommunkod":"2480","trakt":"TEST","block":"1","enhet":1}}']
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, _, body = self.send(request=request)
            self.assertEqual(status, 400)
            self.assertEqual(body["status"], "blocked")
            self.lookup.assert_not_called()
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_scope_ledger_failure_is_503_before_index(self):
        self.lookup.side_effect = RuntimeError("sensitive ledger")
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, _, body = self.send()
            self.assertEqual(status, 503)
            self.assertNotIn("sensitive", json.dumps(body))
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_strict_scope_missing_callback_fails_before_verification_or_read(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, headers, raw = handle(
                self.store, "POST", "application/json", "fixture:opaque",
                self.request, verify=self.resolve, entitled=lambda _: True,
                admit=self.admit, require_scope=True,
            )
            self.assertEqual(status, 503)
            self.assertEqual(headers["cache-control"], "no-store")
            self.assertEqual(json.loads(raw)["status"], "blocked")
            self.resolve.assert_not_called()
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_strict_scope_rejects_noncallable_and_nonboolean_flag(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for case, (requirement, scoped) in zip(('noncallable_scope', 'integer_requirement', 'string_requirement'),
                        ((True, True), (1, lambda *_: True), ("true", lambda *_: True)), strict=True):
                with self.subTest(case=case):
                    status, _, raw = handle(
                        self.store, "POST", "application/json", "fixture:opaque",
                        self.request, verify=self.resolve, entitled=lambda _: True,
                        admit=self.admit, scoped_entitled=scoped, require_scope=requirement,
                    )
                    self.assertEqual(status, 503)
                    self.assertNotIn("references", json.loads(raw))
            self.resolve.assert_not_called()
            search.assert_not_called()

if __name__ == "__main__":
    unittest.main()
