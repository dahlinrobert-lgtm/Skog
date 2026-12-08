from pathlib import Path
import unittest

from scripts.match_forest_events_to_cadastral_areas import resolve_package_municipality_code


class PackageMunicipalityResolutionTests(unittest.TestCase):
    def test_canonical_filename_resolves_without_explicit_code(self):
        self.assertEqual(
            resolve_package_municipality_code("fastighetsindelning_kn2580.zip"),
            "2580",
        )

    def test_windows_duplicate_suffix_requires_matching_explicit_code(self):
        self.assertEqual(
            resolve_package_municipality_code(
                "fastighetsindelning_kn2580(1).zip",
                package_code="2580",
            ),
            "2580",
        )

    def test_windows_duplicate_suffix_rejects_conflicting_code(self):
        with self.assertRaises(ValueError):
            resolve_package_municipality_code(
                "fastighetsindelning_kn2580(1).zip",
                package_code="2582",
            )

    def test_duplicate_suffix_without_explicit_code_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_package_municipality_code("fastighetsindelning_kn2580(1).zip")

    def test_noncanonical_temporary_name_requires_explicit_code(self):
        self.assertEqual(
            resolve_package_municipality_code("2580.zip", package_code="2580"),
            "2580",
        )

    def test_noncanonical_temporary_name_without_code_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve_package_municipality_code("2580.zip")


if __name__ == "__main__":
    unittest.main()
