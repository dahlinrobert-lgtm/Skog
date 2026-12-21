"""Inert evidence matrix for projected private inventory transport.

Caller-supplied metadata and bytes only. No path, URL, connector, clock, or I/O.
Never authorizes transport, file reads, publication, or pilot execution.
"""
import hashlib
import re

from scripts.inventory_status_handoff import MAX_BYTES, consume_status

META_FIELDS = frozenset(("drive_id", "item_id", "filename", "version_id",
                         "entity_tag", "content_tag", "size"))
TEXT_FIELDS = META_FIELDS - {"size"}
IDENTITY_FIELDS = ("drive_id", "item_id", "filename")
SOURCE_KINDS = ("same_transport", "owner_attachment")


def _metadata(value):
    # Treat provider tags as opaque exact strings; no quote stripping,
    # whitespace normalization, suffix parsing, or case folding.
    return (type(value) is dict and len(value) == len(META_FIELDS)
            and all(type(k) is str for k in value)
            and value.keys() == META_FIELDS
            and all(type(value[k]) is str and 1 <= len(value[k]) <= 512
                    and all(0x20 <= ord(c) <= 0x7e for c in value[k])
                    and value[k].strip() == value[k] for k in TEXT_FIELDS)
            and type(value["size"]) is int and 1 <= value["size"] <= MAX_BYTES)


def _result(reason, classification="unverified", byte_match=False,
            entity_tag_match=None):
    return dict(schema_version="inventory-transport-evidence-candidate-1",
                decision="HOLD", classification=classification, reason=reason,
                byte_identity_verified=byte_match,
                entity_tag_match=entity_tag_match,
                transport_verified=False, metadata_change_proven=False,
                physical_residency_verified=False, file_read_authorized=False,
                pilot_authorized=False, publication_authorized=False)


def assess_transport(expected, observed, expected_sha256, payload, now_utc,
                     *, source_kind, private_scope_confirmed):
    """Classify a proposed evidence set, not authenticate it.

    'same_transport' is a caller claim (the bytes must be associated with the
    exact observed item by the caller); 'owner_attachment' is a separate route.
    The hash must have been retained independently before the attempted read.
    No successful classification lifts HOLD, even for matching metadata/bytes.
    """
    if type(source_kind) is not str or source_kind not in SOURCE_KINDS:
        return _result("invalid_source_kind")
    if private_scope_confirmed is not True:
        return _result("private_scope_unconfirmed")
    if not _metadata(expected) or not _metadata(observed):
        return _result("invalid_or_missing_metadata")
    if type(expected_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        return _result("invalid_expected_digest")
    if any(expected[k] != observed[k] for k in IDENTITY_FIELDS):
        return _result("identity_mismatch")
    if expected["version_id"] != observed["version_id"]:
        return _result("version_mismatch")
    if expected["content_tag"] != observed["content_tag"]:
        return _result("content_tag_mismatch")
    tag_match = expected["entity_tag"] == observed["entity_tag"]
    if expected["size"] != observed["size"]:
        return _result("metadata_size_mismatch", entity_tag_match=tag_match)
    if payload is None:
        return _result("raw_bytes_unavailable", entity_tag_match=tag_match)
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_BYTES:
        return _result("invalid_raw_bytes", entity_tag_match=tag_match)
    if len(payload) != expected["size"]:
        return _result("byte_size_mismatch", entity_tag_match=tag_match)
    if hashlib.sha256(payload).hexdigest() != expected_sha256:
        return _result("digest_mismatch", entity_tag_match=tag_match)
    if type(now_utc) is not str or not 20 <= len(now_utc) <= 28:
        return _result("freshness_unverified", byte_match=True, entity_tag_match=tag_match)
    view = consume_status(payload, now_utc)
    if view["reason"] in ("handoff_invalid_reference_time", "handoff_future_report",
                          "handoff_stale_report"):
        return _result("freshness_unverified", byte_match=True, entity_tag_match=tag_match)
    # Producer-reported unknown is a valid wire shape, not fresh inventory.
    # Only the inert adapter-disabled canary is admitted as an unknown replay.
    if not (view["report_state"] == "metadata_ready" or
            (view["report_state"] == "unknown" and view["reason"] == "adapter_disabled"
             and view["observed_at_utc"] is None)):
        return _result("status_unusable", byte_match=True, entity_tag_match=tag_match)
    if source_kind == "owner_attachment":
        return _result("owner_attachment_matches", "owner_attachment_only",
                       True, tag_match)
    if not tag_match:
        return _result("etag_drift_with_matching_bytes", "requires_metadata_review",
                       True, False)
    return _result("exact_revision_and_bytes_match", "same_transport_candidate",
                   True, True)
