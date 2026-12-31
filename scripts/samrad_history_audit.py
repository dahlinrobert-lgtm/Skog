"""S3d.4b1: staged bounded identity audit with injected reader; no live entrypoint.

No source requests, writes, publication or durable approval. The existing strict
result remains independent of the positive-witness comparison.
"""
from .samrad_archive_receipt import decode, sha
from .samrad_compatibility_audit import (REPOSITORY, OID, MAX_PAYLOAD_BYTES,
                                         get_verified, validate_pins)
from .samrad_dual_profile_audit import (aggregate_dual_profile, NATIVE_PROFILE,
                                       LEGACY_PROFILE)
from .samrad_profile_cohort import MAX_METADATA, validate_cohort
from . import samrad_history_parity as parity

BUNDLE_PATH = "data/harvest_event_bundle.json"
MAX_BUNDLE_BYTES = 661_668
MAX_READS = 48
MAX_BYTES = MAX_PAYLOAD_BYTES + MAX_BUNDLE_BYTES
BUNDLE_PIN_SHA256 = "075116bf9a083c0a8e1295e4af95ee7e60f2362ca4984deb840680e38fb4e00a"


def _need(ok):
    if not ok:
        raise ValueError("history audit HOLD")


def validate_bundle_pin(raw, *, approved_bundle_sha256, pins_sha256, cohort_sha256):
    _need(isinstance(raw, bytes) and len(raw) <= MAX_METADATA
          and sha(raw) == approved_bundle_sha256)
    value = decode(raw)
    _need(isinstance(value, dict) and set(value) == {
        "schema_version", "repository", "reviewed_commit", "pins_sha256",
        "cohort_sha256", "bundle"})
    _need(type(value["schema_version"]) is int and value["schema_version"] == 1
          and value["repository"] == REPOSITORY
          and isinstance(value["reviewed_commit"], str) and OID.fullmatch(value["reviewed_commit"])
          and value["pins_sha256"] == pins_sha256 and value["cohort_sha256"] == cohort_sha256)
    entry = value["bundle"]
    _need(isinstance(entry, dict) and set(entry) == {"path", "blob", "bytes"}
          and entry["path"] == BUNDLE_PATH
          and isinstance(entry["blob"], str) and OID.fullmatch(entry["blob"])
          and type(entry["bytes"]) is int and 0 < entry["bytes"] <= MAX_BUNDLE_BYTES)
    return entry


def aggregate_history_support(pins_raw, cohort_raw, bundle_pin_raw, *,
                              approved_pins_sha256, approved_cohort_sha256,
                              approved_bundle_sha256, reader_factory,
                              canonical_hash, usable_case_number):
    """Check all pins before reader creation, then one ordered read per object.

    A profile/identity failure never authorizes reading the retained bundle.
    Only fixed aggregate reports leave the process. Bytes are pinned raw Git
    object sizes, not on-wire bytes. No live CLI or workflow dispatch here.
    """
    report = {"status": "HOLD", "reason": "approval_or_setup_failure",
              "profile": None, "identity": None, "attempted_reads": 0,
              "attempted_pinned_bytes": 0, "bundle_verified": False,
              "runner_attested": False, "source_total_reconciled": False,
              "absence_authorized": False, "baseline_authorized": False,
              "event_authorized": False, "publication_authorized": False}
    try:
        routes = validate_cohort(pins_raw, cohort_raw,
                                 approved_pins_sha256=approved_pins_sha256,
                                 approved_cohort_sha256=approved_cohort_sha256)
        pins = decode(pins_raw)
        validate_pins(pins)
        bundle = validate_bundle_pin(bundle_pin_raw, approved_bundle_sha256=approved_bundle_sha256,
                                     pins_sha256=approved_pins_sha256,
                                     cohort_sha256=approved_cohort_sha256)
        roster = pins["archives"] + pins["legacy"] + [bundle]
        _need(len(roster) <= MAX_READS and len({e["path"] for e in roster}) == len(roster)
              and len({e["blob"] for e in roster}) == len(roster)
              and sum(e["bytes"] for e in roster) <= MAX_BYTES)
        _need(callable(canonical_hash) and callable(usable_case_number))
        reader = reader_factory()
    except Exception:
        return report

    def bounded_reader(entry):
        index = report["attempted_reads"]
        _need(index < len(roster) and entry == roster[index])
        total = report["attempted_pinned_bytes"] + entry["bytes"]
        _need(total <= MAX_BYTES)
        report["attempted_reads"] += 1
        report["attempted_pinned_bytes"] = total
        return reader(entry)

    sets = {profile: [set(), set(), set()] for profile in (NATIVE_PROFILE, LEGACY_PROFILE)}
    observed = dict.fromkeys(sets, 0)

    def witness(profile, payload):
        projection = parity.project_positive_witnesses(
            (payload,), canonical_hash=canonical_hash, usable_case_number=usable_case_number)
        for target, label in zip(sets[profile], ("versions", "events", "links"), strict=True):
            target.update(getattr(projection, label))
            _need(len(target) <= parity.MAX_IDENTITIES)
        observed[profile] += 1

    report["reason"] = "profile_or_projection_hold"
    try:
        report["profile"] = aggregate_dual_profile(
            pins_raw, cohort_raw, approved_pins_sha256=approved_pins_sha256,
            approved_cohort_sha256=approved_cohort_sha256, reader_factory=lambda: bounded_reader,
            observe_qualified=witness)
        _need(report["profile"]["status"] == "PASS_PROFILE_DIAGNOSTIC_ONLY"
              and observed[NATIVE_PROFILE] == report["profile"]["native_expected"]
              and observed[LEGACY_PROFILE] == report["profile"]["legacy_expected"]
              and sum(observed.values()) == len(routes)
              and report["attempted_reads"] == len(roster) - 1)
        native = parity._projection(*sets[NATIVE_PROFILE])
        legacy = parity._projection(*sets[LEGACY_PROFILE])
        # Cross-profile collisions can be rejected without reading the bundle.
        combined = native.versions | legacy.versions
        _need(len({v[0] for v in combined}) == len(combined))
        report["reason"] = "bundle_or_comparison_hold"
        raw = get_verified(bundle, bounded_reader)
        report["bundle_verified"] = True
        retained = parity.project_bundle(decode(raw))
        result = parity.compare_identity_support(native, legacy, retained)
        report["identity"] = result
        if result["status"] == "PASS_IDENTITY_SUPPORT_ONLY":
            report["status"] = result["status"]
            report["reason"] = result["reason"]
    except Exception:
        pass
    return report
