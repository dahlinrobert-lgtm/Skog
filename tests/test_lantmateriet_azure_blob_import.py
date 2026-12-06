from __future__ import annotations

import hashlib
import inspect
import json
from importlib.metadata import version
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from azure.storage.blob import BlobClient, ContentSettings

from scripts.lantmateriet_azure_blob_import import _content_settings, publish_delivery, upload_file_create_only


class Exists(Exception):
    status_code = 409


class FakeDownloader:
    def __init__(self, data: bytes):
        self.data = data
    def read(self, size: int = -1):
        if not hasattr(self, "offset"):
            self.offset = 0
        if size < 0:
            size = len(self.data)
        chunk = self.data[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


class FakeBlob:
    def __init__(self, container, name):
        self.container = container
        self.store, self.name = container.store, name
        self.readback_events = container.readback_events
    def upload_blob(self, data, *, overwrite, metadata, content_settings):
        if overwrite is not False:
            raise AssertionError("overwrite must always be false")
        payload = data.read() if hasattr(data, "read") else bytes(data)
        if self.container.corrupt_next_upload:
            payload += b"-corrupt"
            self.container.corrupt_next_upload = False
        if self.name in self.store:
            raise Exists()
        self.store[self.name] = (payload, dict(metadata))
    def get_blob_properties(self):
        self.readback_events.append(("properties", self.name))
        if self.name not in self.store:
            raise FileNotFoundError(self.name)
        return SimpleNamespace(metadata=self.store[self.name][1])
    def download_blob(self):
        self.readback_events.append(("download", self.name))
        return FakeDownloader(self.store[self.name][0])


class FakeContainer:
    def __init__(self):
        self.store = {}
        self.readback_events = []
        self.corrupt_next_upload = False
    def get_blob_client(self, name):
        return FakeBlob(self, name)


class AzureBlobImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.container = FakeContainer()
    def tearDown(self):
        self.tmp.cleanup()

    def make_delivery(self, *, status="complete", payload=b"synthetic-gpkg-zip"):
        (self.root / "packages").mkdir(exist_ok=True)
        package = self.root / "packages" / "2580.zip"
        package.write_bytes(payload)
        manifest = {
            "schema_version": 1,
            "delivery_id": "delivery-20261206-a",
            "status": status,
            "complete": status == "complete",
            "packages": [{
                "file": "packages/2580.zip",
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            }],
        }
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return self.root

    def test_installed_azure_sdk_contract(self):
        # Offline SDK contract check: no credentials or network calls.
        settings = _content_settings("application/zip")
        self.assertIsInstance(settings, ContentSettings)
        self.assertEqual(settings.content_type, "application/zip")
        parameters = inspect.signature(BlobClient.upload_blob).parameters
        # Azure SDK v12 exposes upload options through **kwargs.
        self.assertIn("kwargs", parameters)
        print(f"Verified azure-storage-blob SDK version: {version('azure-storage-blob')}")

    def test_create_only_upload_and_identical_retry(self):
        source = self.root / "source.zip"
        source.write_bytes(b"package")
        first = upload_file_create_only(
            self.container, local_path=source, blob_name="deliveries/x/source.zip",
            metadata={"delivery_id": "x"}, content_type="application/zip",
        )
        second = upload_file_create_only(
            self.container, local_path=source, blob_name="deliveries/x/source.zip",
            metadata={"delivery_id": "x"}, content_type="application/zip",
        )
        self.assertTrue(first)
        self.assertFalse(second)
        self.assertEqual(self.container.store["deliveries/x/source.zip"][0], b"package")

    def test_new_upload_is_read_back_and_verified_before_success(self):
        source = self.root / "readback.zip"
        source.write_bytes(b"remote-readback-check")
        created = upload_file_create_only(
            self.container, local_path=source, blob_name="deliveries/x/readback.zip",
            metadata={"delivery_id": "x"}, content_type="application/zip",
        )
        self.assertTrue(created)
        payload, metadata = self.container.store["deliveries/x/readback.zip"]
        self.assertEqual(payload, b"remote-readback-check")
        self.assertEqual(metadata["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(metadata["bytes"], str(len(payload)))
        self.assertEqual(
            self.container.readback_events,
            [("properties", "deliveries/x/readback.zip"), ("download", "deliveries/x/readback.zip")],
        )

    def test_new_upload_readback_mismatch_fails_closed(self):
        source = self.root / "corrupt.zip"
        source.write_bytes(b"expected-content")
        self.container.corrupt_next_upload = True
        with self.assertRaisesRegex(RuntimeError, "content differs"):
            upload_file_create_only(
                self.container, local_path=source, blob_name="deliveries/x/corrupt.zip",
                metadata={"delivery_id": "x"}, content_type="application/zip",
            )
        # The unreferenced object remains; no overwrite/delete cleanup is attempted.
        self.assertIn("deliveries/x/corrupt.zip", self.container.store)

    def test_delivery_manifest_is_read_back_after_creation(self):
        self.make_delivery()
        publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        self.assertEqual(
            self.container.readback_events[-2:],
            [
                ("properties", "deliveries/delivery-20261206-a/manifest.json"),
                ("download", "deliveries/delivery-20261206-a/manifest.json"),
            ],
        )

    def test_conflicting_existing_blob_fails_closed(self):
        source = self.root / "source.zip"
        source.write_bytes(b"new")
        blob = self.container.get_blob_client("same")
        blob.upload_blob(b"old", overwrite=False, metadata={"sha256": hashlib.sha256(b"old").hexdigest(), "bytes": "3"}, content_settings={})
        with self.assertRaisesRegex(RuntimeError, "conflicts|differs"):
            upload_file_create_only(self.container, local_path=source, blob_name="same", metadata={})

    def test_partial_delivery_rejected_before_upload(self):
        self.make_delivery(status="partial")
        with self.assertRaisesRegex(RuntimeError, "not explicitly complete"):
            publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        self.assertEqual(self.container.store, {})

    def test_package_mismatch_rejected_before_upload(self):
        self.make_delivery()
        (self.root / "packages" / "2580.zip").write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError, "integrity mismatch"):
            publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        self.assertEqual(self.container.store, {})

    def test_manifest_written_after_package_and_retry_is_idempotent(self):
        self.make_delivery()
        result = publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        names = list(self.container.store)
        self.assertEqual(names[-1], "deliveries/delivery-20261206-a/manifest.json")
        self.assertEqual(result["status"], "published")
        retry = publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        self.assertEqual(retry["newly_uploaded_packages"], 0)
        self.assertFalse(retry["manifest_created"])

    def test_extra_unlisted_file_rejected(self):
        self.make_delivery()
        (self.root / "unlisted.bin").write_bytes(b"extra")
        with self.assertRaisesRegex(RuntimeError, "inventory differs"):
            publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        self.assertEqual(self.container.store, {})


    def test_download_stream_supports_azure_chunks_api(self):
        class ChunkDownloader:
            def chunks(self):
                yield b"chunk-one"
                yield b"-chunk-two"
        payload = b"chunk-one-chunk-two"
        blob = self.container.get_blob_client("deliveries/x/chunks.zip")
        blob.upload_blob(
            payload,
            overwrite=False,
            metadata={
                "sha256": hashlib.sha256(payload).hexdigest(),
                "bytes": str(len(payload)),
            },
            content_settings={},
        )
        blob.download_blob = lambda: ChunkDownloader()
        from scripts.lantmateriet_azure_blob_import import _verify_existing
        _verify_existing(blob, hashlib.sha256(payload).hexdigest(), len(payload))

    def test_noncanonical_and_unsafe_manifest_paths_rejected_before_upload(self):
        for unsafe in ("packages//2580.zip", "packages/./2580.zip", "../outside.zip", "packages\\\\2580.zip", "C:/outside.zip"):
            with self.subTest(path=unsafe):
                root = self.make_delivery()
                manifest_path = root / "manifest.json"
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                manifest["packages"][0]["file"] = unsafe
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaises(ValueError):
                    publish_delivery(self.container, delivery_dir=root, delivery_id="delivery-20261206-a")
                self.assertEqual(self.container.store, {})

    def test_symlink_package_rejected_before_upload(self):
        self.make_delivery()
        outside = self.root.parent / f"{self.root.name}-outside.zip"
        outside.write_bytes(b"outside")
        package = self.root / "packages" / "2580.zip"
        package.unlink()
        package.symlink_to(outside)
        manifest = {
            "delivery_id": "delivery-20261206-a",
            "status": "complete",
            "complete": True,
            "packages": [{
                "file": "packages/2580.zip",
                "bytes": len(b"outside"),
                "sha256": hashlib.sha256(b"outside").hexdigest(),
            }],
        }
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        try:
            with self.assertRaisesRegex(RuntimeError, "Symlinks"):
                publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
            self.assertEqual(self.container.store, {})
        finally:
            outside.unlink(missing_ok=True)

    def test_nested_manifest_named_file_is_not_ignored_as_unlisted(self):
        self.make_delivery()
        (self.root / "packages" / "manifest.json").write_text("extra", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "inventory differs"):
            publish_delivery(self.container, delivery_dir=self.root, delivery_id="delivery-20261206-a")
        self.assertEqual(self.container.store, {})


if __name__ == "__main__":
    unittest.main()
