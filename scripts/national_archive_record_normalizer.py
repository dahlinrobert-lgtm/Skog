"""Offline-only record-normalization candidate for the existing national restore.

Consumes a JSON-decoded restored state and its trusted restore_state report;
does not restore, fetch, publish, persist, grant rights, or emit events.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from scripts.monitor_national import BASE_URL, canonical_hash, feature_id

IDENTITY_VERSION = "national-objectid-strict-v1"
CONTENT_VERSION = "national-full-feature-python-canonical-v1"


def _oid(value: Any) -> str:
    if type(value) is int and value > 0:
        return str(value)
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]*", value):
        return value
    raise ValueError("invalid_object_identity")


def _hash(value: Any) -> str:
    # Input is JSON-decoded data; reject non-finite numbers before using the
    # existing producer's canonical hash (which otherwise permits NaN).
    json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return canonical_hash(value)


def validate_restored_state(state: dict, report: dict) -> list:
    """Validate trusted restore metadata and hash; return the input feature list."""
    if not isinstance(state, dict) or not isinstance(report, dict):
        raise ValueError("restore_input_missing")
    count = report.get("record_count")
    captured = report.get("source_captured_at_utc")
    snapshot = report.get("source_snapshot_id")
    if (report.get("status") != "complete" or report.get("read_only") is not True
            or report.get("source_archive_modified") is not False
            or report.get("customer_publication") is not False
            or type(report.get("azure_writes")) is not int or report["azure_writes"] != 0
            or type(report.get("network_requests")) is not int or report["network_requests"] != 0
            or type(count) is not int or count <= 0
            or not isinstance(captured, str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z", captured)
            or not isinstance(snapshot, str)
            or report.get("source_archive_path") != f"data/national/snapshots/{snapshot}.json.gz"):
        raise ValueError("restore_report_invalid")
    if datetime.fromisoformat(captured.replace("Z", "+00:00")).strftime("%Y%m%dT%H%M%SZ") != snapshot:
        raise ValueError("snapshot_identity_mismatch")
    cuts = state.get("cutting_notifications")
    if (state.get("checked_at") != captured or state.get("source") != BASE_URL
            or not isinstance(cuts, dict) or cuts.get("url") != BASE_URL
            or cuts.get("status") != "ok"
            or cuts.get("query_scope") != {"where": "1=1", "coverage": "entire source layer; no spatial filter"}
            or type(cuts.get("count")) is not int or cuts["count"] != count
            or not isinstance(cuts.get("features"), list) or len(cuts["features"]) != count):
        raise ValueError("restored_state_scope_or_count_mismatch")
    if _hash(state) != report.get("canonical_sha256"):
        raise ValueError("restored_state_hash_mismatch")

    return cuts["features"]


def normalize_restored_records(state: dict, report: dict) -> list[dict]:
    """Return all internal ID/hash records, or raise without partial results.

    Matching a trusted restore report proves consistency, not authenticity.
    Does not certify geometry topology or cross-snapshot ID stability.
    """
    features = validate_restored_state(state, report)
    result = []
    seen = set()
    for feature in features:
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError("unsupported_feature_shape")
        props = feature.get("properties")
        geometry = feature.get("geometry")
        if (not isinstance(props, dict) or not isinstance(geometry, dict)
                or geometry.get("type") not in ("Polygon", "MultiPolygon")
                or not isinstance(geometry.get("coordinates"), list) or not geometry["coordinates"]):
            raise ValueError("unsupported_feature_shape")
        candidates = []
        if "id" in feature:
            candidates.append(_oid(feature["id"]))
        if "OBJECTID" in props:
            candidates.append(_oid(props["OBJECTID"]))
        # Do not silently fall back to Beteckn or prefer one conflicting ID.
        if not candidates or len(set(candidates)) != 1 or feature_id(feature) != candidates[0]:
            raise ValueError("ambiguous_object_identity")
        source_id = candidates[0]
        if source_id in seen:
            raise ValueError("duplicate_object_identity")
        seen.add(source_id)
        result.append({
            "source_id": source_id,
            "content_hash": _hash(feature),
            # Raw attributes (including Avvdatum/Inkomdatum) have no reviewed
            # customer-event/publication-time mapping in this candidate.
            "source_event_at": None,
            "source_published_at": None,
        })
    return sorted(result, key=lambda row: row["source_id"])


def normalize_restored_receipt(state: dict, report: dict) -> dict:
    """Bind the normalized rows to the same audited state, with no rights grant.

    This is a consistency receipt from a trusted local caller, not a signature.
    Because rows contain only ASCII IDs/hashes and null times, the producer's
    sorted compact JSON encoding can be reproduced exactly by the Node consumer.
    """
    records = normalize_restored_records(state, report)
    return {
        "receipt_version": "national-normalization-receipt-v1",
        "source_snapshot_id": report["source_snapshot_id"],
        "source_captured_at_utc": report["source_captured_at_utc"],
        "state_sha256": report["canonical_sha256"],
        "record_count": len(records),
        "identity_version": IDENTITY_VERSION,
        "content_version": CONTENT_VERSION,
        "records_sha256": canonical_hash(records),
        "records": records,
    }
