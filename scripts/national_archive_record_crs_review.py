"""Offline review gate for the 2026-12-02 historical archive only.

Reviewed artifacts support the requested CRS but predate the snapshot. A
trusted independent review of contemporaneous/interval-covering evidence is
required before a pin *candidate* is constructed. This is not authentication,
a run authorization, a topology result or a customer-rights decision.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime

VERSION = "national-historical-crs-review-v1"
SNAPSHOT = "20261202T180727Z"
CAPTURED = "2026-12-02T18:07:27.261546Z"
STATE_SHA = "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325"
EXPORT_SHA = "b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2"
PRODUCER = "31390905d01382e312617d69bf9fabe43e07b5af"
LAYER = ("https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
         "Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0")
COUNT = 133809
PINS = (
    (5315, "ab7d58595affaa01f3b03e4a76bf2da0832bf52956b7e4fefda48b9c3b50d0f2"),
    (2264, "bac4b9375b372b8a97f8846ea60d18d1531663b5dd651d019cc5e6435f604a09"),
    (2476, "ad0e6271a7d1f7eeb1bb8d3511a83700b33fa3bb598ff39065d302d8bf13c015"),
)
FIELDS = {"kind", "source_snapshot_id", "state_sha256", "export_sha256",
          "layer_url", "valid_from_utc", "valid_through_utc", "producer_revision",
          "service_version", "coordinate_reference", "axis_order", "encoding",
          "query_out_sr", "actual_coordinate_semantics_confirmed", "evidence_sha256"}


def _require(test, reason):
    if not test:
        raise ValueError(reason)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _pinned(raw, pin):
    _require(type(raw) is bytes and len(raw) == pin[0] and _sha(raw) == pin[1],
             "historical_evidence_bytes_mismatch")
    return json.loads(raw)


def assess_reviewed_artifacts(metadata_bytes, batch_bytes, receipt_bytes):
    """Return a HOLD finding; never mint a CRS pin from nearby observations."""
    meta, batch, receipt = [_pinned(raw, pin) for raw, pin in
                            zip((metadata_bytes, batch_bytes, receipt_bytes), PINS)]
    _require(meta["layer_url"] == batch["layer_url"] == LAYER and
             meta["service_metadata"]["currentVersion"] == batch["metadata"]["currentVersion"] == 11.1
             and meta["status"] == batch["status"] == "complete", "metadata_scope_mismatch")
    _require(meta["checked_at"] == "2026-11-28T22:38:04.056Z" and
             batch["checked_at_utc"] == "2026-11-28T22:47:23.647183+00:00",
             "metadata_time_mismatch")
    _require(batch["method"]["first_pass_sha256"] == batch["method"]["second_pass_sha256"]
             and all(v is True for v in batch["checks"].values()), "batch_evidence_mismatch")
    r = receipt["assessment"]["receipt"]
    _require(receipt["snapshot"] == SNAPSHOT and r["source_captured_at_utc"] == CAPTURED
             and r["state_sha256"] == STATE_SHA and r["input_sha256"] == EXPORT_SHA
             and r["record_count"] == COUNT and r["topology"] is None
             and receipt["disposition"] == r["disposition"] == "hold", "receipt_scope_mismatch")
    return {"version": VERSION, "snapshot": SNAPSHOT, "disposition": "hold",
            "earlier_service_version": "11.1", "same_day_service_version": None,
            "actual_axis_order": "not_assessed",
            "source_confirmation_required": True, "crs_pin_candidate": None}


def _utc(value):
    _require(isinstance(value, str) and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z", value),
        "review_time_invalid")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def candidate_from_trusted_review(metadata_bytes, batch_bytes, receipt_bytes,
                                  *, reviewed_claim, independent_evidence_bytes):
    """Construct a candidate only after an independently trusted human review.

    The caller must establish the evidence's source, authenticity, historical
    coverage and actual coordinate semantics outside this pure function.
    SHA matching only binds the claim to bytes; it does not authenticate them.
    Even a candidate remains HOLD, cannot dispatch and is not an active pin.
    """
    base = assess_reviewed_artifacts(metadata_bytes, batch_bytes, receipt_bytes)
    c = reviewed_claim
    _require(type(c) is dict and set(c) == FIELDS, "review_fields_invalid")
    _require(type(independent_evidence_bytes) is bytes and
             0 < len(independent_evidence_bytes) <= 65536 and
             _sha(independent_evidence_bytes) == c["evidence_sha256"] and
             c["evidence_sha256"] not in {p[1] for p in PINS}, "independent_evidence_mismatch")
    _require(c["kind"] in ("source_owner_confirmation", "reviewed_historical_capture") and
             c["source_snapshot_id"] == SNAPSHOT and c["state_sha256"] == STATE_SHA and
             c["export_sha256"] == EXPORT_SHA and c["layer_url"] == LAYER and
             c["producer_revision"] == PRODUCER, "review_scope_mismatch")
    _require(_utc(c["valid_from_utc"]) <= _utc(CAPTURED) <= _utc(c["valid_through_utc"]),
             "review_does_not_cover_snapshot")
    v = c["service_version"]
    _require(isinstance(v, str) and re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}(\.[0-9]{1,3})?", v)
             and tuple(map(int, v.split(".")[:2])) >= (10, 8), "review_service_version_invalid")
    _require(c["coordinate_reference"] == "OGC:CRS84" and
             c["axis_order"] == "longitude_latitude" and c["encoding"] == "geojson" and
             type(c["query_out_sr"]) is int and c["query_out_sr"] == 4326 and
             c["actual_coordinate_semantics_confirmed"] is True, "review_semantics_invalid")
    # Bind the reviewed claim as well as independent bytes (via its SHA).
    digest = _sha(json.dumps(c, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode())
    pin = {"source_snapshot_id": SNAPSHOT, "source_captured_at_utc": CAPTURED,
           "state_sha256": STATE_SHA, "record_count": COUNT, "producer_revision": PRODUCER,
           "evidence_sha256": digest, "coordinate_reference": "OGC:CRS84",
           "axis_order": "longitude_latitude", "encoding": "geojson", "query_out_sr": 4326}
    return {**base, "review_service_version": v, "source_confirmation_required": False,
            "crs_pin_candidate": pin, "manual_acceptance_required": True}
