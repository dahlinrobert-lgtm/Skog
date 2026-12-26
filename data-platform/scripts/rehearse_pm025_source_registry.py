#!/usr/bin/env python3
"""Offline, internal PM-025 documentary projection; never a release decision."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import yaml
from validate_source_registry import ALLOWED_ATTRIBUTION_STATUS, OPERATIONAL_ALLOWED

REGISTRY = Path(__file__).resolve().parents[1] / "config" / "sources.yml"
REGISTRY_COMMIT = "4675168ed48ac8d49fe938fb62e56257b607a356"
REGISTRY_BLOB = "0d9135d808f518a96d06c910eeae01b91a3beabb"
REGISTRY_SHA256 = "f19f9195a1c177ed6ff16b9aa4fbf2ba543f0f96156d6bb86c1ef40072b6e891"
MAX_BYTES = 256 * 1024
SOURCE_KEYS = (
    "skogsstyrelsen.harvest_notifications",
    "skogsstyrelsen.volume.omdrev3",
    "lansstyrelsen.actions_in_water",
    "naturvardsverket.protected_areas",
    "lantmateriet.fastighetsindelning_nedladdning_vector",
    "lantmateriet.fastighetsindelning_direkt",
)


def _mapping(value):
    if type(value) is not dict:
        raise ValueError("Expected registry mapping")
    return value


def _text(value):
    if type(value) is not str or not value.strip() or len(value) > 1024:
        raise ValueError("Expected bounded registry text")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Registry text contains control characters")
    return value


def _day(value):
    value = _text(value)
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected ISO calendar date")
    return value


def _enum(value, allowed):
    value = _text(value)
    if value not in allowed:
        raise ValueError("Unexpected registry status")
    return value


def _url_presence(block, key):
    # Do not expose URL values or treat presence as a verified destination.
    if key not in block:
        return False
    return bool(_text(block[key]))


def _project_registry(root):
    root = _mapping(root)
    if type(root.get("schema_version")) is not int or root["schema_version"] != 2:
        raise ValueError("Unexpected registry schema")
    sources = root.get("sources")
    if type(sources) is not list or len(sources) != 56:
        raise ValueError("Unexpected registry source count")
    indexed = {}
    for entry in sources:
        entry = _mapping(entry)
        key = _text(entry.get("source_id"))
        if key in indexed:
            raise ValueError("Duplicate registry source")
        indexed[key] = entry
    rows = []
    for key in SOURCE_KEYS:
        if key not in indexed:
            raise ValueError("Missing selected registry source")
        entry = indexed[key]
        rights = _mapping(entry.get("rights"))
        provenance = None
        if "provenance" in entry:
            p = _mapping(entry["provenance"])
            status = _enum(p.get("attribution_status"), ALLOWED_ATTRIBUTION_STATUS)
            provenance = {
                "reported_producer": _text(p.get("producer_name")),
                "reported_distributor": _text(p.get("distributor_name")),
                "reported_dataset_description": _text(p.get("dataset_identity")),
                "reported_attribution_status": status,
                "reported_attribution_scope": _text(p.get("attribution_scope")),
                "reported_credit_text": _text(p.get("attribution_text")),
                "attribution_url_recorded": _url_presence(p, "attribution_url"),
                "reviewed_on": _day(p.get("reviewed_on")),
            }
        operations = None
        if "operations" in entry:
            o = _mapping(entry["operations"])
            operations = {
                "reported_customer_display_status": _enum(
                    o.get("customer_display_status"), OPERATIONAL_ALLOWED["customer_display_status"]
                ),
                "registry_operations_verified_on": _day(o.get("last_verified")),
            }
        rows.append({
            "source_key": key,
            "registry_name": _text(entry.get("name")),
            "registry_provider": _text(entry.get("provider")),
            "reported_licence_text": _text(rights.get("licence")),
            "reported_review_status": _text(rights.get("review_status")),
            "reported_commercial_use": _text(rights.get("commercial_use")),
            "reported_rights_attribution": _text(rights.get("attribution")),
            "licence_url_recorded": _url_presence(rights, "licence_url"),
            "rights_evidence_checked_on": _day(rights.get("evidence_checked_on")),
            "provenance": provenance,
            "operations": operations,
            "approved_customer_credit": None,
            "dataset_id": None,
            "source_date": None,
            "latest_attempt_at": None,
            "last_complete_at": None,
            "processing": None,
            "freshness": None,
            "snapshot_evidence_verified": False,
            "customer_display_authorized": False,
            "public_metadata_authorized": False,
        })
    return {
        "mode": "internal_documentary_rehearsal",
        "registry_commit": REGISTRY_COMMIT,
        "registry_blob": REGISTRY_BLOB,
        "registry_sha256": REGISTRY_SHA256,
        "rows": rows,
    }


def project_pinned_registry(raw: bytes) -> dict:
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Invalid registry byte input")
    if hashlib.sha256(raw).hexdigest() != REGISTRY_SHA256:
        raise ValueError("Registry revision changed; reviewed repin required")
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if blob != REGISTRY_BLOB:
        raise ValueError("Registry Git blob mismatch")
    return _project_registry(yaml.safe_load(raw.decode("utf-8")))


def main():
    with REGISTRY.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    # Do not write a materialized registry projection or emit source metadata.
    result = project_pinned_registry(raw)
    print(json.dumps({"mode": result["mode"], "registry_blob": result["registry_blob"],
                      "selected_sources": len(result["rows"]), "customer_authorized": 0}))


if __name__ == "__main__":
    main()
