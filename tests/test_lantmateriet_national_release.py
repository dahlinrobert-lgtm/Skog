from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore


class NationalReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.municipal = MunicipalPublicationStore(self.root / "municipal")
        self.national = NationalReleaseStore(self.root / "national", self.municipal)
        self.digest_2580 = hashlib.sha256(b"source-2580").hexdigest()
        self.digest_2582 = hashlib.sha256(b"source-2582").hexdigest()
        self.inventory_sha256 = hashlib.sha256(b"synthetic-authoritative-inventory").hexdigest()
        self.publish_municipality("2580", self.digest_2580, 100)
        self.publish_municipality("2582", self.digest_2582, 200)

    def tearDown(self):
        self.temp_dir.cleanup()

    def publish_municipality(self, code, digest, rows):
        return self.municipal.publish(
            municipality_code=code,
            version_id="v1",
            run_id=f"run-{code}",
            source_sha256=digest,
            schema_version=1,
            layer_count=7,
            total_layer_rows=rows,
            validation_status="complete",
        )

    def test_complete_expected_set_published_and_read_back(self):
        result = self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2582", "2580"],
        )
        self.assertEqual(self.national.current(), result)
        self.assertEqual(
            [m["municipality_code"] for m in result["members"]],
            ["2580", "2582"],
        )
        self.assertEqual(result["expected_municipality_count"], 2)
        self.assertEqual(result["status"], "complete")

    def test_missing_expected_municipality_blocks_release(self):
        first = self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582"],
        )
        with self.assertRaisesRegex(ValueError, "2583 has no active"):
            self.national.publish(
                release_id="release-2",
                source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582", "2583"],
            )
        self.assertEqual(self.national.current(), first)

    def test_duplicate_expected_codes_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be unique"):
            self.national.publish(
                release_id="release-1",
                source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2580"],
            )

    def test_empty_or_invalid_expected_codes_rejected(self):
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            self.national.publish(
                release_id="release-1",
                source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=[],
            )
        with self.assertRaisesRegex(ValueError, "four digits"):
            self.national.publish(
                release_id="release-1",
                source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["258"],
            )

    def test_incomplete_municipal_version_cannot_enter_release(self):
        with self.assertRaisesRegex(ValueError, "only complete validation"):
            self.municipal.publish(
                municipality_code="2580",
                version_id="partial-v2",
                run_id="partial-run",
                source_sha256=self.digest_2580,
                schema_version=1,
                layer_count=7,
                total_layer_rows=0,
                validation_status="partial",
            )
        self.assertEqual(self.municipal.current("2580")["version_id"], "v1")
        release = self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582"],
        )
        self.assertEqual(
            next(m for m in release["members"] if m["municipality_code"] == "2580")["municipal_version_id"],
            "v1",
        )

    def test_idempotent_retry(self):
        first = self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582"],
        )
        second = self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2582", "2580"],
        )
        self.assertEqual(first, second)

    def test_release_id_conflict_rejected(self):
        self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580"],
        )
        with self.assertRaisesRegex(ValueError, "different manifest"):
            self.national.publish(
                release_id="release-1",
                source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582"],
            )

    def test_pointer_failure_preserves_previous_national_release(self):
        first = self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582"],
        )
        with patch(
            "scripts.lantmateriet_national_release._atomic_json",
            side_effect=OSError("synthetic pointer failure"),
        ):
            with self.assertRaisesRegex(OSError, "synthetic pointer failure"):
                self.national.publish(
                    release_id="release-2",
                    source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580"],
                )
        self.assertEqual(self.national.current(), first)

    def test_release_does_not_change_municipal_active_versions(self):
        before = {
            code: self.municipal.current(code)["version_id"]
            for code in ("2580", "2582")
        }
        self.national.publish(
            release_id="release-1",
            source_inventory_sha256=self.inventory_sha256,
            expected_municipality_codes=["2580", "2582"],
        )
        after = {
            code: self.municipal.current(code)["version_id"]
            for code in ("2580", "2582")
        }
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
