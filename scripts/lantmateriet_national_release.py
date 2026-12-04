"""Synthetic local model for complete national cadastral releases.

Stores release manifests only; it never stores cadastral payloads. Each release
pins one already-published municipal version for every expected municipality.
This is a reference model, not an Azure/Supabase production adapter.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Sequence

_CODE = re.compile(r"^[0-9]{4}$")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _canonical_json(value: dict[str, Any]) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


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


class NationalReleaseStore:
    """Publish immutable national manifests over approved municipal versions.

    The caller must provide the authoritative expected municipality list from
    the current source inventory. This class deliberately does not hardcode
    that list or assume it will always contain 290 codes.
    """

    def __init__(self, root: str | Path, municipal_store: Any):
        self.root = Path(root)
        self.municipal_store = municipal_store

    def current(self) -> dict[str, Any] | None:
        pointer = self.root / "active.json"
        if not pointer.exists():
            return None
        value = json.loads(pointer.read_text(encoding="utf-8"))
        release_id = value.get("release_id")
        if not isinstance(release_id, str) or not _TOKEN.fullmatch(release_id):
            raise ValueError("active pointer contains invalid release_id")
        manifest_path = self.root / "releases" / release_id / "manifest.json"
        raw = manifest_path.read_bytes()
        digest = hashlib.sha256(raw.rstrip(b"\n")).hexdigest()
        if digest != value.get("manifest_sha256"):
            raise ValueError("active national manifest checksum mismatch")
        manifest = json.loads(raw)
        if manifest.get("release_id") != release_id:
            raise ValueError("active national manifest identity mismatch")
        members = manifest.get("members")
        if not isinstance(members, list):
            raise ValueError("active national manifest has invalid members")
        codes = [item.get("municipality_code") for item in members]
        if codes != sorted(codes) or len(codes) != len(set(codes)):
            raise ValueError("active national manifest municipality set is invalid")
        if manifest.get("expected_municipality_count") != len(members):
            raise ValueError("active national manifest member count mismatch")
        codes_digest = hashlib.sha256(
            _canonical_json({"municipality_codes": codes})
        ).hexdigest()
        if manifest.get("expected_municipality_codes_sha256") != codes_digest:
            raise ValueError("active national manifest municipality-list checksum mismatch")
        if not isinstance(manifest.get("source_inventory_sha256"), str) or not _SHA256.fullmatch(manifest["source_inventory_sha256"]):
            raise ValueError("active national manifest has invalid source inventory SHA-256")
        if manifest.get("status") != "complete":
            raise ValueError("active national manifest is not complete")
        return manifest

    def publish(
        self,
        *,
        release_id: str,
        expected_municipality_codes: Sequence[str],
        source_inventory_sha256: str,
    ) -> dict[str, Any]:
        if not isinstance(release_id, str) or not _TOKEN.fullmatch(release_id):
            raise ValueError("release_id must be a safe path token")
        if not isinstance(source_inventory_sha256, str) or not _SHA256.fullmatch(source_inventory_sha256):
            raise ValueError("source_inventory_sha256 must be a lowercase SHA-256 hex digest")
        if isinstance(expected_municipality_codes, (str, bytes)):
            raise ValueError("expected_municipality_codes must be a sequence of codes")
        codes = list(expected_municipality_codes)
        if not codes:
            raise ValueError("expected municipality set must not be empty")
        if any(not isinstance(code, str) or not _CODE.fullmatch(code) for code in codes):
            raise ValueError("every expected municipality code must be four digits")
        if len(codes) != len(set(codes)):
            raise ValueError("expected municipality codes must be unique")
        codes.sort()

        # Refuse to build on top of a corrupt active national pointer.
        self.current()

        members: list[dict[str, Any]] = []
        for code in codes:
            municipal = self.municipal_store.current(code)
            if municipal is None:
                raise ValueError(f"municipality {code} has no active approved version")
            if municipal.get("municipality_code") != code:
                raise ValueError(f"municipality {code} active manifest identity mismatch")
            if municipal.get("validation_status") != "complete":
                raise ValueError(f"municipality {code} active version is not complete")
            digest = municipal.get("source_sha256")
            if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
                raise ValueError(f"municipality {code} has invalid source SHA-256")
            members.append({
                "municipality_code": code,
                "municipal_version_id": municipal["version_id"],
                "source_sha256": digest,
                "schema_version": municipal["schema_version"],
                "layer_count": municipal["layer_count"],
                "total_layer_rows": municipal["total_layer_rows"],
            })

        manifest = {
            "release_id": release_id,
            "status": "complete",
            "source_inventory_sha256": source_inventory_sha256,
            "expected_municipality_count": len(codes),
            "expected_municipality_codes_sha256": hashlib.sha256(
                _canonical_json({"municipality_codes": codes})
            ).hexdigest(),
            "members": members,
        }
        manifest_bytes = _canonical_json(manifest) + b"\n"
        releases = self.root / "releases"
        releases.mkdir(parents=True, exist_ok=True)
        final_release = releases / release_id

        if final_release.exists():
            existing = (final_release / "manifest.json").read_bytes()
            if existing != manifest_bytes:
                raise ValueError("release_id already exists with different manifest")
        else:
            staging = Path(tempfile.mkdtemp(prefix=f".{release_id}.", dir=releases))
            try:
                manifest_path = staging / "manifest.json"
                with manifest_path.open("wb") as stream:
                    stream.write(manifest_bytes)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.rename(staging, final_release)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)

        pointer = {
            "release_id": release_id,
            "manifest_sha256": hashlib.sha256(manifest_bytes.rstrip(b"\n")).hexdigest(),
        }
        # The national active pointer is the release commit boundary.
        _atomic_json(self.root / "active.json", pointer)
        return manifest
