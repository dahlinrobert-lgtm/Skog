from __future__ import annotations

import io
import json
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from scripts.lantmateriet_confirmed_pilot_download import (
    PilotHTTPDiagnostic,
    main,
    _safe_validation_summary,
)


class ConfirmedPilotDownloadTests(unittest.TestCase):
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

    def test_http_diagnostic_exposes_only_phase_status_and_municipality(self):
        secret_url = "https://signed.example.invalid/private?token=do-not-log"
        secret_body = b"private response body"
        for phase in ("stac_inventory", "asset_download", "geopackage_validation"):
            for status in (401, 403, 429, 500):
                with self.subTest(phase=phase, status=status):
                    error = HTTPError(
                        secret_url, status, "private reason", {"Authorization": "secret-header"},
                        io.BytesIO(secret_body),
                    )
                    diagnostic = PilotHTTPDiagnostic(
                        phase=phase, status=error.code,
                        municipality_code=None if phase == "stac_inventory" else "2580",
                    )
                    with patch(
                        "scripts.lantmateriet_confirmed_pilot_download.run_confirmed_pilot",
                        side_effect=diagnostic,
                    ), patch("sys.stderr", new_callable=io.StringIO) as stderr:
                        self.assertEqual(main(["--confirm-authorized-download"]), 2)
                    output = stderr.getvalue()
                    payload = json.loads(output)
                    self.assertEqual(payload["phase"], phase)
                    self.assertEqual(payload["http_status"], status)
                    self.assertNotIn(secret_url, output)
                    self.assertNotIn("do-not-log", output)
                    self.assertNotIn("private reason", output)
                    self.assertNotIn("secret-header", output)
                    self.assertNotIn(secret_body.decode(), output)
                    if phase == "stac_inventory":
                        self.assertNotIn("municipality_code", payload)
                    else:
                        self.assertEqual(payload["municipality_code"], "2580")


if __name__ == "__main__":
    unittest.main()
