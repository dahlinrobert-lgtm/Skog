from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore


class MunicipalPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = MunicipalPublicationStore(self.temp_dir.name)
        self.digest = hashlib.sha256(b"synthetic-source").hexdigest()

    def tearDown(self):
        self.temp_dir.cleanup()

    def publish(self, version_id, municipality_code="2580", **overrides):
        values = {
            "municipality_code": municipality_code,
            "version_id": version_id,
            "run_id": f"run-{version_id}",
            "source_sha256": self.digest,
            "schema_version": 1,
            "layer_count": 7,
            "total_layer_rows": 12,
            "validation_status": "complete",
        }
        values.update(overrides)
        return self.store.publish(**values)

    def test_first_complete_version_becomes_active(self):
        result = self.publish("v1")
        self.assertEqual(self.store.current("2580"), result)
        self.assertFalse(result["payload_stored"])

    def test_failed_validation_never_replaces_active(self):
        self.publish("v1")
        with self.assertRaisesRegex(ValueError, "only complete"):
            self.publish("v2", validation_status="partial")
        self.assertEqual(self.store.current("2580")["version_id"], "v1")

    def test_pointer_replace_failure_preserves_previous_active(self):
        self.publish("v1")
        import scripts.lantmateriet_municipal_publication as publication

        real_replace = publication.os.replace

        def fail_active_pointer(source, destination):
            if Path(destination).name == "active.json":
                raise OSError("synthetic pointer failure")
            return real_replace(source, destination)

        with patch("scripts.lantmateriet_municipal_publication.os.replace", side_effect=fail_active_pointer):
            with self.assertRaisesRegex(OSError, "synthetic pointer failure"):
                self.publish("v2")

        self.assertEqual(self.store.current("2580")["version_id"], "v1")
        # A complete but unreferenced version may remain for later audit/cleanup.
        self.assertTrue(
            (Path(self.temp_dir.name) / "2580" / "versions" / "v2" / "manifest.json").exists()
        )

    def test_identical_retry_is_idempotent(self):
        first = self.publish("v1")
        second = self.publish("v1")
        self.assertEqual(first, second)

    def test_conflicting_reuse_of_version_id_fails(self):
        self.publish("v1")
        other_digest = hashlib.sha256(b"other-source").hexdigest()
        with self.assertRaisesRegex(ValueError, "different manifest"):
            self.publish("v1", source_sha256=other_digest)
        self.assertEqual(self.store.current("2580")["version_id"], "v1")

    def test_municipalities_have_independent_active_pointers(self):
        self.publish("v1", "2580")
        self.publish("v1", "2582")
        self.publish("v2", "2580")
        self.assertEqual(self.store.current("2580")["version_id"], "v2")
        self.assertEqual(self.store.current("2582")["version_id"], "v1")

    def test_invalid_identity_and_digest_fail_closed(self):
        with self.assertRaises(ValueError):
            self.publish("../bad")
        with self.assertRaises(ValueError):
            self.publish("v2", source_sha256="not-a-hash")


if __name__ == "__main__":
    unittest.main()
