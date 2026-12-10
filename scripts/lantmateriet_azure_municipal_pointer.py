"""Azure-backed active pointer for validated municipal Lantmäteriet packages.

The package and delivery manifest are immutable. Only the small active pointer
is mutable, using Azure ETag compare-and-swap to prevent lost updates. No list,
delete, or package overwrite operation is used.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from azure.core import MatchConditions
from azure.storage.blob import ContentSettings

_CODE = re.compile(r"^[0-9]{4}$")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _canonical_json(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _read_blob(blob: Any) -> bytes:
    return blob.download_blob().readall()


def _verify_blob(blob: Any, expected_sha256: str, expected_bytes: int) -> bytes:
    props = blob.get_blob_properties()
    metadata = {str(k).lower(): str(v) for k, v in (getattr(props, "metadata", None) or {}).items()}
    if metadata.get("sha256") != expected_sha256 or metadata.get("bytes") != str(expected_bytes):
        raise RuntimeError("Azure blob metadata does not match expected content")
    raw = _read_blob(blob)
    if len(raw) != expected_bytes or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise RuntimeError("Azure blob readback checksum mismatch")
    return raw


def _validate_delivery(container_client: Any, *, municipality_code: str, delivery_id: str):
    if not _CODE.fullmatch(municipality_code):
        raise ValueError("municipality_code must be a four-digit code")
    if not _TOKEN.fullmatch(delivery_id):
        raise ValueError("delivery_id must be a safe token")
    manifest_blob = container_client.get_blob_client(f"deliveries/{delivery_id}/manifest.json")
    props = manifest_blob.get_blob_properties()
    metadata = {str(k).lower(): str(v) for k, v in (getattr(props, "metadata", None) or {}).items()}
    digest, size_text = metadata.get("sha256"), metadata.get("bytes")
    if not isinstance(digest, str) or not _SHA256.fullmatch(digest) or not size_text or not size_text.isdigit():
        raise RuntimeError("Delivery manifest lacks valid integrity metadata")
    raw = _verify_blob(manifest_blob, digest, int(size_text))
    manifest = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(manifest, dict) or manifest.get("delivery_id") != delivery_id:
        raise RuntimeError("Delivery manifest identity mismatch")
    if manifest.get("status") != "complete" or manifest.get("complete") is not True:
        raise RuntimeError("Only complete deliveries may become active")
    packages = manifest.get("packages")
    if not isinstance(packages, list):
        raise RuntimeError("Delivery manifest package inventory is invalid")
    matches = [item for item in packages if isinstance(item, dict) and item.get("file") in
               (f"packages/{municipality_code}.zip", f"{municipality_code}.zip")]
    if len(matches) != 1:
        raise RuntimeError("Delivery must contain exactly one package for the municipality")
    package = matches[0]
    package_sha, package_bytes = package.get("sha256"), package.get("bytes")
    if not isinstance(package_sha, str) or not _SHA256.fullmatch(package_sha):
        raise RuntimeError("Municipal package SHA-256 is invalid")
    if type(package_bytes) is not int or package_bytes < 0:
        raise RuntimeError("Municipal package byte count is invalid")
    package_blob_name = f"deliveries/{delivery_id}/{package['file']}"
    _verify_blob(container_client.get_blob_client(package_blob_name), package_sha, package_bytes)
    return manifest, hashlib.sha256(raw).hexdigest(), package_blob_name, package


def publish_active_municipal_version(container_client: Any, *, municipality_code: str, delivery_id: str) -> dict[str, Any]:
    """Activate a verified municipality package with ETag compare-and-swap."""
    manifest, manifest_sha, package_blob_name, package = _validate_delivery(
        container_client, municipality_code=municipality_code, delivery_id=delivery_id)
    pointer = {
        "municipality_code": municipality_code,
        "delivery_id": delivery_id,
        "delivery_manifest_blob": f"deliveries/{delivery_id}/manifest.json",
        "delivery_manifest_sha256": manifest_sha,
        "package_blob": package_blob_name,
        "package_sha256": package["sha256"],
        "package_bytes": package["bytes"],
        "status": "active",
    }
    pointer_bytes = _canonical_json(pointer)
    pointer_sha = hashlib.sha256(pointer_bytes).hexdigest()
    blob_name = f"municipalities/{municipality_code}/active.json"
    pointer_blob = container_client.get_blob_client(blob_name)
    metadata = {"object_type": "active_municipal_pointer", "municipality_code": municipality_code,
                "sha256": pointer_sha, "bytes": str(len(pointer_bytes))}
    try:
        pointer_blob.upload_blob(pointer_bytes, overwrite=False, metadata=metadata,
            content_settings=ContentSettings(content_type="application/json"))
    except Exception as error:
        if getattr(error, "status_code", None) not in (409, 412) and error.__class__.__name__ not in {
            "ResourceExistsError", "ResourceModifiedError"}:
            raise
        current_props = pointer_blob.get_blob_properties()
        current_raw = _read_blob(pointer_blob)
        current_digest = hashlib.sha256(current_raw).hexdigest()
        current_metadata = {str(k).lower(): str(v) for k, v in (getattr(current_props, "metadata", None) or {}).items()}
        if current_metadata.get("sha256") != current_digest or current_metadata.get("bytes") != str(len(current_raw)):
            raise RuntimeError("Existing active pointer failed integrity validation")
        try:
            pointer_blob.upload_blob(pointer_bytes, overwrite=True, metadata=metadata,
                content_settings=ContentSettings(content_type="application/json"),
                etag=current_props.etag, match_condition=MatchConditions.IfNotModified)
        except Exception as update_error:
            if getattr(update_error, "status_code", None) in (409, 412) or update_error.__class__.__name__ in {
                "ResourceExistsError", "ResourceModifiedError"}:
                raise RuntimeError("Active pointer changed concurrently; refusing lost update") from update_error
            raise
    readback = _read_blob(pointer_blob)
    readback_props = pointer_blob.get_blob_properties()
    readback_metadata = {str(k).lower(): str(v) for k, v in (getattr(readback_props, "metadata", None) or {}).items()}
    if readback != pointer_bytes or readback_metadata.get("sha256") != pointer_sha:
        raise RuntimeError("Active pointer readback verification failed")
    return pointer
