"""Inert evidence matrix for projected private inventory transport.

Caller-supplied metadata and bytes only. No path, URL, connector, clock, or I/O.
Never authorizes transport, file reads, publication, or pilot execution.
"""
import base64
import binascii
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


MAX_INLINE_BASE64 = 4 * ((MAX_BYTES + 2) // 3)


def assess_inline_connector_receipt(expected, expected_sha256, expected_document_id,
                                    requested_drive_id, requested_item_id, receipt,
                                    now_utc, *, private_scope_confirmed):
    """Offline candidate for the existing connector's inline raw-byte variant.

    This is not a connector invocation. The caller must supply independently
    retained document identity, the exact request target and its own receipt.
    Document identity and caller association are not authenticated here.
    Never fetch or expose an artifact reference or reconstruct bytes from text.
    The size in observed metadata is derived from decoded bytes, not a new
    provider metadata query. Always retains the existing operational HOLD.
    """
    if private_scope_confirmed is not True:
        return _result("private_scope_unconfirmed")
    if not _metadata(expected):
        return _result("invalid_or_missing_metadata")
    if (type(requested_drive_id) is not str or type(requested_item_id) is not str
            or requested_drive_id != expected["drive_id"]
            or requested_item_id != expected["item_id"]):
        return _result("request_identity_mismatch")
    if (type(expected_document_id) is not str or not 1 <= len(expected_document_id) <= 512
            or any(not 0x20 <= ord(c) <= 0x7e for c in expected_document_id)
            or expected_document_id.strip() != expected_document_id):
        return _result("independent_document_identity_missing")
    if type(receipt) is not dict or len(receipt) > 32:
        return _result("invalid_connector_receipt")
    doc_id = receipt.get("document_id")
    if type(doc_id) is not str or doc_id != expected_document_id:
        return _result("connector_document_identity_mismatch")
    titles = (receipt.get("display_title"), receipt.get("title"))
    if all(t is None for t in titles) or any(t is not None and
            (type(t) is not str or t != expected["filename"]) for t in titles):
        return _result("connector_filename_mismatch")
    revision = receipt.get("revision")
    if type(revision) is not dict or len(revision) > 8:
        return _result("connector_revision_missing")
    observed = dict(drive_id=requested_drive_id, item_id=requested_item_id,
                    filename=expected["filename"], version_id=revision.get("version_id"),
                    entity_tag=revision.get("entity_tag"), content_tag=revision.get("content_tag"),
                    size=expected["size"])
    if not _metadata(observed):
        return _result("connector_revision_missing")
    if observed["version_id"] != expected["version_id"]:
        return _result("version_mismatch")
    if observed["content_tag"] != expected["content_tag"]:
        return _result("content_tag_mismatch")
    tag_match = observed["entity_tag"] == expected["entity_tag"]
    inline = receipt.get("b64_string")
    reference = receipt.get("file_uri")
    if reference is not None:
        return _result("artifact_reference_only" if inline is None else "ambiguous_raw_sources",
                       entity_tag_match=tag_match)
    if inline is None:
        return _result("inline_bytes_unavailable", entity_tag_match=tag_match)
    if type(inline) is not str or not 4 <= len(inline) <= MAX_INLINE_BASE64:
        return _result("invalid_inline_base64", entity_tag_match=tag_match)
    try:
        raw = base64.b64decode(inline, validate=True)
        if base64.b64encode(raw).decode("ascii") != inline:
            raise ValueError()
    except (ValueError, binascii.Error):
        return _result("invalid_inline_base64", entity_tag_match=tag_match)
    if not 1 <= len(raw) <= MAX_BYTES:
        return _result("invalid_raw_bytes", entity_tag_match=tag_match)
    observed["size"] = len(raw)
    return assess_transport(expected, observed, expected_sha256, raw, now_utc,
                            source_kind="same_transport",
                            private_scope_confirmed=private_scope_confirmed)

def assess_owner_attachment_status(expected_size, expected_sha256, payload, now_utc,
                                   *, private_scope_confirmed):
    """Inert receiver of the separately owner-mediated compact status bytes.

    The expected size/digest must be retained independently before transfer.
    Neither that retention, owner identity, private transport nor the clock
    is authenticated by this function. Do not derive the pin from payload.
    Only the current metadata-only owner projection is eligible, never the
    canary, raw scanner report, native witness, or promoted residency hint.
    No connector metadata, path, command, persistence or I/O is required.
    """
    from scripts.property_boden_inventory_triage import project_boden_inventory_triage

    # Failure views deliberately contain no candidate observations. The
    # caller-provided UTC is bounded before any parser receives it.
    clock = now_utc if type(now_utc) is str and 20 <= len(now_utc) <= 28 else None

    def result(reason, *, matched=False, triage=None):
        output = _result(reason, "owner_attachment_only" if triage is not None
                         else "unverified", byte_match=matched)
        output["phase_triage"] = (triage if triage is not None else
                                  project_boden_inventory_triage(None, clock))
        return output

    if private_scope_confirmed is not True:
        return result("private_scope_unconfirmed")
    if type(expected_size) is not int or not 1 <= expected_size <= MAX_BYTES:
        return result("invalid_expected_size")
    if type(expected_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        return result("invalid_expected_digest")
    if payload is None:
        return result("raw_bytes_unavailable")
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_BYTES:
        return result("invalid_raw_bytes")
    if len(payload) != expected_size:
        return result("byte_size_mismatch")
    if hashlib.sha256(payload).hexdigest() != expected_sha256:
        return result("digest_mismatch")

    triage = project_boden_inventory_triage(payload, clock)
    if triage["source_reason"] in ("handoff_invalid_reference_time",
                                  "handoff_future_report", "handoff_stale_report"):
        return result("freshness_unverified", matched=True)
    if triage["source_report_state"] != "metadata_ready":
        return result("status_unusable", matched=True)
    # The owner receipt is intentionally metadata-only: all observed
    # candidates lack residency evidence. The two phases cover all aliases.
    if any(row["status"] != "unknown" or row["reason"] != "residency_evidence_missing"
           for phase in triage["phases"] for row in phase["observed_candidates"]):
        return result("status_unusable", matched=True)
    return result("independent_owner_pin_matches", matched=True, triage=triage)


# Proposed envelope for the existing 792-byte synthetic canary only. This is
# a declaration checker before dispatch, not a transport implementation.
RAW_PREFLIGHT_CONTROLS = (
    "exact_item_binding", "atomic_current_version_binding",
    "hard_payload_cap", "hard_total_deadline_including_cleanup",
    "inline_bytes_only", "no_automatic_retry", "no_fallback",
    "read_only", "synthetic_scope_only", "independent_enforcement_review",
)
RAW_PREFLIGHT_ENVELOPE = frozenset(("max_payload_bytes", "max_total_ms",
                                   "max_content_reads"))


def assess_raw_read_preflight(expected, expected_sha256, envelope, controls):
    """Review caller-declared synthetic read prerequisites without dispatch.

    True control values are declarations, not proof of enforcement, consent,
    or access. Even a complete declaration remains HOLD and cannot authorize
    a request. No clock, URL, network, token, or payload is used or returned.
    """
    result = dict(schema_version="inventory-raw-read-preflight-candidate-1",
                  decision="HOLD", classification="incomplete_declaration",
                  reason="invalid_expected_pin", unmet_controls=(),
                  control_enforcement_verified=False, transport_verified=False,
                  file_read_authorized=False, pilot_authorized=False,
                  publication_authorized=False)
    if (not _metadata(expected) or expected["size"] != 792
            or type(expected_sha256) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)):
        return result
    result["reason"] = "invalid_envelope"
    if (type(envelope) is not dict or envelope.keys() != RAW_PREFLIGHT_ENVELOPE
            or any(type(envelope[k]) is not int for k in RAW_PREFLIGHT_ENVELOPE)
            or not 792 <= envelope["max_payload_bytes"] <= 1024
            or not 1 <= envelope["max_total_ms"] <= 120000
            or envelope["max_content_reads"] != 1):
        return result
    result["reason"] = "invalid_control_declaration"
    if (type(controls) is not dict or controls.keys() != set(RAW_PREFLIGHT_CONTROLS)
            or any(v is not True and v is not False and v is not None
                   for v in controls.values())):
        return result
    unmet = tuple(k for k in RAW_PREFLIGHT_CONTROLS if controls[k] is not True)
    result["unmet_controls"] = unmet
    if unmet:
        result["reason"] = "unmet_controls"
    else:
        result.update(classification="complete_declaration_for_review",
                      reason="independent_verification_and_consent_required")
    return result
