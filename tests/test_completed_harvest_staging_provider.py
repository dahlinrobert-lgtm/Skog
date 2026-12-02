from __future__ import annotations

import unittest

from scripts.completed_harvest_staging_provider import (
    BatchKey,
    BatchReceipt,
    StagingIdentity,
    assert_resume_compatible,
    make_batch_receipt,
    sha256_bytes,
    verify_batch_payload,
    verify_checkpoint_identity,
    verify_provider_batch,
)


class SyntheticProvider:
    """In-memory contract fixture; not a durable or production adapter."""

    def __init__(self):
        self.batches = {}
        self.checkpoints = {}
        self.fail_before_batch_commit = False

    def put_batch(self, key, payload, receipt):
        if sha256_bytes(payload) != receipt.sha256 or len(payload) != receipt.size_bytes:
            raise ValueError("payload does not match receipt")
        if self.fail_before_batch_commit:
            raise RuntimeError("synthetic interruption before commit")
        existing = self.batches.get(key)
        if existing is not None and existing != (payload, receipt):
            raise ValueError("immutable batch key already contains different bytes")
        self.batches[key] = (bytes(payload), receipt)

    def get_batch(self, key):
        return self.batches.get(key)

    def list_batch_keys(self, run_id, partition_id):
        return sorted(
            (key for key in self.batches if key.run_id == run_id and key.partition_id == partition_id),
            key=lambda key: key.batch_ordinal,
        )

    def put_checkpoint(self, identity, checkpoint, *, expected_previous_sha256):
        existing = self.checkpoints.get(identity.run_id)
        if existing is not None and existing[0] != identity:
            raise ValueError("checkpoint identity is immutable for a logical run")
        current_hash = existing[2] if existing else None
        if current_hash != expected_previous_sha256:
            raise ValueError("checkpoint compare-and-swap conflict")
        payload_hash = sha256_bytes(
            __import__("json").dumps(
                checkpoint, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")
        )
        self.checkpoints[identity.run_id] = (identity, dict(checkpoint), payload_hash)
        return payload_hash

    def get_checkpoint(self, run_id):
        return self.checkpoints.get(run_id)


def identity(**overrides):
    values = {
        "run_id": "logical-run-001",
        "source_layer": "completed-harvest-layer-1",
        "plan_fingerprint_sha256": "a" * 64,
        "inventory_sha256": "b" * 64,
        "schema_fingerprint_sha256": "c" * 64,
        "partition_version": "completed-harvest-national-partition-v1",
    }
    values.update(overrides)
    return StagingIdentity(**values)


class CompletedHarvestStagingProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = SyntheticProvider()
        self.key = BatchKey("logical-run-001", "part-0001", 1)
        self.payload = b'{"features":[{"id":1}]}\n'
        self.receipt = make_batch_receipt(
            self.payload, feature_count=1, object_ids_sha256="d" * 64,
        )

    def test_batch_is_not_visible_after_interrupted_write(self):
        self.provider.fail_before_batch_commit = True
        with self.assertRaisesRegex(RuntimeError, "interruption"):
            self.provider.put_batch(self.key, self.payload, self.receipt)
        self.assertIsNone(self.provider.get_batch(self.key))
        self.assertEqual(self.provider.list_batch_keys("logical-run-001", "part-0001"), [])

    def test_batch_write_is_idempotent_for_identical_payload(self):
        self.provider.put_batch(self.key, self.payload, self.receipt)
        self.provider.put_batch(self.key, self.payload, self.receipt)
        verify_provider_batch(self.provider, self.key, self.receipt)
        self.assertEqual(len(self.provider.list_batch_keys("logical-run-001", "part-0001")), 1)

    def test_batch_key_rejects_conflicting_overwrite(self):
        self.provider.put_batch(self.key, self.payload, self.receipt)
        changed = b'{"features":[{"id":2}]}\n'
        changed_receipt = make_batch_receipt(
            changed, feature_count=1, object_ids_sha256="e" * 64,
        )
        with self.assertRaisesRegex(ValueError, "different bytes"):
            self.provider.put_batch(self.key, changed, changed_receipt)

    def test_readback_detects_corruption(self):
        self.provider.put_batch(self.key, self.payload, self.receipt)
        self.provider.batches[self.key] = (b"corrupt", self.receipt)
        with self.assertRaisesRegex(ValueError, "size does not match"):
            verify_provider_batch(self.provider, self.key, self.receipt)

    def test_receipt_rejects_invalid_hash_or_counts(self):
        with self.assertRaises(ValueError):
            BatchReceipt("bad", 1, 1, "d" * 64)
        with self.assertRaises(ValueError):
            make_batch_receipt(b"x", feature_count=0, object_ids_sha256="d" * 64)

    def test_resume_requires_exact_identity(self):
        assert_resume_compatible(identity(), identity())
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            assert_resume_compatible(identity(), identity(schema_fingerprint_sha256="f" * 64))

    def test_checkpoint_roundtrip_and_hash_validation(self):
        run_identity = identity()
        checkpoint = {"completed_batches": ["part-0001:1"], "status": "staging"}
        digest = self.provider.put_checkpoint(
            run_identity, checkpoint, expected_previous_sha256=None,
        )
        self.assertEqual(
            verify_checkpoint_identity(run_identity, self.provider.get_checkpoint(run_identity.run_id)),
            checkpoint,
        )
        self.assertEqual(digest, self.provider.get_checkpoint(run_identity.run_id)[2])

    def test_checkpoint_compare_and_swap_rejects_stale_writer(self):
        run_identity = identity()
        self.provider.put_checkpoint(
            run_identity, {"revision": 1}, expected_previous_sha256=None,
        )
        with self.assertRaisesRegex(ValueError, "compare-and-swap"):
            self.provider.put_checkpoint(
                run_identity, {"revision": 2}, expected_previous_sha256=None,
            )

    def test_checkpoint_resume_rejects_changed_plan_or_schema(self):
        run_identity = identity()
        self.provider.put_checkpoint(
            run_identity, {"revision": 1}, expected_previous_sha256=None,
        )
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            verify_checkpoint_identity(
                identity(plan_fingerprint_sha256="f" * 64),
                self.provider.get_checkpoint(run_identity.run_id),
            )

    def test_checkpoint_resume_rejects_corrupt_checkpoint_hash(self):
        run_identity = identity()
        self.provider.put_checkpoint(
            run_identity, {"revision": 1}, expected_previous_sha256=None,
        )
        stored_identity, checkpoint, _ = self.provider.get_checkpoint(run_identity.run_id)
        self.provider.checkpoints[run_identity.run_id] = (
            stored_identity, {"revision": 99}, "0" * 64,
        )
        with self.assertRaisesRegex(ValueError, "checkpoint SHA-256"):
            verify_checkpoint_identity(
                run_identity, self.provider.get_checkpoint(run_identity.run_id),
            )


if __name__ == "__main__":
    unittest.main()
