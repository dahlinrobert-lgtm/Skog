"""Provider contract and integrity guards for PM-033 durable staging.

This module deliberately contains no concrete storage backend and performs no
network, filesystem, Azure, GitHub artifact, or publication I/O.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Mapping, Protocol, runtime_checkable


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True)
class StagingIdentity:
    """Immutable identity for one logical run, reusable across workflow retries."""

    run_id: str
    source_layer: str
    plan_fingerprint_sha256: str
    inventory_sha256: str
    schema_fingerprint_sha256: str
    partition_version: str

    def __post_init__(self) -> None:
        for name in (
            "run_id", "source_layer", "plan_fingerprint_sha256",
            "inventory_sha256", "schema_fingerprint_sha256", "partition_version",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name in (
            "plan_fingerprint_sha256", "inventory_sha256",
            "schema_fingerprint_sha256",
        ):
            value = getattr(self, name)
            if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest")

    @property
    def fingerprint_sha256(self) -> str:
        return sha256_bytes(canonical_json_bytes({
            "run_id": self.run_id,
            "source_layer": self.source_layer,
            "plan_fingerprint_sha256": self.plan_fingerprint_sha256,
            "inventory_sha256": self.inventory_sha256,
            "schema_fingerprint_sha256": self.schema_fingerprint_sha256,
            "partition_version": self.partition_version,
        }))


@dataclass(frozen=True)
class BatchKey:
    run_id: str
    partition_id: str
    batch_ordinal: int

    def __post_init__(self) -> None:
        if not self.run_id.strip() or not self.partition_id.strip():
            raise ValueError("run_id and partition_id are required")
        if isinstance(self.batch_ordinal, bool) or not isinstance(self.batch_ordinal, int) or self.batch_ordinal < 1:
            raise ValueError("batch_ordinal must be a positive integer")


@dataclass(frozen=True)
class BatchReceipt:
    sha256: str
    size_bytes: int
    feature_count: int
    object_ids_sha256: str

    def __post_init__(self) -> None:
        for name in ("sha256", "object_ids_sha256"):
            value = getattr(self, name)
            if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest")
        if self.size_bytes < 0:
            raise ValueError("size_bytes must be non-negative")
        if self.feature_count < 1:
            raise ValueError("feature_count must be positive")


def make_batch_receipt(
    payload: bytes, *, feature_count: int, object_ids_sha256: str,
) -> BatchReceipt:
    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes")
    return BatchReceipt(
        sha256=sha256_bytes(payload),
        size_bytes=len(payload),
        feature_count=feature_count,
        object_ids_sha256=object_ids_sha256,
    )


def verify_batch_payload(payload: bytes, receipt: BatchReceipt) -> None:
    """Raise on any readback mismatch; callers must not mark the batch complete."""
    if not isinstance(payload, bytes):
        raise TypeError("readback payload must be bytes")
    if len(payload) != receipt.size_bytes:
        raise ValueError("staged batch size does not match receipt")
    if sha256_bytes(payload) != receipt.sha256:
        raise ValueError("staged batch SHA-256 does not match receipt")


def assert_resume_compatible(
    expected: StagingIdentity, stored: StagingIdentity,
) -> None:
    """Resume only the same logical run and exact source/plan/schema identity."""
    if expected != stored:
        raise ValueError("staging identity mismatch; refusing resume")


@runtime_checkable
class DurableStagingProvider(Protocol):
    """Contract for a future durable backend.

    put_batch must be atomic and create-only: a retry with identical bytes is
    idempotent, while different bytes at the same key are rejected. A batch is
    visible only after its complete payload and receipt are committed together.
    Checkpoints must use atomic compare-and-swap semantics. Implementations must
    provide read-after-write consistency for both batches and checkpoints.
    """

    def put_batch(
        self, key: BatchKey, payload: bytes, receipt: BatchReceipt,
    ) -> None:
        """Atomically persist one immutable batch; reject conflicting overwrite."""
        ...

    def get_batch(self, key: BatchKey) -> tuple[bytes, BatchReceipt] | None:
        """Return committed bytes and receipt, or None if no committed batch exists."""
        ...

    def list_batch_keys(self, run_id: str, partition_id: str) -> list[BatchKey]:
        """List committed batch keys only; never expose in-progress writes."""
        ...

    def put_checkpoint(
        self,
        identity: StagingIdentity,
        checkpoint: Mapping[str, Any],
        *,
        expected_previous_sha256: str | None,
    ) -> str:
        """Atomically compare-and-swap a checkpoint and return its SHA-256."""
        ...

    def get_checkpoint(
        self, run_id: str,
    ) -> tuple[StagingIdentity, dict[str, Any], str] | None:
        """Read the latest committed checkpoint for a logical run."""
        ...


def verify_provider_batch(
    provider: DurableStagingProvider, key: BatchKey,
    expected_receipt: BatchReceipt,
) -> None:
    """Read back and verify a committed batch before recording completion."""
    result = provider.get_batch(key)
    if result is None:
        raise ValueError("staged batch is not committed")
    payload, stored_receipt = result
    if stored_receipt != expected_receipt:
        raise ValueError("staged batch receipt mismatch")
    verify_batch_payload(payload, expected_receipt)


def verify_checkpoint_identity(
    expected: StagingIdentity,
    stored: tuple[StagingIdentity, dict[str, Any], str] | None,
) -> dict[str, Any]:
    """Return checkpoint state only after exact identity and content-hash checks."""
    if stored is None:
        raise ValueError("no committed checkpoint exists")
    stored_identity, checkpoint, checkpoint_sha256 = stored
    assert_resume_compatible(expected, stored_identity)
    actual = sha256_bytes(canonical_json_bytes(checkpoint))
    if actual != checkpoint_sha256:
        raise ValueError("checkpoint SHA-256 mismatch")
    return checkpoint
