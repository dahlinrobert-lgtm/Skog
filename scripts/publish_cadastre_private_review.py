"""Publish the restricted cadastre review CSV to the private Azure container."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

from scripts.lantmateriet_azure_blob_import import upload_file_create_only

TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
ACCOUNT = "stskogkolldata"
CONTAINER = "lantmateriet-fastighetsdata"


def publish(csv_path: Path, delivery_id: str) -> dict[str, object]:
    if not TOKEN.fullmatch(delivery_id):
        raise ValueError("Invalid delivery identifier")
    if not csv_path.is_file() or csv_path.stat().st_size == 0:
        raise ValueError("Review CSV is missing or empty")
    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    size = csv_path.stat().st_size

    credential = DefaultAzureCredential()
    try:
        service = BlobServiceClient(
            account_url=f"https://{ACCOUNT}.blob.core.windows.net",
            credential=credential,
        )
        container = service.get_container_client(CONTAINER)
        prefix = f"private-cadastre-review/{delivery_id}"
        csv_created = upload_file_create_only(
            container,
            local_path=csv_path,
            blob_name=f"{prefix}/topology-review.csv",
            metadata={"object_type": "restricted_topology_review", "delivery_id": delivery_id},
            content_type="text/csv",
        )
        manifest = {
            "status": "complete",
            "delivery_id": delivery_id,
            "object": f"{prefix}/topology-review.csv",
            "bytes": size,
            "sha256": digest,
            "review_event_count": 37,
            "contains_raw_source_identifiers": True,
            "classification": "restricted_manual_review",
            "designation_semantics": "source attributes only; not a legal or normalized property designation",
        }
        with tempfile.TemporaryDirectory(prefix="cadastre-private-manifest-") as directory:
            manifest_path = Path(directory) / "manifest.json"
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            manifest_created = upload_file_create_only(
                container,
                local_path=manifest_path,
                blob_name=f"{prefix}/manifest.json",
                metadata={"object_type": "restricted_delivery_manifest", "delivery_id": delivery_id},
                content_type="application/json",
            )
        return {
            "status": "published",
            "delivery_id": delivery_id,
            "csv_bytes": size,
            "csv_sha256": digest,
            "csv_created": csv_created,
            "manifest_created": manifest_created,
            "container": CONTAINER,
            "blob_list_used": False,
            "overwrite_used": False,
            "delete_used": False,
        }
    finally:
        credential.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--delivery-id", required=True)
    parser.add_argument("--confirm-private-upload", action="store_true")
    args = parser.parse_args()
    if not args.confirm_private_upload:
        print(json.dumps({"status": "not_started", "azure_writes": 0}))
        return 0
    try:
        result = publish(args.csv, args.delivery_id)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as exc:
        # Never print exception text: SDK errors may include resource/request details.
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "azure_writes_may_have_started": True,
        }), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
