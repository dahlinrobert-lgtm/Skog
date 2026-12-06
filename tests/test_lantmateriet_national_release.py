from __future__ import annotations

import copy
import json
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_inventory_envelope import build_inventory_envelope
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
        self.envelope = build_inventory_envelope(
            source_id="lantmateriet.fastighetsindelning",
            collection_id="fastighetsindelning-nedladdning-vektor",
            inventory_run_id="stac-run-001",
            created_at="2026-12-06T00:00:00Z",
            items=[
                {"municipality_code": "2580", "asset_key": "asset-2580", "bytes": 100},
                {"municipality_code": "2582", "asset_key": "asset-2582", "bytes": 200},
            ],
        )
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
            release_id="release-1", inventory_envelope=self.envelope
        )
        pointer_bytes = (self.root / "national" / "active.json").read_bytes()
        self.assertFalse(pointer_bytes.endswith(b"\\n"))
        self.assertEqual(json.loads(pointer_bytes)["release_id"], "release-1")
        self.assertEqual(self.national.current(), result)
        self.assertEqual(
            [m["municipality_code"] for m in result["members"]],
            ["2580", "2582"],
        )
        self.assertEqual(result["expected_municipality_count"], 2)
        self.assertEqual(result["source_inventory"], self.envelope)
        self.assertEqual(result["source_inventory_sha256"], self.envelope["inventory_sha256"])
        self.assertEqual(result["source_id"], self.envelope["source_id"])
        self.assertEqual(result["collection_id"], self.envelope["collection_id"])
        self.assertEqual(result["inventory_run_id"], self.envelope["inventory_run_id"])
        self.assertEqual(result["status"], "complete")

    def test_missing_inventory_municipality_blocks_release_and_preserves_pointer(self):
        first = self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        expanded = build_inventory_envelope(
            source_id=self.envelope["source_id"],
            collection_id=self.envelope["collection_id"],
            inventory_run_id="stac-run-002",
            created_at="2026-12-06T01:00:00Z",
            items=[
                {"municipality_code": "2580", "asset_key": "asset-2580", "bytes": 100},
                {"municipality_code": "2582", "asset_key": "asset-2582", "bytes": 200},
                {"municipality_code": "2583", "asset_key": "asset-2583", "bytes": 300},
            ],
        )
        with self.assertRaisesRegex(ValueError, "2583 has no active"):
            self.national.publish(release_id="release-2", inventory_envelope=expanded)
        self.assertEqual(self.national.current(), first)

    def test_tampered_inventory_digest_is_rejected_before_pointer_change(self):
        first = self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        changed = copy.deepcopy(self.envelope)
        changed["items"][0]["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.national.publish(release_id="release-2", inventory_envelope=changed)
        self.assertEqual(self.national.current(), first)

    def test_inventory_must_be_complete_and_validated(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.national.publish(
                release_id="release-1",
                inventory_envelope={**self.envelope, "inventory_sha256": "0" * 64},
            )
        with self.assertRaisesRegex(ValueError, "invalid source_id"):
            self.national.publish(release_id="release-1", inventory_envelope={})

    def test_idempotent_retry(self):
        first = self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        second = self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        self.assertEqual(first, second)

    def test_release_id_conflict_rejected(self):
        self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        changed_inventory = build_inventory_envelope(
            source_id=self.envelope["source_id"],
            collection_id=self.envelope["collection_id"],
            inventory_run_id="stac-run-002",
            created_at="2026-12-07T00:00:00Z",
            items=[
                {"municipality_code": "2580", "asset_key": "asset-2580", "bytes": 100},
                {"municipality_code": "2582", "asset_key": "asset-2582", "bytes": 201},
            ],
        )
        with self.assertRaisesRegex(ValueError, "different manifest"):
            self.national.publish(
                release_id="release-1", inventory_envelope=changed_inventory
            )

    def test_corrupt_active_release_blocks_new_publish(self):
        first = self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        manifest_path = self.root / "national" / "releases" / "release-1" / "manifest.json"
        manifest_path.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            self.national.publish(
                release_id="release-2", inventory_envelope=self.envelope
            )
        pointer = (self.root / "national" / "active.json").read_text(encoding="utf-8")
        self.assertIn("release-1", pointer)

    def test_pointer_failure_preserves_previous_national_release(self):
        first = self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        with patch(
            "scripts.lantmateriet_national_release._atomic_json",
            side_effect=OSError("synthetic pointer failure"),
        ):
            with self.assertRaisesRegex(OSError, "synthetic pointer failure"):
                self.national.publish(
                    release_id="release-2", inventory_envelope=self.envelope
                )
        self.assertEqual(self.national.current(), first)

    def test_release_does_not_change_municipal_active_versions(self):
        before = {
            code: self.municipal.current(code)["version_id"]
            for code in ("2580", "2582")
        }
        self.national.publish(
            release_id="release-1", inventory_envelope=self.envelope
        )
        after = {
            code: self.municipal.current(code)["version_id"]
            for code in ("2580", "2582")
        }
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
