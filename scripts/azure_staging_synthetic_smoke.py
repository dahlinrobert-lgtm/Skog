"""Opt-in synthetic Azure Blob smoke test for PM-033.

This script writes only deterministic synthetic bytes under a unique test prefix.
It never reads from Skogsstyrelsen or any other source endpoint, provisions Azure
resources, changes RBAC, deletes blobs, or publishes manifests/latest pointers.

Required environment:
  AZURE_STORAGE_ACCOUNT_URL=https://<account>.blob.core.windows.net
  SKOG_PM033_AZURE_TEST_CONTAINER=<pre-created dedicated test container>
  SKOG_PM033_AZURE_TEST_APPROVED=YES

Authentication uses DefaultAzureCredential. The identity should have only
container-scoped Storage Blob Data Contributor on the dedicated test container.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from typing import Any

from azure.core.exceptions import ResourceExistsError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"required environment variable is missing: {name}")
    return value


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_blob(blob: Any) -> bytes:
    return blob.download_blob().readall()


def run_smoke_test() -> dict[str, Any]:
    account_url = _required_env("AZURE_STORAGE_ACCOUNT_URL")
    container_name = _required_env("SKOG_PM033_AZURE_TEST_CONTAINER")
    approval = _required_env("SKOG_PM033_AZURE_TEST_APPROVED")
    if approval != "YES":
        raise RuntimeError("explicit approval guard failed; set SKOG_PM033_AZURE_TEST_APPROVED=YES")
    if not account_url.startswith("https://") or ".blob.core.windows.net" not in account_url:
        raise RuntimeError("AZURE_STORAGE_ACCOUNT_URL must be an Azure Blob HTTPS account URL")
    if not container_name or "/" in container_name:
        raise RuntimeError("container name must be a single pre-created container name")

    credential = DefaultAzureCredential()
    service = BlobServiceClient(account_url=account_url, credential=credential)
    container = service.get_container_client(container_name)
    # Read-only preflight: this deliberately fails if the container does not exist.
    container.get_container_properties()

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]
    prefix = f"pm033-synthetic/{run_id}"
    batch_name = f"{prefix}/batch.jsonl.gz"
    interrupted_name = f"{prefix}/interrupted-uncommitted.jsonl.gz"
    recovery_name = f"{prefix}/recovery-copy/batch.jsonl.gz"

    # This is deliberately plain synthetic data, not a source-derived payload.
    payload = (
        b'{"type":"synthetic","feature_id":"fixture-001","value":17}\\n'
        b'{"type":"synthetic","feature_id":"fixture-002","value":23}\\n'
    )
    expected_hash = _sha256(payload)
    report: dict[str, Any] = {
        "schema_version": 1,
        "test": "pm033_azure_synthetic_smoke",
        "status": "running",
        "run_id": run_id,
        "container": container_name,
        "prefix": prefix,
        "source_data_used": False,
        "production_resources_touched": False,
        "checks": {},
        "objects": {},
    }

    batch = container.get_blob_client(batch_name)
    batch.upload_blob(payload, overwrite=False, metadata={
        "purpose": "pm033-synthetic-test",
        "commit_state": "complete",
        "sha256": expected_hash,
    })
    readback = _read_blob(batch)
    props = batch.get_blob_properties()
    if readback != payload or _sha256(readback) != expected_hash:
        raise RuntimeError("batch readback or SHA-256 verification failed")
    if int(props.size) != len(payload) or (props.metadata or {}).get("sha256") != expected_hash:
        raise RuntimeError("batch size or receipt metadata verification failed")
    report["checks"]["create_and_readback_sha256"] = True
    report["objects"]["batch"] = {
        "name": batch_name, "size_bytes": len(payload), "sha256": expected_hash,
    }

    overwrite_rejected = False
    try:
        batch.upload_blob(b'{"type":"synthetic","conflict":true}\\n', overwrite=False)
    except ResourceExistsError:
        overwrite_rejected = True
    if not overwrite_rejected:
        raise RuntimeError("create-only conflict was not rejected")
    if _read_blob(batch) != payload:
        raise RuntimeError("original batch changed after rejected overwrite")
    report["checks"]["create_only_conflict_rejected"] = True

    # Stage a block but intentionally do not commit a block list. Uncommitted
    # blocks must not appear as a committed blob or as a completed batch.
    interrupted = container.get_blob_client(interrupted_name)
    block_id = base64.b64encode(b"pm033-interrupted-block-0001").decode("ascii")
    interrupted.stage_block(block_id=block_id, data=b'{"type":"synthetic","partial":')
    try:
        interrupted.get_blob_properties()
    except Exception as exc:
        if getattr(exc, "status_code", None) != 404:
            raise
    else:
        raise RuntimeError("uncommitted block unexpectedly appears as a committed blob")
    visible_names = {
        item.name for item in container.list_blobs(name_starts_with=f"{prefix}/")
    }
    if interrupted_name in visible_names:
        raise RuntimeError("uncommitted blob unexpectedly appears in committed listing")
    report["checks"]["uncommitted_block_not_visible"] = True

    # Recovery-copy round trip: restore bytes from the verified committed batch
    # into a separate create-only object, then verify the restored bytes.
    restored = container.get_blob_client(recovery_name)
    restored.upload_blob(readback, overwrite=False, metadata={
        "purpose": "pm033-synthetic-recovery-copy",
        "commit_state": "complete",
        "sha256": expected_hash,
        "recovery_source": batch_name,
    })
    restored_bytes = _read_blob(restored)
    if restored_bytes != payload or _sha256(restored_bytes) != expected_hash:
        raise RuntimeError("recovery-copy restore verification failed")
    report["checks"]["recovery_copy_restore_sha256"] = True
    report["objects"]["recovery_copy"] = {
        "name": recovery_name, "size_bytes": len(restored_bytes),
        "sha256": _sha256(restored_bytes),
    }

    report["checks"]["all_passed"] = all(report["checks"].values())
    report["status"] = "success" if report["checks"]["all_passed"] else "failed"
    return report


def main() -> int:
    try:
        report = run_smoke_test()
    except Exception as exc:  # noqa: BLE001 - emit a concise machine-readable failure
        report = {
            "schema_version": 1,
            "test": "pm033_azure_synthetic_smoke",
            "status": "failed",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "source_data_used": False,
            "production_resources_touched": False,
        }
        print(json.dumps(report, indent=2, sort_keys=True))
        return 1
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
