from __future__ import annotations

import io
import json
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

from scripts.lantmateriet_confirmed_pilot_download import (
    PilotHTTPDiagnostic,
    main,
    run_confirmed_pilot,
    _safe_validation_summary,
    _safe_geometry_summary,
    _build_asset_opener,
)


def http_error(status: int) -> HTTPError:
    return HTTPError(
        "https://signed.example.invalid/private?token=do-not-log",
        status,
        "private reason",
        {"Authorization": "secret-header"},
        io.BytesIO(b"private response body"),
    )


class ConfirmedPilotDownloadTests(unittest.TestCase):
    def test_asset_basic_auth_is_scoped_to_exact_allowlisted_origin(self):
        opener = _build_asset_opener(username="pilot-user", password="pilot-password")
        auth_handlers = [
            handler for handler in opener.handlers
            if handler.__class__.__name__ == "HTTPBasicAuthHandler"
        ]
        self.assertEqual(len(auth_handlers), 1)
        manager = auth_handlers[0].passwd
        self.assertEqual(
            manager.find_user_password(None, "https://dl1.lantmateriet.se/package.zip"),
            ("pilot-user", "pilot-password"),
        )
        self.assertEqual(
            manager.find_user_password(None, "https://api.lantmateriet.se/stac-vektor/v1"),
            (None, None),
        )
        self.assertEqual(
            manager.find_user_password(None, "https://other.example.test/package.zip"),
            (None, None),
        )

    def test_asset_basic_auth_requires_both_credentials(self):
        with self.assertRaisesRegex(RuntimeError, "credentials are missing"):
            _build_asset_opener(username="pilot-user", password="")

    def test_cli_without_confirmation_makes_no_request(self):
        with patch(
            "scripts.lantmateriet_confirmed_pilot_download.run_confirmed_pilot"
        ) as run:
            self.assertEqual(main([]), 0)
            run.assert_not_called()

    def test_validation_summary_excludes_archive_paths_and_unknown_text(self):
        result = _safe_validation_summary({
            "status": "complete",
            "archive": "/tmp/private/2580.zip",
            "gpkg_member": "delivery.gpkg",
            "sqlite_integrity": "ok",
            "schema_version": "v1",
            "layer_count": 1,
            "total_layer_rows": 7,
            "layers": {
                "polygon": {
                    "data_type": "features",
                    "feature_count": 7,
                    "geometry_type": "MULTIPOLYGON",
                    "srs_id": 3006,
                    "private_path": "/tmp/private",
                }
            },
            "outrett_relation": {"info_count": 0, "orphan_info_count": 0},
            "secret_url": "https://signed.example.invalid/private",
        })
        serialized = json.dumps(result)
        self.assertNotIn("/tmp/private", serialized)
        self.assertNotIn("signed.example.invalid", serialized)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["layers"]["polygon"]["feature_count"], 7)

    def test_stac_http_errors_are_classified_without_request_details(self):
        for status in (401, 403, 429, 500):
            with self.subTest(status=status):
                with patch(
                    "scripts.lantmateriet_confirmed_pilot_download.discover_collection_inventory",
                    side_effect=http_error(status),
                ):
                    with self.assertRaises(PilotHTTPDiagnostic) as raised:
                        run_confirmed_pilot(request_json=lambda _url: {}, asset_opener=object())
                self.assertEqual(raised.exception.phase, "stac_inventory")
                self.assertEqual(raised.exception.status, status)
                self.assertIsNone(raised.exception.municipality_code)
                self.assertNotIn("signed.example", str(raised.exception))

    def test_asset_http_errors_are_classified_with_municipality_code(self):
        plan = [
            {"municipality_code": "2580", "item_id": "2580", "expected_sha256": None},
            {"municipality_code": "2582", "item_id": "2582", "expected_sha256": None},
        ]
        for status in (401, 403, 429, 500):
            with self.subTest(status=status):
                with (
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.discover_collection_inventory",
                        return_value={"status": "complete", "items": []},
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.load_expected_municipality_codes",
                        return_value=["2580", "2582"],
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.build_download_plan",
                        return_value=plan,
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download._download_one",
                        side_effect=http_error(status),
                    ),
                ):
                    with self.assertRaises(PilotHTTPDiagnostic) as raised:
                        run_confirmed_pilot(request_json=lambda _url: {}, asset_opener=object())
                self.assertEqual(raised.exception.phase, "asset_download")
                self.assertEqual(raised.exception.status, status)
                self.assertEqual(raised.exception.municipality_code, "2580")

    def test_validation_http_errors_are_classified_and_temp_directory_is_cleaned(self):
        plan = [
            {"municipality_code": "2580", "item_id": "2580", "expected_sha256": None},
            {"municipality_code": "2582", "item_id": "2582", "expected_sha256": None},
        ]
        for status in (401, 403, 429, 500):
            with self.subTest(status=status):
                with (
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.discover_collection_inventory",
                        return_value={"status": "complete", "items": []},
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.load_expected_municipality_codes",
                        return_value=["2580", "2582"],
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.build_download_plan",
                        return_value=plan,
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download._download_one",
                        return_value={"path": Path("temporary-test.zip"), "bytes": 1, "sha256": "a" * 64},
                    ),
                    patch(
                        "scripts.lantmateriet_confirmed_pilot_download.tempfile.TemporaryDirectory"
                    ) as temporary_directory,
                ):
                    temporary_directory.return_value.__enter__.return_value = "/tmp/pilot-test"
                    with self.assertRaises(PilotHTTPDiagnostic) as raised:
                        run_confirmed_pilot(
                            request_json=lambda _url: {},
                            validator=lambda _path: (_ for _ in ()).throw(http_error(status)),
                            asset_opener=object(),
                        )
                    temporary_directory.return_value.__exit__.assert_called_once()
                self.assertEqual(raised.exception.phase, "geopackage_validation")
                self.assertEqual(raised.exception.status, status)
                self.assertEqual(raised.exception.municipality_code, "2580")

    def test_package_callback_runs_inside_ephemeral_directory_after_validation(self):
        plan = [
            {"municipality_code": "2580", "item_id": "2580", "expected_sha256": None},
            {"municipality_code": "2582", "item_id": "2582", "expected_sha256": None},
        ]
        seen = []

        def download_one(entry, destination, *, opener, max_package_bytes):
            path = Path(destination) / f"{entry['municipality_code']}.zip"
            return {"path": path, "bytes": 12, "sha256": entry["municipality_code"] * 16}

        def callback(path, code, digest):
            self.assertTrue(path.parent.exists())
            seen.append((code, digest))

        with (
            patch(
                "scripts.lantmateriet_confirmed_pilot_download.discover_collection_inventory",
                return_value={"status": "complete", "items": []},
            ),
            patch(
                "scripts.lantmateriet_confirmed_pilot_download.load_expected_municipality_codes",
                return_value=["2580", "2582"],
            ),
            patch(
                "scripts.lantmateriet_confirmed_pilot_download.build_download_plan",
                return_value=plan,
            ),
            patch(
                "scripts.lantmateriet_confirmed_pilot_download._download_one",
                side_effect=download_one,
            ),
            patch(
                "scripts.lantmateriet_confirmed_pilot_download.audit_archive",
                return_value={"geometry_qa": {"status": "complete"}},
            ),
        ):
            result = run_confirmed_pilot(
                request_json=lambda _url: {},
                validator=lambda _path: {"status": "complete"},
                asset_opener=object(),
                package_callback=callback,
            )
        self.assertEqual([item[0] for item in seen], ["2580", "2582"])
        self.assertEqual(result["persistent_files"], 0)
        self.assertEqual(result["azure_writes"], 0)

    def test_cli_diagnostic_never_serializes_http_exception_details(self):
        secret_url = "https://signed.example.invalid/private?token=do-not-log"
        for phase in ("stac_inventory", "asset_download", "geopackage_validation"):
            diagnostic = PilotHTTPDiagnostic(
                phase=phase, status=403,
                municipality_code=None if phase == "stac_inventory" else "2580",
            )
            with self.subTest(phase=phase):
                with patch(
                    "scripts.lantmateriet_confirmed_pilot_download.run_confirmed_pilot",
                    side_effect=diagnostic,
                ), patch("sys.stderr", new_callable=io.StringIO) as stderr:
                    self.assertEqual(main(["--confirm-authorized-download"]), 2)
                output = stderr.getvalue()
                payload = json.loads(output)
                self.assertEqual(payload["phase"], phase)
                self.assertEqual(payload["http_status"], 403)
                self.assertNotIn(secret_url, output)
                self.assertNotIn("do-not-log", output)
                self.assertNotIn("private reason", output)
                self.assertNotIn("secret-header", output)
                self.assertNotIn("private response body", output)
                if phase == "stac_inventory":
                    self.assertNotIn("municipality_code", payload)
                else:
                    self.assertEqual(payload["municipality_code"], "2580")


    def test_geometry_summary_keeps_aggregates_and_excludes_feature_identifiers(self):
        result = _safe_geometry_summary({
            "status": "complete",
            "geometry_audit_read_only": True,
            "source_geometry_modified": False,
            "repair_union_simplification_or_deduplication_performed": False,
            "outrett_semantic_relation": {
                "row_count": 4,
                "orphan_omradesreferens": 0,
                "private_identity": "must-not-appear",
            },
            "layers": {
                "registerenhetsomradesyta": {
                    "feature_count": 100,
                    "invalid_geometry_count": 2,
                    "geometry_type_mismatch_count": 0,
                    "non_simple_line_count": 0,
                    "invalid_geometry_samples": [{"fid": 987654, "reason": "private sample"}],
                }
            },
            "polygon_overlaps": {
                "registerenhetsomradesyta": {
                    "candidate_pairs": 10,
                    "positive_area_pairs": 3,
                    "equal_geometry_pairs": 1,
                    "by_semantic_group": {"conventional_2d_only": 3},
                    "sample_pairs": [{"identity_pair": ["private-a", "private-b"]}],
                    "area_threshold_m2": 0.01,
                    "threshold_is_analysis_parameter_not_official_tolerance": True,
                }
            },
            "interpretation": "Diagnostic only",
            "source_geopackage": "/private/path/delivery.gpkg",
        })
        serialized = json.dumps(result)
        self.assertIn('"invalid_geometry_count": 2', serialized)
        self.assertIn('"positive_area_pairs": 3', serialized)
        self.assertNotIn("987654", serialized)
        self.assertNotIn("private-a", serialized)
        self.assertNotIn("private-identity", serialized)
        self.assertNotIn("/private/path", serialized)
        self.assertTrue(result["geometry_audit_read_only"])
        self.assertFalse(result["source_geometry_modified"])


if __name__ == "__main__":
    unittest.main()
