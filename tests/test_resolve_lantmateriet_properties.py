"""Synthetic tests for the multi-property read-only JSON batch interface."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.resolve_lantmateriet_properties import resolve_properties
from scripts.resolve_lantmateriet_property import (
    InvalidSelectionError, PackageIntegrityError, PackageUnavailableError,
    ResolverConfigurationError,
)

KEY = {"kommunkod": "2580", "trakt": "TEST", "block": "1", "enhet": 7}


class MultiPropertyResolverTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "manifest.csv"
        self.archives = self.root / "archives"
        self.archives.mkdir()

    def payload(self, requests):
        return {"municipality_codes": ["2580", "2582"], "requests": requests}

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_multiple_rows_keep_independent_resolved_and_not_found_statuses(self, resolve):
        resolve.side_effect = [
            {"status": "resolved", "candidate_count": 1, "candidates": [{"representations": [{"source": {"layer": "registerenhetsomradesyta", "fid": 1, "package_municipality_code": "2580", "archive_sha256": "a" * 64}}]}]},
            {"status": "not_found", "candidate_count": 0, "candidates": []},
        ]
        report = resolve_properties(self.payload([
            {"id": "a", "designation": KEY},
            {"id": "b", "designation": {**KEY, "trakt": "NONE"}},
        ]), self.manifest, self.archives)
        self.assertEqual(report["status"], "complete")
        self.assertEqual([row["status"] for row in report["results"]], ["resolved", "not_found"])
        self.assertEqual(report["request_count"], 2)

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_ambiguous_candidate_and_explicit_selection_are_preserved(self, resolve):
        resolve.return_value = {"status": "ambiguous", "candidate_count": 2, "candidates": [{"registerenhetsreferens": "r1"}, {"registerenhetsreferens": "r2"}]}
        report = resolve_properties(self.payload([
            {"id": "amb", "designation": KEY},
        ]), self.manifest, self.archives)
        self.assertEqual(report["results"][0]["status"], "ambiguous")
        self.assertEqual(report["results"][0]["candidate_count"], 2)

        resolve.return_value = {"status": "selected", "selected_reference": "r1", "candidate_count": 2}
        report = resolve_properties(self.payload([
            {"id": "selected", "designation": KEY, "selected_reference": "r1"},
        ]), self.manifest, self.archives)
        self.assertEqual(report["results"][0]["status"], "selected")
        self.assertEqual(resolve.call_args.kwargs["selected_reference"], "r1")

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_invalid_input_does_not_hide_other_successful_rows(self, resolve):
        resolve.return_value = {"status": "resolved", "candidate_count": 1, "candidates": []}
        report = resolve_properties(self.payload([
            {"id": "bad", "designation": {**KEY, "enhet": "7"}},
            {"id": "good", "designation": KEY},
        ]), self.manifest, self.archives)
        self.assertEqual(report["status"], "partial")
        self.assertEqual([row["status"] for row in report["results"]], ["invalid_input", "resolved"])
        self.assertEqual(resolve.call_count, 1)

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_package_unavailable_is_not_reported_as_not_found(self, resolve):
        resolve.side_effect = PackageUnavailableError("2582: package is not available")
        report = resolve_properties(self.payload([{"id": "missing-package", "designation": KEY}]), self.manifest, self.archives)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "package_unavailable")

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_invalid_package_is_not_reported_as_not_found(self, resolve):
        resolve.side_effect = PackageIntegrityError("2582: package digest mismatch")
        report = resolve_properties(self.payload([{"id": "bad-package", "designation": KEY}]), self.manifest, self.archives)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "package_invalid")

    def test_bad_top_level_scope_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "municipality_codes"):
            resolve_properties({"municipality_codes": ["2580", "2580"], "requests": [{"designation": KEY}]}, self.manifest, self.archives)


    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_invalid_selected_reference_is_invalid_input_not_package_corruption(self, resolve):
        resolve.side_effect = InvalidSelectionError("selected reference is not a candidate")
        report = resolve_properties(self.payload([
            {"id": "bad-selection", "designation": KEY, "selected_reference": "not-a-candidate"},
        ]), self.manifest, self.archives)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "invalid_input")

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_untyped_value_error_is_failed_not_package_invalid(self, resolve):
        resolve.side_effect = ValueError("unexpected resolver contract failure")
        report = resolve_properties(self.payload([
            {"id": "unexpected", "designation": KEY},
        ]), self.manifest, self.archives)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "failed")

    @patch("scripts.resolve_lantmateriet_properties.resolve_batch")
    def test_invalid_shared_manifest_configuration_is_failed(self, resolve):
        resolve.side_effect = ResolverConfigurationError("manifest schema is invalid")
        report = resolve_properties(self.payload([
            {"id": "manifest-error", "designation": KEY},
        ]), self.manifest, self.archives)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["results"][0]["status"], "failed")

    def test_source_rows_are_not_mutated_by_batch_adapter(self):
        request = {"id": "read-only", "designation": dict(KEY)}
        original = {"municipality_codes": ["2580"], "requests": [dict(request)]}
        with patch("scripts.resolve_lantmateriet_properties.resolve_batch",
                   return_value={"status": "resolved", "candidate_count": 0, "candidates": []}):
            resolve_properties(original, self.manifest, self.archives)
        self.assertEqual(original["requests"][0], request)


if __name__ == "__main__":
    unittest.main()
