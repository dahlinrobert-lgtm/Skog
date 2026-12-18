"""Synthetic-only Windows Authenticode evidence rehearsal; not a native verifier."""
import hashlib
import json
import re

SCOPE = "synthetic_authenticode_only"
MAX_BYTES = 64 * 1024 * 1024
MAX_AGE = 1800
MAX_REVOCATION_AGE = 86400


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "fields")


def sha(value):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value),
            "digest")


def integer(value):
    require(type(value) is int and 0 <= value <= 2**63 - 1, "integer")


def yes(value):
    require(value is True, "positive_evidence_required")


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode("ascii")).hexdigest()


def validate_plan(plan):
    fields(plan, "scope artifact_sha256 bytes leaf_sha256 publisher issuer serial "
                 "signer_root_sha256 timestamp_root_sha256")
    require(plan["scope"] == SCOPE, "scope")
    for key in ("artifact_sha256", "leaf_sha256", "signer_root_sha256",
                "timestamp_root_sha256"):
        sha(plan[key])
    integer(plan["bytes"])
    require(0 < plan["bytes"] <= MAX_BYTES, "size")
    for key in ("publisher", "issuer"):
        require(type(plan[key]) is str and re.fullmatch(r"[ -~]{1,160}", plan[key])
                and plan[key].strip() == plan[key], "name")
    require(type(plan["serial"]) is str and
            re.fullmatch(r"(?:[0-9A-F]{2}){1,32}", plan["serial"]), "serial")


def validate_chain(chain, expected_root, observed, timestamp):
    fields(chain, "root_sha256 root_independent policy_valid eku_valid "
                  "not_before not_after revocation revocation_checked_at")
    sha(chain["root_sha256"])
    require(chain["root_sha256"] == expected_root, "root_pin")
    for key in ("root_independent", "policy_valid", "eku_valid"):
        yes(chain[key])
    for key in ("not_before", "not_after", "revocation_checked_at"):
        integer(chain[key])
    require(chain["not_before"] <= timestamp <= chain["not_after"], "certificate_time")
    require(chain["revocation"] == "good", "revocation")
    require(0 <= observed - chain["revocation_checked_at"] <= MAX_REVOCATION_AGE,
            "revocation_age")


def validate_evidence(evidence, plan, plan_pin, now):
    fields(evidence, "scope plan_sha256 file_before file_after signature_kind "
                     "signature_count native_status leaf_sha256 publisher issuer serial "
                     "timestamp_bound timestamp observed_at clock_verified cache_only "
                     "network_requests signer_chain timestamp_chain")
    require(evidence["scope"] == SCOPE, "scope")
    sha(evidence["plan_sha256"])
    require(evidence["plan_sha256"] == plan_pin, "plan_binding")
    for key in ("file_before", "file_after"):
        file = evidence[key]
        fields(file, "sha256 bytes identity_sha256 regular_no_reparse")
        sha(file["sha256"])
        sha(file["identity_sha256"])
        integer(file["bytes"])
        yes(file["regular_no_reparse"])
        require(file["sha256"] == plan["artifact_sha256"] and
                file["bytes"] == plan["bytes"], "file_pin")
    require(evidence["file_before"] == evidence["file_after"], "file_changed")
    for key in ("signature_count", "native_status", "timestamp",
                "observed_at", "network_requests"):
        integer(evidence[key])
    require(evidence["signature_kind"] == "embedded" and
            evidence["signature_count"] == 1, "signature_scope")
    require(evidence["native_status"] == 0, "native_status")
    sha(evidence["leaf_sha256"])
    for key in ("leaf_sha256", "publisher", "issuer", "serial"):
        require(evidence[key] == plan[key], "signer_pin")
    for key in ("timestamp_bound", "clock_verified", "cache_only"):
        yes(evidence[key])
    require(evidence["network_requests"] == 0, "network")
    observed, timestamp = evidence["observed_at"], evidence["timestamp"]
    require(0 <= now - observed <= MAX_AGE, "evidence_age")
    require(0 < timestamp <= observed, "timestamp")
    validate_chain(evidence["signer_chain"], plan["signer_root_sha256"], observed, timestamp)
    validate_chain(evidence["timestamp_chain"], plan["timestamp_root_sha256"], observed, timestamp)


def assess(plan, evidence, *, now, expected_plan_sha256, expected_evidence_sha256):
    """Injected fixture pins and timestamps only; neither validates nor trusts real signatures."""
    output = dict(decision="HOLD", fixture_ready=False, signature_verified=False,
                  provenance_verified=False, acquisition_allowed=False,
                  installation_allowed=False, google_requests_allowed=False,
                  browser_execution_allowed=False)
    try:
        integer(now)
        sha(expected_plan_sha256)
        sha(expected_evidence_sha256)
        validate_plan(plan)
        validate_evidence(evidence, plan, expected_plan_sha256, now)
        require(digest(plan) == expected_plan_sha256 and
                digest(evidence) == expected_evidence_sha256, "pin_mismatch")
        output.update(fixture_ready=True, reason="synthetic_evidence_matches_no_authority")
    except Hold as exc:
        output["reason"] = str(exc)
    return output
