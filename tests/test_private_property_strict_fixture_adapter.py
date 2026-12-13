"""Regression tests for the mandatory-scope socket-free fixture adapter.

No real identity provider, HTTP listener, Azure or customer data.
"""
import json
import unittest
from unittest.mock import Mock, patch

from scripts.private_property_identity_contract import FixtureClaims, verify_fixture_subject
from scripts.private_property_strict_fixture_adapter import handle_strict_fixture
from scripts.private_property_synthetic_scope import FixtureEntitlement, authorize_fixture_scope
from scripts.private_property_versioned_index import SyntheticIndexStore


class MandatoryScopeAdapterTests(unittest.TestCase):
    def setUp(self):
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.request = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']
        self.resolve = Mock(return_value=FixtureClaims("fixture-issuer", "fixture-property", "alice", 101))
        self.ledger = Mock(return_value=FixtureEntitlement(
            "alice", "tenant-a", "fixture-property", frozenset({"2580"}), True))
        self.admit = Mock(return_value=True)
        self.product = Mock(return_value=True)

    def verify(self, token):
        status, subject = verify_fixture_subject(token, resolve=self.resolve, now=100)
        if status == 503:
            raise RuntimeError("fixture resolver unavailable")
        return subject if status == 200 else None

    def scope(self, subject, municipality):
        status = authorize_fixture_scope(
            subject, tenant="tenant-a", municipality=municipality, lookup=self.ledger)
        if status == 503:
            raise RuntimeError("fixture ledger unavailable")
        return status == 200

    def send(self, *, request=None, scoped_entitled=None):
        return handle_strict_fixture(
            self.store, "POST", "application/json", "fixture:opaque",
            self.request if request is None else request,
            verify=self.verify, entitled=self.product, admit=self.admit,
            scoped_entitled=self.scope if scoped_entitled is None else scoped_entitled,
        )

    def assert_blocked(self, status, expected):
        self.assertEqual(status[0], expected)
        self.assertEqual(status[1]["cache-control"], "no-store")
        body = json.loads(status[2])
        self.assertEqual(body["status"], "blocked")
        self.assertNotIn("references", body)
        self.assertIs(body["synthetic"], True)
        self.assertIs(body["customer_publication"], False)

    def test_adapter_unconditionally_sets_scope_requirement(self):
        with patch("scripts.private_property_strict_fixture_adapter.handle") as transport:
            transport.return_value = (503, {"cache-control": "no-store"}, b'{"status":"blocked"}')
            self.send()
            self.assertIs(transport.call_args.kwargs["require_scope"], True)
            self.assertIs(transport.call_args.kwargs["scoped_entitled"].__self__, self)
            self.assertNotIn("require_scope", self.send.__code__.co_varnames)

    def test_missing_scope_callback_never_verifies_or_reads(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            result = handle_strict_fixture(
                self.store, "POST", "application/json", "fixture:opaque",
                self.request, verify=self.verify, entitled=self.product,
                admit=self.admit, scoped_entitled=None,
            )
            self.assert_blocked(result, 503)
            self.resolve.assert_not_called()
            self.product.assert_not_called()
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_wrong_municipality_denied_before_index_and_admission(self):
        requested = [b'{"designation":{"kommunkod":"2480","trakt":"TEST","block":"1","enhet":1}}']
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            result = self.send(request=requested)
            self.assert_blocked(result, 403)
            self.ledger.assert_called_once_with("alice", "tenant-a")
            self.admit.assert_not_called()
            search.assert_not_called()

    def test_disabled_entitlement_and_ledger_fault_fail_closed(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            self.product.return_value = False
            self.assert_blocked(self.send(), 403)
            self.ledger.assert_not_called()
            self.admit.assert_not_called()
            self.product.return_value = True
            self.ledger.side_effect = RuntimeError("sensitive customer information")
            response = self.send()
            self.assert_blocked(response, 503)
            self.assertNotIn("sensitive", response[2].decode())
            search.assert_not_called()

    def test_admission_denial_before_missing_index(self):
        self.admit.return_value = False
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            self.assert_blocked(self.send(), 429)
            search.assert_not_called()

    def test_permitted_scope_cannot_fake_active_release(self):
        self.assert_blocked(self.send(), 503)
        self.ledger.assert_called_once_with("alice", "tenant-a")
        self.admit.assert_called_once_with("alice")


if __name__ == "__main__":
    unittest.main()
