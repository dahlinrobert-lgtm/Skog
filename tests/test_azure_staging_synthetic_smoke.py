from __future__ import annotations

import base64
import hashlib
import unittest

from scripts.azure_completed_harvest_staging_provider import AzureBlobStagingProvider
from scripts.completed_harvest_staging_provider import BatchKey, make_batch_receipt


class NotFound(Exception):
    status_code = 404


class FakeDownload:
    def __init__(self, body):
        self.body = body

    def readall(self):
        return self.body


class FakeBlob:
    def __init__(self, container, name):
        self.container, self.name = container, name

    def upload_blob(self, data, *, overwrite, metadata, content_settings,
                    etag=None, match_condition=None):
        current = self.container.objects.get(self.name)
        if not overwrite and current is not None:
            from azure.core.exceptions import ResourceExistsError
            raise ResourceExistsError("already exists")
        self.container.revision += 1
        self.container.objects[self.name] = {
            "body": bytes(data), "metadata": dict(metadata),
            "etag": f'"{self.container.revision}"',
        }

    def stage_block(self, *, block_id, data):
        self.container.uncommitted.setdefault(self.name, {})[block_id] = bytes(data)

    def get_blob_properties(self):
        item = self.container.objects.get(self.name)
        if item is None:
            raise NotFound()
        return type("Props", (), {
            "metadata": item["metadata"], "etag": item["etag"], "size": len(item["body"]),
        })()

    def download_blob(self):
        item = self.container.objects.get(self.name)
        if item is None:
            raise NotFound()
        return FakeDownload(item["body"])


class FakeContainer:
    def __init__(self):
        self.objects = {}
        self.uncommitted = {}
        self.revision = 0

    def get_blob_client(self, name):
        return FakeBlob(self, name)

    def list_blobs(self, name_starts_with, include=None):
        return [
            type("Item", (), {"name": name, "metadata": item["metadata"]})()
            for name, item in self.objects.items() if name.startswith(name_starts_with)
        ]


class AzureInterruptedWriteTests(unittest.TestCase):
    def test_uncommitted_block_is_not_a_visible_batch(self):
        container = FakeContainer()
        blob = container.get_blob_client("pm033-synthetic/run-1/interrupted.jsonl.gz")
        block_id = base64.b64encode(b"block-0001").decode("ascii")
        blob.stage_block(block_id=block_id, data=b"partial synthetic bytes")

        with self.assertRaises(NotFound):
            blob.get_blob_properties()
        self.assertEqual(list(container.list_blobs("pm033-synthetic/run-1/")), [])
        self.assertIn(block_id, container.uncommitted[blob.name])

    def test_committed_synthetic_batch_readback_and_recovery_copy(self):
        container = FakeContainer()
        provider = AzureBlobStagingProvider(container)
        payload = b'{"type":"synthetic","id":"fixture-1"}\\n'
        receipt = make_batch_receipt(
            payload, feature_count=1,
            object_ids_sha256=hashlib.sha256(b"fixture-1").hexdigest(),
        )
        key = BatchKey("run-1", "part-1", 1)
        provider.put_batch(key, payload, receipt)
        restored = provider.get_batch(key)
        self.assertEqual(restored, (payload, receipt))
        self.assertEqual(hashlib.sha256(restored[0]).hexdigest(), receipt.sha256)

        recovery_key = BatchKey("run-1", "recovery-copy", 1)
        recovery_receipt = make_batch_receipt(
            restored[0], feature_count=1,
            object_ids_sha256=hashlib.sha256(b"fixture-1").hexdigest(),
        )
        provider.put_batch(recovery_key, restored[0], recovery_receipt)
        self.assertEqual(
            provider.get_batch(recovery_key), (payload, recovery_receipt),
        )


if __name__ == "__main__":
    unittest.main()
