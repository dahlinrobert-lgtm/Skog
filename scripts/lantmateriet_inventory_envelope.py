"""Canonical, validated metadata envelope for a Lantmäteriet STAC inventory.

This module validates metadata only; it does not fetch or store source packages.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping

_CODE = re.compile(r"^[0-9]{4}$")
_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def validate_inventory_envelope(envelope: Mapping[str, Any], *, verify_digest: bool = True) -> dict[str, Any]:
    """Validate a canonical inventory envelope and return a normalized copy."""
    if not isinstance(envelope, Mapping):
        raise ValueError("inventory envelope must be an object")
    for field in ("source_id", "collection_id", "inventory_run_id", "created_at"):
        value = envelope.get(field)
        if not isinstance(value, str) or not value.strip() or not _TOKEN.fullmatch(value):
            raise ValueError(f"inventory envelope has invalid {field}")
    if type(envelope.get("schema_version")) is not int or envelope["schema_version"] != 1:
        raise ValueError("inventory schema_version must be integer 1")
    items = envelope.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("inventory items must be a non-empty list")
    normalized = []
    codes = []
    asset_keys = set()
    for item in items:
        if not isinstance(item, Mapping):
            raise ValueError("inventory item must be an object")
        code, asset_key, size = item.get("municipality_code"), item.get("asset_key"), item.get("bytes")
        if not isinstance(code, str) or not _CODE.fullmatch(code):
            raise ValueError("inventory item has invalid municipality_code")
        if not isinstance(asset_key, str) or not asset_key.strip() or not _TOKEN.fullmatch(asset_key):
            raise ValueError("inventory item has invalid asset_key")
        if type(size) is not int or size < 0:
            raise ValueError("inventory item bytes must be a non-negative integer")
        digest = item.get("sha256")
        if digest is not None and (not isinstance(digest, str) or not _SHA256.fullmatch(digest)):
            raise ValueError("inventory item sha256 must be lowercase SHA-256")
        if code in codes or asset_key in asset_keys:
            raise ValueError("inventory municipality codes and asset keys must be unique")
        codes.append(code)
        asset_keys.add(asset_key)
        normalized.append({"municipality_code": code, "asset_key": asset_key, "bytes": size, **({"sha256": digest} if digest is not None else {})})
    if codes != sorted(codes):
        raise ValueError("inventory items must be sorted by municipality_code")
    result = {
        "schema_version": 1,
        "source_id": envelope["source_id"],
        "collection_id": envelope["collection_id"],
        "inventory_run_id": envelope["inventory_run_id"],
        "created_at": envelope["created_at"],
        "items": normalized,
    }
    digest = hashlib.sha256(canonical_json(result)).hexdigest()
    supplied = envelope.get("inventory_sha256")
    if verify_digest and supplied != digest:
        raise ValueError("inventory envelope SHA-256 mismatch")
    result["inventory_sha256"] = digest
    return result


def build_inventory_envelope(*, source_id: str, collection_id: str, inventory_run_id: str, created_at: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    """Build an envelope whose digest is computed from its exact canonical content."""
    base = {
        "schema_version": 1,
        "source_id": source_id,
        "collection_id": collection_id,
        "inventory_run_id": inventory_run_id,
        "created_at": created_at,
        "items": items,
    }
    return validate_inventory_envelope(base, verify_digest=False)


def municipality_codes(envelope: Mapping[str, Any]) -> list[str]:
    return [item["municipality_code"] for item in validate_inventory_envelope(envelope)["items"]]
