import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.private_property_offline_api import private_search
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import row, query


class OfflinePrivateAPITests(VersionedIndexTests):
    """Reuse the established complete two-municipality synthetic release fixture."""
    __test__ = True

    def call(self, designation=None, *, enabled=True):
        return private_search(self.store, {"designation": query() if designation is None else designation},
                              offline_authorized=enabled)

    def test_requires_explicit_offline_capability(self):
        self.publish()
        with patch.object(self.store, "search_current", side_effect=AssertionError("read forbidden")):
            r = self.call(enabled=False)
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(r["reason"], "offline_capability_required")

    def test_no_active_version_blocks_without_not_found(self):
        self.assertEqual(self.call()["reason"], "no_active_version")

    def test_ambiguous_keeps_full_cross_package_provenance(self):
        self.publish()
        r = self.call()
        self.assertEqual(r["status"], "ambiguous")
        self.assertEqual(r["active_version_id"], "v1")
        self.assertEqual(len(r["candidates"][0]["representations"]), 2)
        self.assertEqual({x["source"]["archive_sha256"] for x in
                          r["candidates"][0]["representations"]}, {"a"*64, "b"*64})
        self.assertFalse(r["customer_publication"])
        self.assertFalse(r["source_attested"])
        self.assertFalse(r["national_coverage_verified"])

    def test_missing_reference_is_not_a_not_found(self):
        pkg = copy.deepcopy(self.packages)
        pkg["2580"]["rows"] = [row(ref=None)]
        self.publish(packages=pkg)
        r = self.call()
        self.assertEqual(r["status"], "missing_reference")
        self.assertEqual(len(r["unresolved_matching_features"]), 1)

    def test_no_match_is_only_within_synthetic_scope(self):
        self.publish()
        r = self.call(query(tract="UNKNOWN"))
        self.assertEqual(r["status"], "no_match_in_synthetic_scope")
        self.assertFalse(r["national_coverage_verified"])

    def test_unavailable_municipality_blocks(self):
        self.publish()
        self.assertEqual(self.call(query(code="9999"))["status"], "blocked")

    def test_invalid_requests_do_not_read_store(self):
        bad = [
            None, {}, {"designation": query(), "debug": True},
            {"designation": dict(query(), enhet=True)},
            {"designation": dict(query(), enhet=-1)},
            {"designation": dict(query(), kommunkod="25/0")},
            {"designation": dict(query(), trakt="  ")},
            {"designation": dict(query(), trakt="X"*201)},
            {"designation": dict(query(), block=23)},
        ]
        with patch.object(self.store, "search_current", side_effect=AssertionError("read forbidden")):
            for request in bad:
                with self.subTest(request=request):
                    r = private_search(self.store, request, offline_authorized=True)
                    self.assertEqual(r["status"], "blocked")

    def test_checksum_corruption_fails_closed(self):
        self.publish()
        (self.root/"versions"/"v1"/"catalog.json").write_text("{}")
        r = self.call()
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(r["reason"], "index_integrity_unavailable")
        self.assertNotIn("active_version_id", r)

    def test_incomplete_replacement_preserves_active_version(self):
        self.publish()
        partial = copy.deepcopy(self.packages)
        partial["2580"]["status"] = "partial"
        with self.assertRaises(ValueError):
            self.publish("v2", packages=partial)
        self.assertEqual(self.call()["active_version_id"], "v1")

    def test_bounded_candidates_fails_without_partial_results(self):
        self.publish()
        example = self.store.search_current(query())
        example["candidates"] = [
            {"reference": "SYNTHETIC-"+str(i), "representations": []}
            for i in range(101)]
        with patch.object(self.store, "search_current", return_value=example):
            r = self.call()
        self.assertEqual(r["reason"], "result_limit_exceeded")
        self.assertEqual(r["candidates"], [])

    def test_bounded_representations_fails_without_partial_results(self):
        self.publish()
        example = self.store.search_current(query())
        example["candidates"][0]["representations"] = [object()] * 1001
        with patch.object(self.store, "search_current", return_value=example):
            r = self.call()
        self.assertEqual(r["reason"], "result_limit_exceeded")
        self.assertEqual(r["candidates"], [])

    def test_offline_capability_is_not_transport_authentication(self):
        self.publish()
        r = self.call()
        self.assertTrue(r["read_only"])
        self.assertTrue(r["synthetic"])
        self.assertFalse(r["customer_publication"])
        self.assertNotIn("authenticated", r)
        self.assertNotIn("authorized_for_customer", r)


if __name__ == "__main__":
    unittest.main()
