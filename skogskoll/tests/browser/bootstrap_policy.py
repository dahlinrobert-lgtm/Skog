"""Synthetic F1R pre-acquisition evidence contract; no I/O or authority.
All evidence is supplied by a fixture, not authenticated by this module.
A successful shape/binding rehearsal is always HOLD.
"""
import hashlib
import json
import re

ROLES = ("openpgp", "sigstore", "https")
ARTIFACTS = ("gnupg", "python", "curl")
HEX = re.compile(r"[0-9a-f]{64}")
FPR = re.compile(r"[0-9A-F]{40}")
IDENT = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
LIMITS = {"requests": 6, "payload_bytes": 36 * 1024**2,
          "signature_bytes": 96 * 1024, "payload_seconds": 120,
          "signature_seconds": 30, "total_seconds": 450}
SCOPE = "synthetic_pre_acquisition_only"


class Hold(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def fields(value, expected):
    require(type(value) is dict and value.keys() == set(expected), "unexpected_fields")


def hex_digest(value):
    require(type(value) is str and HEX.fullmatch(value), "invalid_digest")


def ident(value):
    require(type(value) is str and IDENT.fullmatch(value), "invalid_identity")


def positive(value):
    require(value is True, "missing_positive_evidence")


def integer(value):
    require(type(value) is int and 0 <= value <= 2**53 - 1, "invalid_time_or_limit")


def digest(value):
    """Call only on validated bounded typed objects; not an authenticated seal."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def validate_plan(plan):
    fields(plan, ("scope", "target_id", "architecture", "manifest_sha256",
                  "artifacts", "limits"))
    require(plan["scope"] == SCOPE and plan["architecture"] == "AMD64", "wrong_scope")
    ident(plan["target_id"])
    hex_digest(plan["manifest_sha256"])
    fields(plan["artifacts"], ARTIFACTS)
    for artifact in plan["artifacts"].values():
        fields(artifact, ("payload_sha256", "signature_ref_sha256"))
        for value in artifact.values():
            hex_digest(value)
    hashes = [v for a in plan["artifacts"].values() for v in a.values()]
    require(len(set(hashes)) == len(hashes), "reused_artifact_identity")
    fields(plan["limits"], LIMITS)
    for key, value in plan["limits"].items():
        integer(value)
        require(value == LIMITS[key], "changed_limits")


def validate_context(context, plan, now):
    fields(context, ("scope", "verifier_host_id", "image_sha256", "host_provenance_sha256",
                     "reviewer_id", "reviewed_at", "expires_at", "tools", "anchors"))
    require(context["scope"] == SCOPE, "wrong_scope")
    for key in ("verifier_host_id", "reviewer_id"):
        ident(context[key])
        require(context[key] != plan["target_id"], "nonindependent_context")
    for key in ("image_sha256", "host_provenance_sha256"):
        hex_digest(context[key])
    for key in ("reviewed_at", "expires_at"):
        integer(context[key])
    require(context["reviewed_at"] <= now < context["expires_at"]
            and 0 < context["expires_at"] - context["reviewed_at"] <= 86400,
            "stale_context")
    fields(context["tools"], ROLES)
    tool_hashes = []
    for tool in context["tools"].values():
        fields(tool, ("executable_sha256", "dependency_sha256", "origin_evidence_sha256",
                      "security_review_sha256", "supported", "isolated"))
        for key in ("executable_sha256", "dependency_sha256", "origin_evidence_sha256",
                    "security_review_sha256"):
            hex_digest(tool[key])
        positive(tool["supported"])
        positive(tool["isolated"])
        tool_hashes.append(tool["executable_sha256"])
    artifact_hashes = {v for a in plan["artifacts"].values() for v in a.values()}
    require(len(set(tool_hashes)) == len(ROLES) and not artifact_hashes.intersection(tool_hashes),
            "candidate_or_mixed_verifier")
    fields(context["anchors"], ARTIFACTS)
    for role in ("gnupg", "curl"):
        anchor = context["anchors"][role]
        fields(anchor, ("scheme", "primary_fingerprint", "key_sha256", "anchor_evidence_sha256"))
        require(anchor["scheme"] == "openpgp" and type(anchor["primary_fingerprint"]) is str
                and FPR.fullmatch(anchor["primary_fingerprint"]), "wrong_anchor")
        hex_digest(anchor["key_sha256"])
        hex_digest(anchor["anchor_evidence_sha256"])
    require(context["anchors"]["gnupg"]["primary_fingerprint"] !=
            context["anchors"]["curl"]["primary_fingerprint"], "mixed_anchors")
    anchor = context["anchors"]["python"]
    fields(anchor, ("scheme", "identity", "issuer", "trusted_root_sha256",
                    "anchor_evidence_sha256"))
    require(anchor["scheme"] == "sigstore" and anchor["identity"] == "hugo@python.org"
            and anchor["issuer"] == "https://github.com/login/oauth", "wrong_anchor")
    hex_digest(anchor["trusted_root_sha256"])
    hex_digest(anchor["anchor_evidence_sha256"])


def validate_approval(approval, plan, context, now, plan_pin, context_pin):
    fields(approval, ("scope", "owner_id", "plan_sha256", "context_sha256",
                      "issued_at", "expires_at", "approved"))
    require(approval["scope"] == SCOPE, "wrong_scope")
    ident(approval["owner_id"])
    require(approval["owner_id"] == plan["target_id"] and
            approval["owner_id"] != context["reviewer_id"], "wrong_owner")
    positive(approval["approved"])
    for key in ("plan_sha256", "context_sha256"):
        hex_digest(approval[key])
    require(approval["plan_sha256"] == plan_pin and
            approval["context_sha256"] == context_pin, "approval_binding")
    for key in ("issued_at", "expires_at"):
        integer(approval[key])
    require(context["reviewed_at"] <= approval["issued_at"] <= now < approval["expires_at"]
            <= context["expires_at"] and
            0 < approval["expires_at"] - approval["issued_at"] <= 1800, "stale_approval")


def assess(plan, context, approval, *, now, expected_plan_sha256, expected_context_sha256):
    """Shape and binding exercise only. Pins/clock/IDs are injected fixtures.
    No authentication, key validation, anti-replay ledger, file or network use.
    """
    result = {"decision": "HOLD", "fixture_ready": False, "acquisition_allowed": False,
              "installation_allowed": False, "google_requests_allowed": False,
              "browser_execution_allowed": False, "google_requests": 0}
    try:
        integer(now)
        hex_digest(expected_plan_sha256)
        hex_digest(expected_context_sha256)
        validate_plan(plan)
        validate_context(context, plan, now)
        require(digest(plan) == expected_plan_sha256 and
                digest(context) == expected_context_sha256, "pin_mismatch")
        validate_approval(approval, plan, context, now, expected_plan_sha256,
                          expected_context_sha256)
        result["fixture_ready"] = True
        result["reason"] = "synthetic_bindings_match_no_authority"
    except Hold as exc:
        result["reason"] = str(exc)
    return result
