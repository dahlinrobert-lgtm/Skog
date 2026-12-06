from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from scripts.lantmateriet_confirmed_pilot_download import main, _safe_validation_summary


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


if __name__ == "__main__":
    unittest.main()
