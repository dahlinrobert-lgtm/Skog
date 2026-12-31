"""Metadata-only planned context nomination. No readers or execution authority."""
from .samrad_archive_receipt import decode, sha
from .samrad_compatibility_audit import MAX_BLOB, REPOSITORY, OID
from .samrad_dual_profile_audit import PINS_SHA256, COHORT_SHA256
from .samrad_history_audit import BUNDLE_PIN_SHA256, validate_bundle_pin
from .samrad_profile_cohort import MAX_METADATA, validate_cohort

CONTEXT_SHA256 = "c83c19ae4db510c00b720c25077438412fa3e8f5d35182a1bff2f1cadb732c64"
PLANNED_PATHS = ("data/latest.json", "data/notification_history.json")


def need(ok):
    if not ok:
        raise ValueError("context metadata HOLD")


def assess_context(pins_raw, cohort_raw, bundle_raw, context_raw):
    """Report exact nominated metadata and independent existing reader HOLD.

    Digest binding is not execution approval, payload verification, host
    qualification or rights clearance. No I/O, no widened reader, no dispatch.
    """
    report = {"metadata_status": "HOLD", "execution_status": "HOLD",
              "reason": "context_metadata_invalid", "data_read_authorized": False,
              "publication_authorized": False, "event_authorized": False,
              "absence_authorized": False, "baseline_authorized": False}
    try:
        routes = validate_cohort(pins_raw, cohort_raw, approved_pins_sha256=PINS_SHA256,
                                 approved_cohort_sha256=COHORT_SHA256)
        pins = decode(pins_raw)
        bundle = validate_bundle_pin(bundle_raw, approved_bundle_sha256=BUNDLE_PIN_SHA256,
                                     pins_sha256=PINS_SHA256, cohort_sha256=COHORT_SHA256)
        need(isinstance(context_raw, bytes) and 0 < len(context_raw) <= MAX_METADATA
             and sha(context_raw) == CONTEXT_SHA256)
        context = decode(context_raw)
        need(context["repository"] == REPOSITORY and type(context["schema_version"]) is int
             and context["schema_version"] == 1 and context["publication_authorized"] is False
             and context["pins_sha256"] == PINS_SHA256 and context["cohort_sha256"] == COHORT_SHA256
             and context["bundle_pin_sha256"] == BUNDLE_PIN_SHA256
             and context["archive_members"] == len(routes) == 45)
        planned = context["planned"]
        need(isinstance(planned, list) and tuple(p["path"] for p in planned) == PLANNED_PATHS)
        for p in planned:
            need(set(p) == {"path", "blob", "bytes"} and isinstance(p["blob"], str)
                 and OID.fullmatch(p["blob"]) and type(p["bytes"]) is int and p["bytes"] > 0)
        roster = pins["archives"] + pins["legacy"] + [bundle] + planned
        need(len({p["path"] for p in roster}) == len({p["blob"] for p in roster}) == len(roster))
        oversized = sum(p["bytes"] > MAX_BLOB for p in roster)
        report.update(metadata_status="PASS_CONTEXT_METADATA_ONLY",
                      reason="existing_reader_blob_limit" if oversized else "execution_not_qualified",
                      archive_members=len(routes), prior_objects=len(roster)-len(planned),
                      added_objects=len(planned), proposed_objects=len(roster),
                      proposed_raw_bytes=sum(p["bytes"] for p in roster),
                      added_raw_bytes=sum(p["bytes"] for p in planned),
                      existing_blob_limit=MAX_BLOB, oversized_objects=oversized,
                      largest_blob_bytes=max(p["bytes"] for p in roster))
    except Exception:
        pass
    return report
