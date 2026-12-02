"""Azure Blob implementation of the PM-033 durable staging contract.

The caller supplies an already-authorized container client. This module never
creates containers, assigns roles, provisions resources, or starts source-data
collection. Use only with a separately approved staging container.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping

from azure.core import MatchConditions
from azure.core.exceptions import ResourceExistsError, ResourceModifiedError
from azure.storage.blob import ContentSettings

from scripts.completed_harvest_staging_provider import (
    BatchKey,
    BatchReceipt,
    DurableStagingProvider,
    StagingIdentity,
    canonical_json_bytes,
    make_batch_receipt,
    verify_batch_payload,
)

_COMPONENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_BATCH_RE = re.compile(r"^([0-9]{8})\.jsonl\.gz$")


def _safe_component(value: str, label: str) -> str:
    if not isinstance(value, str) or not _COMPONENT_RE.fullmatch(value):
        raise ValueError(f"unsafe {label}")
    if value in {".", ".."}:
        raise ValueError(f"unsafe {label}")
    return value


def _batch_blob_name(key: BatchKey) -> str:
    run_id = _safe_component(key.run_id, "run_id")
    partition_id = _safe_component(key.partition_id, "partition_id")
    return (
        f"runs/{run_id}/partitions/{partition_id}/"
        f"batches/{key.batch_ordinal:08d}.jsonl.gz"
    )


def _checkpoint_blob_name(run_id: str) -> str:
    return f"runs/{_safe_component(run_id, 'run_id')}/checkpoint.json"


def _receipt_metadata(receipt: BatchReceipt) -> dict[str, str]:
    return {
        "commit_state": "complete",
        "sha256": receipt.sha256,
        "size_bytes": str(receipt.size_bytes),
        "feature_count": str(receipt.feature_count),
        "object_ids_sha256": receipt.object_ids_sha256,
    }


def _receipt_from_metadata(metadata: Mapping[str, str]) -> BatchReceipt:
    try:
        if metadata.get("commit_state") != "complete":
            raise ValueError("batch is not marked complete")
        return BatchReceipt(
            sha256=metadata["sha256"],
            size_bytes=int(metadata["size_bytes"]),
            feature_count=int(metadata["feature_count"]),
            object_ids_sha256=metadata["object_ids_sha256"],
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("invalid or incomplete Azure batch receipt metadata") from exc


class AzureBlobStagingProvider:
    """DurableStagingProvider backed by one pre-existing Azure Blob container.

    Azure block-blob upload is used as the atomic object-commit boundary.
    Historical batch keys are create-only. Checkpoint updates use ETag
    conditional writes (compare-and-swap). The provider does not publish
    manifests/latest and does not infer that a missing blob means missing source
    data.
    """

    def __init__(self, container_client: Any):
        if container_client is None:
            raise ValueError("an existing authorized container_client is required")
        self._container = container_client

    def put_batch(self, key: BatchKey, payload: bytes, receipt: BatchReceipt) -> None:
        verify_batch_payload(payload, receipt)
        name = _batch_blob_name(key)
        blob = self._container.get_blob_client(name)
        try:
            blob.upload_blob(
                payload,
                overwrite=False,
                metadata=_receipt_metadata(receipt),
                content_settings=ContentSettings(content_type="application/octet-stream"),
            )
        except ResourceExistsError:
            self._assert_existing_batch_matches(blob, payload, receipt)

    @staticmethod
    def _assert_existing_batch_matches(blob: Any, payload: bytes, receipt: BatchReceipt) -> None:
        props = blob.get_blob_properties()
        stored_receipt = _receipt_from_metadata(props.metadata or {})
        if stored_receipt != receipt:
            raise ValueError("immutable Azure batch key has a conflicting receipt")
        if blob.download_blob().readall() != payload:
            raise ValueError("immutable Azure batch key has conflicting payload bytes")

    def get_batch(self, key: BatchKey) -> tuple[bytes, BatchReceipt] | None:
        blob = self._container.get_blob_client(_batch_blob_name(key))
        try:
            props = blob.get_blob_properties()
        except Exception as exc:
            if getattr(exc, "status_code", None) == 404:
                return None
            raise
        receipt = _receipt_from_metadata(props.metadata or {})
        payload = blob.download_blob().readall()
        verify_batch_payload(payload, receipt)
        return payload, receipt

    def list_batch_keys(self, run_id: str, partition_id: str) -> list[BatchKey]:
        run_id = _safe_component(run_id, "run_id")
        partition_id = _safe_component(partition_id, "partition_id")
        prefix = f"runs/{run_id}/partitions/{partition_id}/batches/"
        keys = []
        for item in self._container.list_blobs(name_starts_with=prefix, include=["metadata"]):
            name = getattr(item, "name", "")
            suffix = name[len(prefix):] if name.startswith(prefix) else ""
            match = _BATCH_RE.fullmatch(suffix)
            if not match:
                continue
            metadata = getattr(item, "metadata", None) or {}
            if metadata.get("commit_state") != "complete":
                continue
            keys.append(BatchKey(run_id, partition_id, int(match.group(1))))
        return sorted(keys, key=lambda item: item.batch_ordinal)

    def put_checkpoint(
        self,
        identity: StagingIdentity,
        checkpoint: Mapping[str, Any],
        *,
        expected_previous_sha256: str | None,
    ) -> str:
        name = _checkpoint_blob_name(identity.run_id)
        blob = self._container.get_blob_client(name)
        payload = canonical_json_bytes(dict(checkpoint))
        digest = make_batch_receipt(
            payload, feature_count=1, object_ids_sha256="0" * 64,
        ).sha256
        metadata = {
            "commit_state": "complete",
            "checkpoint_sha256": digest,
            "identity_json": canonical_json_bytes(identity.__dict__).decode("utf-8"),
        }
        try:
            props = blob.get_blob_properties()
        except Exception as exc:
            if getattr(exc, "status_code", None) != 404:
                raise
            if expected_previous_sha256 is not None:
                raise ValueError("checkpoint missing; refusing stale compare-and-swap") from exc
            try:
                blob.upload_blob(
                    payload,
                    overwrite=False,
                    metadata=metadata,
                    content_settings=ContentSettings(content_type="application/json"),
                )
            except ResourceExistsError as race:
                raise ValueError("checkpoint create conflict; retry from a fresh read") from race
            return digest

        current_metadata = props.metadata or {}
        current_identity = self._identity_from_metadata(current_metadata)
        if current_identity != identity:
            raise ValueError("checkpoint identity is immutable for a logical run")
        current_digest = current_metadata.get("checkpoint_sha256")
        if current_digest == digest:
            return digest
        if current_digest != expected_previous_sha256:
            raise ValueError("checkpoint compare-and-swap conflict")
        try:
            blob.upload_blob(
                payload,
                overwrite=True,
                etag=props.etag,
                match_condition=MatchConditions.IfNotModified,
                metadata=metadata,
                content_settings=ContentSettings(content_type="application/json"),
            )
        except ResourceModifiedError as exc:
            raise ValueError("checkpoint compare-and-swap conflict") from exc
        return digest

    def get_checkpoint(
        self, run_id: str,
    ) -> tuple[StagingIdentity, dict[str, Any], str] | None:
        blob = self._container.get_blob_client(_checkpoint_blob_name(run_id))
        try:
            props = blob.get_blob_properties()
        except Exception as exc:
            if getattr(exc, "status_code", None) == 404:
                return None
            raise
        metadata = props.metadata or {}
        if metadata.get("commit_state") != "complete":
            raise ValueError("checkpoint is not marked complete")
        identity = self._identity_from_metadata(metadata)
        payload = blob.download_blob().readall()
        checkpoint = json.loads(payload.decode("utf-8"))
        digest = metadata.get("checkpoint_sha256")
        actual = make_batch_receipt(
            payload, feature_count=1, object_ids_sha256="0" * 64,
        ).sha256
        if not digest or digest != actual:
            raise ValueError("checkpoint SHA-256 mismatch")
        if not isinstance(checkpoint, dict):
            raise ValueError("checkpoint payload must be a JSON object")
        return identity, checkpoint, digest

    @staticmethod
    def _identity_from_metadata(metadata: Mapping[str, str]) -> StagingIdentity:
        try:
            value = json.loads(metadata["identity_json"])
            return StagingIdentity(**value)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError("invalid Azure checkpoint identity metadata") from exc
