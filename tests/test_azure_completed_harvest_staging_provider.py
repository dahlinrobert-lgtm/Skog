from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from azure.core import MatchConditions
from azure.core.exceptions import ResourceExistsError, ResourceModifiedError

from scripts.azure_completed_harvest_staging_provider import AzureBlobStagingProvider
from scripts.completed_harvest_staging_provider import (
    BatchKey, StagingIdentity, make_batch_receipt, verify_checkpoint_identity,
)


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
        if not overwrite:
            if current is not None:
                raise ResourceExistsError("already exists")
        else:
            if current is None or current["etag"] != etag or match_condition != MatchConditions.IfNotModified:
                raise ResourceModifiedError("etag conflict")
        self.container.revision += 1
        self.container.objects[self.name] = {
            "body": bytes(data), "metadata": dict(metadata),
            "etag": f'"{self.container.revision}"',
        }

    def get_blob_properties(self):
        item = self.container.objects.get(self.name)
        if item is None:
            raise NotFound()
        return SimpleNamespace(metadata=item["metadata"], etag=item["etag"], size=len(item["body"]))

    def download_blob(self):
        item = self.container.objects.get(self.name)
        if item is None:
            raise NotFound()
        return FakeDownload(item["body"])


class FakeContainer:
    def __init__(self):
        self.objects = {}
        self.revision = 0

    def get_blob_client(self, name):
        return FakeBlob(self, name)

    def list_blobs(self, name_starts_with, include=None):
        return [
            SimpleNamespace(name=name, metadata=item["metadata"])
            for name, item in self.objects.items() if name.startswith(name_starts_with)
        ]


def make_identity(**overrides):
    values = {
        "run_id": "run-001",
        "source_layer": "completed-harvest-layer-1",
        "plan_fingerprint_sha256": "a" * 64,
        "inventory_sha256": "b" * 64,
        "schema_fingerprint_sha256": "c" * 64,
        "partition_version": "partition-v1",
    }
    values.update(overrides)
    return StagingIdentity(**values)


class AzureBlobStagingProviderTests(unittest.TestCase):
    def setUp(self):
        self.container = FakeContainer()
        self.provider = AzureBlobStagingProvider(self.container)
        self.key = BatchKey("run-001", "part-0001", 1)
        self.payload = b"synthetic-gzip-payload"
        self.receipt = make_batch_receipt(
            self.payload, feature_count=1, object_ids_sha256="d" * 64,
        )

    def test_batch_create_only_and_identical_retry(self):
        self.provider.put_batch(self.key, self.payload, self.receipt)
        self.provider.put_batch(self.key, self.payload, self.receipt)
        self.assertEqual(self.provider.get_batch(self.key), (self.payload, self.receipt))
        self.assertEqual(self.provider.list_batch_keys("run-001", "part-0001"), [self.key])

    def test_batch_conflicting_retry_rejected(self):
        self.provider.put_batch(self.key, self.payload, self.receipt)
        other = b"different-payload"
        other_receipt = make_batch_receipt(
            other, feature_count=1, object_ids_sha256="e" * 64,
        )
        with self.assertRaisesRegex(ValueError, "conflicting receipt"):
            self.provider.put_batch(self.key, other, other_receipt)

    def test_batch_payload_corruption_detected_on_read(self):
        self.provider.put_batch(self.key, self.payload, self.receipt)
        self.container.objects[next(iter(self.container.objects))]["body"] = b"corrupt"
        with self.assertRaisesRegex(ValueError, "size does not match"):
            self.provider.get_batch(self.key)

    def test_rejects_unsafe_key_components(self):
        with self.assertRaisesRegex(ValueError, "unsafe"):
            self.provider.put_batch(
                BatchKey("run-001", "../escape", 1), self.payload, self.receipt,
            )

    def test_checkpoint_create_then_compare_and_swap(self):
        identity = make_identity()
        first = {"completed_batches": [], "revision": 1}
        first_hash = self.provider.put_checkpoint(
            identity, first, expected_previous_sha256=None,
        )
        self.assertEqual(
            verify_checkpoint_identity(identity, self.provider.get_checkpoint("run-001")),
            first,
        )
        second = {"completed_batches": ["part-0001:1"], "revision": 2}
        second_hash = self.provider.put_checkpoint(
            identity, second, expected_previous_sha256=first_hash,
        )
        self.assertNotEqual(first_hash, second_hash)
        self.assertEqual(self.provider.get_checkpoint("run-001")[1], second)

    def test_checkpoint_stale_writer_rejected(self):
        identity = make_identity()
        current_hash = self.provider.put_checkpoint(
            identity, {"revision": 1}, expected_previous_sha256=None,
        )
        self.provider.put_checkpoint(
            identity, {"revision": 2}, expected_previous_sha256=current_hash,
        )
        with self.assertRaisesRegex(ValueError, "compare-and-swap"):
            self.provider.put_checkpoint(
                identity, {"revision": 3}, expected_previous_sha256=current_hash,
            )

    def test_checkpoint_identity_change_rejected(self):
        identity = make_identity()
        self.provider.put_checkpoint(
            identity, {"revision": 1}, expected_previous_sha256=None,
        )
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.provider.put_checkpoint(
                make_identity(schema_fingerprint_sha256="f" * 64),
                {"revision": 2}, expected_previous_sha256=None,
            )

    def test_checkpoint_corruption_detected(self):
        identity = make_identity()
        self.provider.put_checkpoint(
            identity, {"revision": 1}, expected_previous_sha256=None,
        )
        name = next(iter(self.container.objects))
        self.container.objects[name]["body"] = b'{"revision":99}'
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.provider.get_checkpoint("run-001")

    def test_checkpoint_identical_retry_is_idempotent(self):
        identity = make_identity()
        value = {"revision": 1}
        digest = self.provider.put_checkpoint(
            identity, value, expected_previous_sha256=None,
        )
        self.assertEqual(
            self.provider.put_checkpoint(identity, value, expected_previous_sha256=None),
            digest,
        )


if __name__ == "__main__":
    unittest.main()
