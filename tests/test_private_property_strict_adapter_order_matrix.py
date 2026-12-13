"""Order and deny-before-read contract for the mandatory-scope offline adapter.

No socket, real identity provider, Azure read or customer data.
"""
import json
import unittest
from unittest.mock import Mock, patch

from scripts.private_property_strict_fixture_adapter import handle_strict_fixture
from scripts.private_property_versioned_index import SyntheticIndexStore


class StrictAdapterOrderMatrixTests(unittest.TestCase):
    def setUp(self):
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.request = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']
        self.order = []
        self.verify = Mock(side_effect=lambda token: self.mark("verify", "alice"))
        self.product = Mock(side_effect=lambda subject: self.mark("product", True))
        self.scope = Mock(side_effect=lambda subject, municipality: self.mark("scope", True))
        self.admit = Mock(side_effect=lambda subject: self.mark("admit", True))

    def mark(self, key, result):
        self.order.append(key)
        return result

    def send(self, request=None):
        status, headers, raw = handle_strict_fixture(
            self.store, "POST", "application/json", "fixture:opaque",
            self.request if request is None else request,
            verify=self.verify, entitled=self.product, scoped_entitled=self.scope,
            admit=self.admit,
        )
        return status, headers, json.loads(raw)

    def test_strict_success_order_reaches_search_only_after_every_gate(self):
        def fake_search(*args, **kwargs):
            self.order.append("search")
            return {"status": "blocked", "reason": "missing_release"}

        with patch("scripts.private_property_synthetic_transport.private_search", side_effect=fake_search):
            status, _, body = self.send()
        self.assertEqual(status, 503)
        self.assertEqual(body["status"], "blocked")
        self.assertEqual(self.order, ["verify", "product", "scope", "admit", "search"])
        self.scope.assert_called_once_with("alice", "2580")

    def test_denial_stops_at_exact_gate_without_index_read(self):
        cases = (
            ("verify", None, 401, ["verify"]),
            ("product", False, 403, ["verify", "product"]),
            ("scope", False, 403, ["verify", "product", "scope"]),
            ("admit", False, 429, ["verify", "product", "scope", "admit"]),
        )
        for gate, denial, expected, ordered in cases:
            with self.subTest(gate=gate):
                self.setUp()
                getattr(self, gate).side_effect = lambda *args, gate=gate, denial=denial: self.mark(gate, denial)
                with patch("scripts.private_property_synthetic_transport.private_search") as search:
                    status, headers, body = self.send()
                    self.assertEqual(status, expected)
                    self.assertEqual(headers["cache-control"], "no-store")
                    self.assertEqual(body["status"], "blocked")
                    self.assertNotIn("references", body)
                    self.assertEqual(self.order, ordered)
                    search.assert_not_called()

    def test_technical_failures_stop_without_leaking_or_reading(self):
        for gate, expected in (("verify", ["verify"]),
                               ("product", ["verify", "product"]),
                               ("scope", ["verify", "product", "scope"]),
                               ("admit", ["verify", "product", "scope", "admit"])):
            with self.subTest(gate=gate):
                self.setUp()
                def fail(*args, gate=gate):
                    self.order.append(gate)
                    raise RuntimeError("sensitive fixture information")
                getattr(self, gate).side_effect = fail
                with patch("scripts.private_property_synthetic_transport.private_search") as search:
                    status, _, body = self.send()
                    self.assertEqual(status, 503)
                    self.assertEqual(body["status"], "blocked")
                    self.assertNotIn("sensitive", json.dumps(body))
                    self.assertNotIn("references", body)
                    self.assertEqual(self.order, expected)
                    search.assert_not_called()

    def test_invalid_request_never_reaches_scope_admit_or_search(self):
        requests = (
            [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1},"tenant":"tenant-a"}'],
            [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1,"tenant":"tenant-a"}}'],
            [b'{"designation":{"kommunkod":2580,"trakt":"TEST","block":"1","enhet":1}}'],
            [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1,"enhet":2}}'],
        )
        for request in requests:
            with self.subTest(request=request):
                self.setUp()
                with patch("scripts.private_property_synthetic_transport.private_search") as search:
                    status, _, body = self.send(request)
                    self.assertEqual(status, 400)
                    self.assertEqual(body["status"], "blocked")
                    self.assertEqual(self.order, ["verify", "product"])
                    self.scope.assert_not_called()
                    self.admit.assert_not_called()
                    search.assert_not_called()

    def test_validated_different_municipality_reaches_scope_unchanged(self):
        request = [b'{"designation":{"kommunkod":"2582","trakt":"TEST","block":"1","enhet":1}}']
        self.scope.side_effect = lambda subject, municipality: self.mark("scope", municipality == "2580")
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, _, body = self.send(request)
            self.assertEqual(status, 403)
            self.assertEqual(body["status"], "blocked")
            self.scope.assert_called_once_with("alice", "2582")
            self.assertEqual(self.order, ["verify", "product", "scope"])
            self.admit.assert_not_called()
            search.assert_not_called()


if __name__ == "__main__":
    unittest.main()
