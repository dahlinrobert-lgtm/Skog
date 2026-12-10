from __future__ import annotations
import hashlib, json, unittest
from types import SimpleNamespace
from azure.core import MatchConditions
from scripts.lantmateriet_azure_municipal_pointer import publish_active_municipal_version

class Exists(Exception):
    status_code = 409
class Modified(Exception):
    status_code = 412
class Downloader:
    def __init__(self, value): self.value = value
    def readall(self): return self.value
class Blob:
    def __init__(self, store, name): self.store, self.name = store, name
    def upload_blob(self, data, *, overwrite, metadata, content_settings, etag=None, match_condition=None):
        value = data.read() if hasattr(data, "read") else bytes(data)
        existing = self.store.get(self.name)
        if existing and not overwrite: raise Exists()
        if existing and (etag != existing["etag"] or match_condition != MatchConditions.IfNotModified): raise Modified()
        if not existing and overwrite: raise Modified()
        self.store[self.name] = {"data": value, "metadata": dict(metadata), "etag": str(len(value))}
    def get_blob_properties(self):
        value = self.store[self.name]
        return SimpleNamespace(metadata=value["metadata"], etag=value["etag"])
    def download_blob(self): return Downloader(self.store[self.name]["data"])
class Container:
    def __init__(self): self.store = {}
    def get_blob_client(self, name): return Blob(self.store, name)

class AzureMunicipalPointerTests(unittest.TestCase):
    def setUp(self):
        self.container, self.delivery_id = Container(), "run-20261210-2580"
        payload = b"synthetic municipality zip"
        package_sha = hashlib.sha256(payload).hexdigest()
        manifest = {"delivery_id": self.delivery_id, "status": "complete", "complete": True,
          "packages": [{"file": "packages/2580.zip", "bytes": len(payload), "sha256": package_sha}]}
        raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        self.container.store[f"deliveries/{self.delivery_id}/packages/2580.zip"] = {
          "data": payload, "metadata": {"sha256": package_sha, "bytes": str(len(payload))}, "etag": "1"}
        self.container.store[f"deliveries/{self.delivery_id}/manifest.json"] = {
          "data": raw, "metadata": {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": str(len(raw))}, "etag": "2"}
    def test_create_only_initial_pointer_and_retry(self):
        first = publish_active_municipal_version(self.container, municipality_code="2580", delivery_id=self.delivery_id)
        second = publish_active_municipal_version(self.container, municipality_code="2580", delivery_id=self.delivery_id)
        self.assertEqual(first, second)
        self.assertEqual(json.loads(self.container.store["municipalities/2580/active.json"]["data"]), first)
    def test_rejects_incomplete_delivery_without_pointer(self):
        blob = self.container.store[f"deliveries/{self.delivery_id}/manifest.json"]
        manifest = json.loads(blob["data"]); manifest["complete"] = False
        raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        blob["data"] = raw; blob["metadata"] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": str(len(raw))}
        with self.assertRaisesRegex(RuntimeError, "complete"):
            publish_active_municipal_version(self.container, municipality_code="2580", delivery_id=self.delivery_id)
        self.assertNotIn("municipalities/2580/active.json", self.container.store)
    def test_rejects_missing_municipal_package(self):
        with self.assertRaisesRegex(RuntimeError, "exactly one package"):
            publish_active_municipal_version(self.container, municipality_code="2582", delivery_id=self.delivery_id)
    def test_rejects_corrupt_package_readback(self):
        self.container.store[f"deliveries/{self.delivery_id}/packages/2580.zip"]["data"] = b"tampered"
        with self.assertRaisesRegex(RuntimeError, "checksum"):
            publish_active_municipal_version(self.container, municipality_code="2580", delivery_id=self.delivery_id)
    def test_rejects_unsafe_municipality_code(self):
        with self.assertRaisesRegex(ValueError, "four-digit"):
            publish_active_municipal_version(self.container, municipality_code="../", delivery_id=self.delivery_id)

if __name__ == "__main__": unittest.main()
