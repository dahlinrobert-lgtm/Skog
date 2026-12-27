"""GD9.3 offline synthetic workspace capacity plan; no transport or authority."""
import hashlib

# Proposed test sizes, not a provider quota or observed capacity.
STAGES = (("s16k", 16 * 1024), ("s64k", 64 * 1024),
          ("s256k", 256 * 1024), ("s1m", 1024 * 1024))
MAX_STAGE_BYTES = 1024 * 1024
MAX_ONE_WAY_BYTES = 2 * 1024 * 1024
MAX_ROUNDTRIP_BYTES = 4 * 1024 * 1024
MAX_STAGE_MS = 120000
ENVELOPE_KEYS = frozenset(("max_stage_bytes", "max_one_way_bytes",
                           "max_roundtrip_bytes", "max_stage_ms",
                           "uploads_per_stage", "reads_per_stage"))
CONTROLS = (
    "exact_private_scope", "synthetic_only", "create_only_no_overwrite",
    "exact_item_binding", "atomic_version_binding", "hard_wire_byte_cap",
    "hard_total_deadline_cleanup", "no_automatic_retry", "no_fallback",
    "independent_byte_verification", "least_privilege_verified",
    "retention_cleanup_reviewed", "cost_budget_reviewed",
    "rights_and_purpose_reviewed", "independent_enforcement_review",
    "separate_owner_approval_per_operation",
)


def build_sample(stage):
    """Fixed artificial bytes only; no paths, network or ordinary data."""
    if type(stage) is not str:
        raise ValueError("invalid_stage")
    for name, size in STAGES:
        if stage == name:
            # Non-compressibility is not claimed; no archive/codec involved.
            blocks = (hashlib.sha256(b"GD9.3-synthetic:" + name.encode("ascii")
                                     + i.to_bytes(4, "big")).digest()
                      for i in range(size // 32))
            return b"".join(blocks)
    raise ValueError("invalid_stage")


def assess_capacity_plan(stages, envelope, controls):
    """Check proposed prefix and cumulative logical bytes; never dispatch."""
    result = {
        "decision": "HOLD", "classification": "incomplete_declaration",
        "reason": "invalid_stage_sequence", "unmet_controls": (),
        "planned_stage_count": 0, "planned_one_way_bytes": 0,
        "planned_roundtrip_bytes": 0,
        "control_enforcement_verified": False, "transport_verified": False,
        "capacity_verified": False, "file_read_authorized": False,
        "upload_authorized": False, "real_data_authorized": False,
        "pilot_authorized": False, "publication_authorized": False,
    }
    if (type(stages) is not list or not 1 <= len(stages) <= len(STAGES)
            or any(type(s) is not str for s in stages)
            or stages != [name for name, _ in STAGES[:len(stages)]]):
        return result
    result["reason"] = "invalid_envelope"
    if (type(envelope) is not dict or envelope.keys() != ENVELOPE_KEYS
            or any(type(v) is not int for v in envelope.values())
            or not 1 <= envelope["max_stage_bytes"] <= MAX_STAGE_BYTES
            or not 1 <= envelope["max_one_way_bytes"] <= MAX_ONE_WAY_BYTES
            or not 1 <= envelope["max_roundtrip_bytes"] <= MAX_ROUNDTRIP_BYTES
            or not 1 <= envelope["max_stage_ms"] <= MAX_STAGE_MS
            or envelope["uploads_per_stage"] != 1
            or envelope["reads_per_stage"] != 1):
        return result
    sizes = [size for _, size in STAGES[:len(stages)]]
    total = sum(sizes)
    result["reason"] = "logical_budget_exceeded"
    if (max(sizes) > envelope["max_stage_bytes"]
            or total > envelope["max_one_way_bytes"]
            or 2 * total > envelope["max_roundtrip_bytes"]):
        return result
    result.update(planned_stage_count=len(sizes), planned_one_way_bytes=total,
                  planned_roundtrip_bytes=2 * total,
                  reason="invalid_control_declaration")
    if (type(controls) is not dict or controls.keys() != set(CONTROLS)
            or any(v is not True and v is not False and v is not None
                   for v in controls.values())):
        return result
    missing = tuple(k for k in CONTROLS if controls[k] is not True)
    result["unmet_controls"] = missing
    result["reason"] = "unmet_controls"
    if not missing:
        result.update(classification="complete_declaration_for_review",
                      reason="independent_verification_and_consent_required")
    return result
