"""End-to-end socket-free transport against the real synthetic versioned store.

No mocks for the index, no network, no authentication provider or customer data.
"""
import copy
import json
from pathlib import Path
from unittest.mock import patch

from scripts.private_property_synthetic_transport import handle
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import row, query


class TransportStoreIntegrationTests(VersionedIndexTests):
    def send(self, designation=None, *, token="fixture-token", verify=None,
             entitled=None, admit=None, method="POST", chunks=None):
        request = {"designation": query() if designation is None else designation}
        chunks = ([json.dumps(request).encode("utf-8")] if chunks is None else chunks)
        if verify is None:
            verify = lambda presented: "fixture-user" if presented == "fixture-token" else None
        if entitled is None:
            entitled = lambda subject: subject == "fixture-user"
        if admit is None:
            admit = lambda subject: subject == "fixture-user"
        status, headers, raw = handle(
            self.store, method, "application/json", token, chunks,
            verify=verify, entitled=entitled, admit=admit)
        return status, headers, json.loads(raw)

    def test_real_store_rejects_missing_active_version(self):
        status, headers, response = self.send()
        self.assertEqual(status, 503)
        self.assertEqual(response["status"], "blocked")
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertNotIn("references", response)

    def test_active_complete_release_ambiguous_with_minimized_response(self):
        self.publish()
        status, headers, response = self.send()
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertEqual(response["status"], "ambiguous")
        self.assertEqual(response["references"], ["SYNTHETIC-UNIT-A"])
        self.assertIs(response["customer_publication"], False)
        self.assertIs(response["national_coverage_verified"], False)
        self.assertNotIn("candidates", response)
        self.assertNotIn("source", response)
        self.assertNotIn("active_version_id", response)

    def test_single_candidate_positive_path(self):
        packages = copy.deepcopy(self.packages)
        packages["2582"]["rows"][0]["attributes"]["registerenhetsreferens"] = "SYNTHETIC-OTHER"
        self.publish(packages=packages)
        status, _, response = self.send()
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "candidate")
        self.assertEqual(response["references"], ["SYNTHETIC-UNIT-A"])

    def test_missing_source_reference_never_becomes_no_match(self):
        packages = copy.deepcopy(self.packages)
        packages["2580"]["rows"] = [row(ref=None)]
        self.publish(packages=packages)
        status, _, response = self.send()
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "missing_reference")
        self.assertEqual(response["references"], [])

    def test_valid_no_match_explicitly_fixture_scoped(self):
        self.publish()
        status, _, response = self.send(query(tract="ABSENT"))
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "no_match_in_synthetic_scope")
        self.assertIs(response["national_coverage_verified"], False)

    def test_incomplete_replacement_preserves_active_version(self):
        self.publish()
        partial = copy.deepcopy(self.packages)
        partial["2580"]["status"] = "partial"
        with self.assertRaises(ValueError):
            self.publish("v2", packages=partial)
        status, _, response = self.send()
        self.assertEqual(status, 200)
        self.assertEqual(response["status"], "ambiguous")
        self.assertEqual(self.store.current()["manifest"]["version_id"], "v1")

    def test_checksum_tamper_fails_closed(self):
        self.publish()
        path = self.root / "versions" / "v1" / "catalog.json"
        path.write_text("{}")
        status, _, response = self.send()
        self.assertEqual(status, 503)
        self.assertEqual(response["status"], "blocked")
        self.assertNotIn("references", response)

    def test_denials_prevent_even_active_pointer_read(self):
        self.publish()
        with patch.object(self.store, "search_current", side_effect=AssertionError("store read")) as search:
            for label, kwargs, expected in (
                ("missing token", {"token": ""}, 401),
                ("bad token", {"token": "wrong"}, 401),
                ("no entitlement", {"entitled": lambda _: False}, 403),
                ("no quota", {"admit": lambda _: False}, 429),
                ("bad method", {"method": "GET"}, 405),
                ("body limit", {"chunks": [b"x" * 4097]}, 413),
            ):
                with self.subTest(case=label):
                    status, _, response = self.send(**kwargs)
                    self.assertEqual(status, expected)
                    self.assertEqual(response["status"], "blocked")
            search.assert_not_called()

    def test_invalid_municipality_blocks_not_no_match(self):
        self.publish()
        status, _, response = self.send(query(code="9999"))
        self.assertEqual(status, 503)
        self.assertEqual(response["status"], "blocked")

    def test_missing_reference_after_denied_request_stays_private(self):
        self.publish()
        status, _, response = self.send(entitled=lambda _: False)
        self.assertEqual(status, 403)
        self.assertNotIn("SYNTHETIC-UNIT-A", json.dumps(response))

    def test_bad_json_extras_denied_before_active_index_read(self):
        self.publish()
        forged = b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":7},"source_attested":true}'
        with patch.object(self.store, "search_current", side_effect=AssertionError("store read")) as search:
            status, _, response = self.send(chunks=[forged])
            self.assertEqual(status, 400)
            self.assertEqual(response["status"], "blocked")
            search.assert_not_called()
