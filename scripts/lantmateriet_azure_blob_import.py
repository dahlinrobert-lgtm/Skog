"""Create-only Azure Blob adapter for verified Lantmäteriet delivery packages.

No Azure connection is created here. Callers inject a container client, allowing
all safety behavior to be tested with synthetic data before provisioning Azure.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO

CHUNK_SIZE = 1024 * 1024
TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _safe_relative(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"Unsafe relative package path: {value!r}")
    path = PurePosixPath(value)
    raw_parts = value.split("/")
    if (
        path.is_absolute()
        or "\\" in value
        or path.as_posix() != value
        or any(part in ("", ".", "..") for part in raw_parts)
        or any(":" in part or any(ord(char) < 32 for char in part) for part in raw_parts)
    ):
        raise ValueError(f"Unsafe relative package path: {value!r}")
    return value


def _resolve_package_path(root: Path, relative: str) -> Path:
    """Resolve a manifest path while rejecting symlinks and root escapes."""
    path = root.joinpath(*PurePosixPath(relative).parts)
    current = root
    for part in PurePosixPath(relative).parts:
        current = current / part
        if current.is_symlink():
            raise RuntimeError(f"Symlinks are not allowed in delivery packages: {relative}")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root):
        raise RuntimeError(f"Package path escapes delivery directory: {relative}")
    if not resolved.is_file():
        raise RuntimeError(f"Manifest-listed package is not a regular file: {relative}")
    return resolved


def _hash_stream(stream: Any) -> tuple[str, int]:
    """Hash a file-like stream or Azure StorageStreamDownloader incrementally."""
    digest = hashlib.sha256()
    size = 0
    read = getattr(stream, "read", None)
    if callable(read):
        for chunk in iter(lambda: read(CHUNK_SIZE), b""):
            digest.update(chunk)
            size += len(chunk)
    else:
        chunks = getattr(stream, "chunks", None)
        if not callable(chunks):
            raise TypeError("Blob download stream must expose read() or chunks()")
        for chunk in chunks():
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def hash_file(path: Path) -> tuple[str, int]:
    with path.open("rb") as stream:
        return _hash_stream(stream)


def _is_already_exists(error: Exception) -> bool:
    status = getattr(error, "status_code", None)
    if status in (409, 412):
        return True
    return error.__class__.__name__ in {"ResourceExistsError", "ResourceModifiedError"}


def _verify_existing(blob: Any, expected_sha256: str, expected_bytes: int) -> None:
    props = blob.get_blob_properties()
    metadata = {str(k).lower(): str(v) for k, v in (getattr(props, "metadata", None) or {}).items()}
    if metadata.get("sha256") != expected_sha256 or metadata.get("bytes") != str(expected_bytes):
        raise RuntimeError("Existing blob metadata conflicts with the expected source; refusing overwrite")
    digest, size = _hash_stream(blob.download_blob())
    if digest != expected_sha256 or size != expected_bytes:
        raise RuntimeError("Existing blob content differs from source; refusing overwrite")


def _content_settings(content_type: str) -> Any:
    """Build Azure SDK content settings, with a lightweight fake-client fallback."""
    try:
        from azure.storage.blob import ContentSettings
    except ImportError:
        return {"content_type": content_type}
    return ContentSettings(content_type=content_type)


def upload_file_create_only(
    container_client: Any,
    *,
    local_path: Path,
    blob_name: str,
    metadata: dict[str, str],
    content_type: str = "application/octet-stream",
) -> bool:
    """Upload a file with If-None-Match semantics; return True if newly created.

    Existing identical objects are accepted as idempotent retries. Any mismatch
    is a hard conflict. This function never retries with overwrite=True.
    """
    source = local_path.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    _safe_relative(blob_name)
    expected_sha, expected_bytes = hash_file(source)
    blob = container_client.get_blob_client(blob_name)
    safe_metadata = {str(k).lower(): str(v) for k, v in metadata.items()}
    safe_metadata.update({"sha256": expected_sha, "bytes": str(expected_bytes)})
    try:
        with source.open("rb") as stream:
            blob.upload_blob(
                stream,
                overwrite=False,
                metadata=safe_metadata,
                content_settings=_content_settings(content_type),
            )
        # Verify the newly created remote object before reporting success.
        # Azure Blob Storage is strongly consistent; readback failure must stop
        # publication, leaving only an unreferenced object for an idempotent retry.
        _verify_existing(blob, expected_sha, expected_bytes)
        return True
    except Exception as error:
        if not _is_already_exists(error):
            raise
        _verify_existing(blob, expected_sha, expected_bytes)
        return False


def publish_delivery(
    container_client: Any,
    *,
    delivery_dir: Path,
    delivery_id: str,
) -> dict[str, Any]:
    """Archive a complete local delivery; upload its manifest last.

    Expected manifest shape:
      {"status":"complete","complete":true,"delivery_id":"...",
       "packages":[{"file":"packages/2580.zip","bytes":N,"sha256":"..."}]}
    The delivery manifest is uploaded only after every package is uploaded and
    read-back verified. A partial upload leaves unreferenced immutable objects;
    it never changes a previously published manifest.
    """
    if not TOKEN.fullmatch(delivery_id):
        raise ValueError("delivery_id must be a safe token")
    root = delivery_dir.resolve()
    manifest_path = root / "manifest.json"
    if not root.is_dir() or manifest_path.is_symlink() or not manifest_path.is_file():
        raise RuntimeError("Delivery directory and a regular manifest.json are required")
    raw_manifest = manifest_path.read_bytes()
    manifest = json.loads(raw_manifest.decode("utf-8-sig"))
    if not isinstance(manifest, dict) or manifest.get("status") != "complete" or manifest.get("complete") is not True:
        raise RuntimeError("Refusing to archive a delivery that is not explicitly complete")
    if manifest.get("delivery_id") != delivery_id:
        raise RuntimeError("Delivery ID does not match manifest")
    packages = manifest.get("packages")
    if not isinstance(packages, list) or not packages:
        raise RuntimeError("Manifest package inventory is empty or missing")

    inventory: dict[str, Path] = {}
    for item in packages:
        if not isinstance(item, dict):
            raise RuntimeError("Invalid package inventory entry")
        relative_value = item.get("file")
        relative = _safe_relative(relative_value)
        if relative == "manifest.json" or relative in inventory:
            raise RuntimeError(f"Duplicate or reserved package path: {relative}")
        expected_bytes = item.get("bytes")
        expected_sha = item.get("sha256")
        if (
            not isinstance(expected_bytes, int)
            or isinstance(expected_bytes, bool)
            or expected_bytes < 0
            or not isinstance(expected_sha, str)
            or not SHA256.fullmatch(expected_sha)
        ):
            raise RuntimeError(f"Invalid size or SHA-256 for {relative}")
        try:
            path = _resolve_package_path(root, relative)
        except FileNotFoundError as error:
            raise RuntimeError(f"Manifest-listed package is missing: {relative}") from error
        actual_sha, actual_bytes = hash_file(path)
        if actual_sha != expected_sha or actual_bytes != expected_bytes:
            raise RuntimeError(f"Local package integrity mismatch: {relative}")
        inventory[relative] = path

    actual_files: set[str] = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise RuntimeError(f"Symlinks are not allowed in delivery directory: {path.relative_to(root)}")
        if path.is_file() and path != manifest_path:
            actual_files.add(path.relative_to(root).as_posix())
    if actual_files != set(inventory):
        raise RuntimeError("Local delivery file inventory differs from manifest")

    prefix = f"deliveries/{delivery_id}"
    uploaded = 0
    for relative, path in sorted(inventory.items()):
        created = upload_file_create_only(
            container_client,
            local_path=path,
            blob_name=f"{prefix}/{relative}",
            metadata={"source_id": "lantmateriet.fastighetsindelning", "delivery_id": delivery_id, "object_type": "source_package"},
            content_type="application/zip",
        )
        uploaded += int(created)

    manifest_sha = hashlib.sha256(raw_manifest).hexdigest()
    manifest_blob = container_client.get_blob_client(f"{prefix}/manifest.json")
    try:
        manifest_blob.upload_blob(
            raw_manifest,
            overwrite=False,
            metadata={
                "source_id": "lantmateriet.fastighetsindelning",
                "delivery_id": delivery_id,
                "object_type": "delivery_manifest",
                "sha256": manifest_sha,
                "bytes": str(len(raw_manifest)),
            },
            content_settings=_content_settings("application/json"),
        )
        manifest_created = True
        _verify_existing(manifest_blob, manifest_sha, len(raw_manifest))
    except Exception as error:
        if not _is_already_exists(error):
            raise
        _verify_existing(manifest_blob, manifest_sha, len(raw_manifest))
        manifest_created = False

    return {
        "delivery_id": delivery_id,
        "package_count": len(inventory),
        "newly_uploaded_packages": uploaded,
        "manifest_created": manifest_created,
        "manifest_sha256": manifest_sha,
        "status": "published",
    }
