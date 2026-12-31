"""Staged, aggregate-only dual-profile audition of exact retained Samråd blobs.

No source requests, writes, baseline, events, or producer provenance attestation.
The existing strict gate remains independently authoritative. A PASS of the
profile diagnostic is NOT a completeness or activation PASS.
"""
import argparse
import json
import os
from pathlib import Path

from .samrad_archive_receipt import decode
from .samrad_compatibility_audit import _aggregate_audit, github_reader
from .samrad_legacy_presence import _qualify_decoded_legacy_presence, UNOBSERVED
from .samrad_profile_cohort import validate_cohort, MAX_METADATA

PINS_SHA256 = "921db82434d2426a08613f75b88d3685ef8ba16eb04423d9266af1ed288d7287"
COHORT_SHA256 = "c4a97301c31990f23601cc43b17848bc80fab48d1b995f19e1ebb6a0e9e76662"
LEGACY_PROFILE = "legacy_presence_candidate"
NATIVE_PROFILE = "native_strict_candidate"


def _report():
    return {"status": "HOLD", "strict": None, "profile_expected": 0,
            "legacy_expected": 0, "native_expected": 0, "legacy_presence_only": 0,
            "legacy_rejected": 0, "native_strict_compatible": 0, "native_rejected": 0,
            "profile_unclassified": 0, "diagnostic_reason": "approval_or_setup_failure",
            "legacy_unobserved_counters": list(UNOBSERVED),
            "runner_attested": False, "source_total_reconciled": False,
            "absence_authorized": False, "baseline_authorized": False,
            "event_authorized": False, "publication_authorized": False}


def aggregate_dual_profile(pins_raw, cohort_raw, *, approved_pins_sha256,
                           approved_cohort_sha256, reader_factory, observe_qualified=None):
    """Both metadata digests validated before reader construction; one traversal."""
    report = _report()
    try:
        routes = validate_cohort(pins_raw, cohort_raw,
                                approved_pins_sha256=approved_pins_sha256,
                                approved_cohort_sha256=approved_cohort_sha256)
        pins = decode(pins_raw)
        report["profile_expected"] = len(routes)
        report["legacy_expected"] = sum(x["profile"] == LEGACY_PROFILE for x in routes.values())
        report["native_expected"] = sum(x["profile"] == NATIVE_PROFILE for x in routes.values())
        report["profile_unclassified"] = len(routes)
        reader = reader_factory()
    except Exception:
        return report

    def observe(entry, payload, strict_ok, groups):
        # Only the independently pinned exact roster selects the profile.
        # Neither a date nor a strict failure can change it.
        route = routes[entry["path"]]
        if route["profile"] == NATIVE_PROFILE:
            report["native_strict_compatible" if strict_ok else "native_rejected"] += 1
            qualified = strict_ok
        else:
            qualified = False
            try:
                # A legacy payload must itself satisfy the reviewed profile and
                # explain the strict rejection. No fake missing counters.
                if not strict_ok and groups == {"completeness_counter"}:
                    verdict = _qualify_decoded_legacy_presence(
                        payload, entry, pins["scope_hash"], reviewed_writer_blob=route["writer_blob"])
                    qualified = verdict["status"] == "legacy_presence_only_candidate"
            except Exception:
                # No payload-derived exception text exits the observer.
                qualified = False
            report["legacy_presence_only" if qualified else "legacy_rejected"] += 1
        report["profile_unclassified"] -= 1
        if observe_qualified is not None:
            if not qualified:
                raise ValueError("unqualified history profile")
            observe_qualified(route["profile"], payload)

    strict = _aggregate_audit(pins, reader, observe_profile=observe)
    report["strict"] = strict
    expected = report["profile_expected"]
    # Preserve the complete strict result; only the expected legacy counter
    # rejection may coexist with a successful dual-profile diagnostic.
    legacy_count = report["legacy_expected"]
    expected_reasons = {"strict_payload_or_time": legacy_count} if legacy_count else {}
    expected_groups = {"completeness_counter": legacy_count} if legacy_count else {}
    expected_strict = "HOLD" if legacy_count else "PASS_COMPATIBILITY_ONLY"
    if (report["profile_unclassified"] == 0
            and report["legacy_presence_only"] == legacy_count
            and report["native_strict_compatible"] == report["native_expected"]
            and report["legacy_rejected"] == report["native_rejected"] == 0
            and strict["archive_read"] == strict["archive_expected"] == expected
            and strict["archive_compatible"] == report["native_expected"]
            and strict["archive_incompatible"] == legacy_count
            and strict["payload_bytes_read"] == sum(x["bytes"] for x in pins["archives"] + pins["legacy"])
            and strict["legacy_pair"] == "MATCH"
            and strict["reason_counts"] == expected_reasons
            and strict["archive_rejection_group_counts"] == expected_groups
            and strict["status"] == expected_strict):
        report["status"] = "PASS_PROFILE_DIAGNOSTIC_ONLY"
        report["diagnostic_reason"] = "exact_profiles_observed"
    else:
        report["diagnostic_reason"] = "profile_or_strict_guard_hold"
    return report


def _read_metadata(path):
    with path.open("rb") as stream:
        return stream.read(MAX_METADATA + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pins", type=Path, required=True)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--confirm-pins-sha256", required=True)
    parser.add_argument("--confirm-cohort-sha256", required=True)
    args = parser.parse_args()
    report = _report()
    # CLI is restricted to the exact nominated real metadata pair. A separate
    # owner-gated immutable workflow binding is required before execution.
    if (args.confirm_pins_sha256 == PINS_SHA256 and
            args.confirm_cohort_sha256 == COHORT_SHA256):
        try:
            report = aggregate_dual_profile(
                _read_metadata(args.pins), _read_metadata(args.cohort),
                approved_pins_sha256=PINS_SHA256, approved_cohort_sha256=COHORT_SHA256,
                reader_factory=lambda: github_reader(os.environ.get("GITHUB_TOKEN")))
        except Exception:
            pass
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS_PROFILE_DIAGNOSTIC_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
