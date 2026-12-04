"""Synthetic, filesystem-local publication model for municipal cadastral versions.

This module stores only manifests/metadata, never cadastral payloads. It is a
reference model for failure-safe publication tests, not a production importer.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

_CODE = re.compile(r"^[0-9]{4}$")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _canonical_json(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_canonical_json(value) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class MunicipalPublicationStore:
    """Publish one municipality at a time; the active pointer is replaced last."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _municipality_root(self, municipality_code: str) -> Path:
        if not _CODE.fullmatch(municipality_code):
            raise ValueError("municipality_code must be a four-digit code")
        return self.root / municipality_code

    def current(self, municipality_code: str) -> dict[str, Any] | None:
        municipality_root = self._municipality_root(municipality_code)
        pointer = municipality_root / "active.json"
        if not pointer.exists():
            return None
        value = json.loads(pointer.read_text(encoding="utf-8"))
        version_id = value.get("version_id")
        if not isinstance(version_id, str) or not _TOKEN.fullmatch(version_id):
            raise ValueError("active pointer contains invalid version_id")
        manifest_path = municipality_root / "versions" / version_id / "manifest.json"
        raw = manifest_path.read_bytes()
        if hashlib.sha256(raw.rstrip(b"\n")).hexdigest() != value.get("manifest_sha256"):
            raise ValueError("active manifest checksum mismatch")
        manifest = json.loads(raw)
        if manifest.get("version_id") != version_id or manifest.get("municipality_code") != municipality_code:
            raise ValueError("active manifest identity mismatch")
        return manifest

    def publish(
        self,
        *,
        municipality_code: str,
        version_id: str,
        run_id: str,
        source_sha256: str,
        schema_version: int,
        layer_count: int,
        total_layer_rows: int,
        validation_status: str,
    ) -> dict[str, Any]:
        municipality_root = self._municipality_root(municipality_code)
        if not _TOKEN.fullmatch(version_id) or not _TOKEN.fullmatch(run_id):
            raise ValueError("version_id and run_id must be safe path tokens")
        if not _SHA256.fullmatch(source_sha256):
            raise ValueError("source_sha256 must be a lowercase SHA-256 hex digest")
        if validation_status != "complete":
            raise ValueError("only complete validation results may be published")
        if not isinstance(schema_version, int) or schema_version < 1:
            raise ValueError("schema_version must be a positive integer")
        if not isinstance(layer_count, int) or layer_count < 1:
            raise ValueError("layer_count must be positive")
        if not isinstance(total_layer_rows, int) or total_layer_rows < 0:
            raise ValueError("total_layer_rows must be non-negative")

        # Refuse to build on a corrupt/unknown active pointer.
        self.current(municipality_code)

        versions = municipality_root / "versions"
        versions.mkdir(parents=True, exist_ok=True)
        final_version = versions / version_id
        manifest = {
            "municipality_code": municipality_code,
            "version_id": version_id,
            "run_id": run_id,
            "source_sha256": source_sha256,
            "schema_version": schema_version,
            "layer_count": layer_count,
            "total_layer_rows": total_layer_rows,
            "validation_status": validation_status,
            "payload_stored": False,
        }
        manifest_bytes = _canonical_json(manifest) + b"\n"

        if final_version.exists():
            existing = (final_version / "manifest.json").read_bytes()
            if existing != manifest_bytes:
                raise ValueError("version_id already exists with different manifest")
        else:
            staging = Path(tempfile.mkdtemp(prefix=f".{version_id}.", dir=versions))
            try:
                manifest_path = staging / "manifest.json"
                with manifest_path.open("wb") as stream:
                    stream.write(manifest_bytes)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.rename(staging, final_version)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)

        pointer = {
            "municipality_code": municipality_code,
            "version_id": version_id,
            "manifest_sha256": hashlib.sha256(manifest_bytes.rstrip(b"\n")).hexdigest(),
        }
        # This atomic pointer replacement is the commit boundary and final
        # fallible operation. The immutable version is already verified above.
        _atomic_json(municipality_root / "active.json", pointer)
        return manifest
