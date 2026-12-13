"""Bounded parallel interleaving tests for the mandatory-scope fixture adapter.

No socket, real authentication, Azure read or customer data. Threading is used only
to deterministically overlap two offline fixture attempts at the scope gate.
"""
import json
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from scripts.private_property_strict_fixture_adapter import handle_strict_fixture
from scripts.private_property_versioned_index import SyntheticIndexStore


class ParallelFixtureIsolationTests(unittest.TestCase):
    def setUp(self):
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.request_a = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']
        self.request_b = [b'{"designation":{"kommunkod":"2582","trakt":"TEST","block":"1","enhet":1}}']

    def run_pair(self, *, reject_b=False, fail_b=False):
        gate = threading.Barrier(2, timeout=5)
        observations = {"alice": [], "bob": []}
        # Test data is per-attempt and callbacks close over its identity/tenant.
        def attempt(subject, tenant, request):
            def verify(token):
                observations[subject].append(("verify", token))
                return subject

            def product(verified):
                observations[subject].append(("product", verified))
                return verified == subject

            def scope(verified, municipality):
                observations[subject].append(("scope", verified, municipality, tenant))
                gate.wait()
                if fail_b and subject == "bob":
                    raise RuntimeError("sensitive ledger for bob")
                if reject_b and subject == "bob":
                    return False
                return municipality == ("2580" if subject == "alice" else "2582")

            def admit(verified):
                observations[subject].append(("admit", verified))
                return verified == subject

            status, headers, raw = handle_strict_fixture(
                self.store, "POST", "application/json", "fixture:" + subject,
                request, verify=verify, entitled=product,
                scoped_entitled=scope, admit=admit,
            )
            return status, headers, json.loads(raw)

        with patch("scripts.private_property_synthetic_transport.private_search",
                   return_value={"status": "blocked", "reason": "missing_release"}) as search:
            # One request cannot finish the scope gate until the other enters it.
            with ThreadPoolExecutor(max_workers=2) as pool:
                fa = pool.submit(attempt, "alice", "tenant-a", self.request_a)
                fb = pool.submit(attempt, "bob", "tenant-b", self.request_b)
                result_a, result_b = fa.result(timeout=10), fb.result(timeout=10)
            expected = ["2580"] if reject_b or fail_b else ["2580", "2582"]
            self.assertCountEqual(
                [call.args[1]["designation"]["kommunkod"] for call in search.call_args_list],
                expected,
            )
            for call in search.call_args_list:
                self.assertIs(call.args[0], self.store)
                self.assertEqual(call.kwargs, {"offline_authorized": True})
        return result_a, result_b, observations

    def assert_blocked(self, result, status):
        self.assertEqual(result[0], status)
        self.assertEqual(result[1]["cache-control"], "no-store")
        self.assertEqual(result[2]["status"], "blocked")
        self.assertIs(result[2]["synthetic"], True)
        self.assertIs(result[2]["customer_publication"], False)
        self.assertNotIn("references", result[2])

    def test_two_overlapping_valid_scopes_remain_separate(self):
        a, b, observed = self.run_pair()
        self.assert_blocked(a, 503)  # No active synthetic release.
        self.assert_blocked(b, 503)
        self.assertEqual(observed["alice"], [
            ("verify", "fixture:alice"), ("product", "alice"),
            ("scope", "alice", "2580", "tenant-a"), ("admit", "alice")])
        self.assertEqual(observed["bob"], [
            ("verify", "fixture:bob"), ("product", "bob"),
            ("scope", "bob", "2582", "tenant-b"), ("admit", "bob")])

    def test_one_denial_never_admits_or_changes_other_attempt(self):
        a, b, observed = self.run_pair(reject_b=True)
        self.assert_blocked(a, 503)
        self.assert_blocked(b, 403)
        self.assertEqual(observed["alice"][-1], ("admit", "alice"))
        self.assertEqual(observed["bob"][-1], ("scope", "bob", "2582", "tenant-b"))
        self.assertNotIn(("admit", "bob"), observed["bob"])

    def test_one_ledger_fault_is_sanitized_without_cross_attempt_effect(self):
        a, b, observed = self.run_pair(fail_b=True)
        self.assert_blocked(a, 503)
        self.assert_blocked(b, 503)
        self.assertEqual(observed["alice"][-1], ("admit", "alice"))
        self.assertEqual(observed["bob"][-1], ("scope", "bob", "2582", "tenant-b"))
        self.assertNotIn("sensitive", json.dumps(b))
        self.assertNotIn(("admit", "bob"), observed["bob"])


if __name__ == "__main__":
    unittest.main()
