"""Pure offline documentary boundary, not a provider connector or approval gate."""

if __name__ == "__main__":
    print('{"status":"blocked","reason":"documentary_review_only","network_requests":0}')
    raise SystemExit(2)

import hashlib

# Public documentary observation; never used as a connection parameter.
DOCUMENTED_HOST = "ftpsks.skogsstyrelsen.se"
FIXTURE_HOST = "ftps.example.invalid"
MAX_EVIDENCE_BYTES = 16384
SCOPE = {
    "directory": "initial_login_directory",
    "mlsd_limit": 1,
    "cwd_limit": 0,
    "retr_limit": 0,
    "retry_limit": 0,
}
EVIDENCE_FIELDS = ("host", "mode", "port", "account_scope", "listing_scope", "terms")


def _report(reason, consistent=False):
    return {
        "status": "blocked",
        "reason": reason,
        "synthetic_documentary_binding_consistent": consistent,
        "actual_provider_mode_verified": False,
        "actual_provider_port_verified": False,
        "actual_account_scope_verified": False,
        "actual_package_rights_verified": False,
        "network_requests": 0,
        "credentials_accessed": False,
        "listing_authorized": False,
        "download_authorized": False,
    }


def documentary_status():
    """Known documentary facts do not fill unknown runtime/rights fields."""
    return {
        **_report("provider_documentary_gaps"),
        "documented_host": DOCUMENTED_HOST,
        "newer_tree_height_documented_as_open": True,
        "legacy_nh_separate_access": True,
        "documented_mode": None,
        "documented_port": None,
        "exact_initial_directory_scope": None,
        "exact_package_terms": None,
    }


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v
                    for k, v in expected.items()))


def rehearse_documentary_binding(review, evidence, candidate):
    """Bind artificial evidence bytes and a reviewed profile to an inert candidate.

    Digest binding is integrity of the supplied fixture only, not proof of
    documentary authenticity, semantics, rights, identity or owner consent.
    No endpoint or raw evidence is returned. No networking or credential code.
    """
    keys = {"synthetic_only", "evidence_sha256", "provenance", "host",
            "mode", "port", "account_scope", "scope", "terms_reviewed"}
    if type(review) is not dict or set(review) != keys or review["synthetic_only"] is not True:
        return _report("synthetic_review_required")
    if type(evidence) is not bytes or not 1 <= len(evidence) <= MAX_EVIDENCE_BYTES:
        return _report("evidence_invalid")
    if (type(review["evidence_sha256"]) is not str
            or review["evidence_sha256"] != hashlib.sha256(evidence).hexdigest()):
        return _report("evidence_binding_mismatch")
    if not _exact(review["provenance"], dict.fromkeys(EVIDENCE_FIELDS, "direct_fixture_statement")):
        return _report("direct_documentary_evidence_required")
    if (type(review["host"]) is not str or review["host"] != FIXTURE_HOST
            or type(review["account_scope"]) is not str
            or review["account_scope"] != "fixture_newer_tree_height_only"
            or review["terms_reviewed"] is not True
            or not _exact(review["scope"], SCOPE)):
        return _report("scope_or_terms_mismatch")
    if type(review["mode"]) is not str or review["mode"] not in ("explicit_tls", "implicit_tls"):
        return _report("mode_unresolved")
    if type(review["port"]) is not int or not 1 <= review["port"] <= 65535:
        return _report("port_unresolved")
    # Only explicit FTPS has been exercised by the existing native fixture.
    if review["mode"] != "explicit_tls":
        return _report("transport_mode_not_rehearsed")
    expected = {"synthetic_only": True, "host": FIXTURE_HOST,
                "mode": review["mode"], "port": review["port"]}
    if not _exact(candidate, expected):
        return _report("candidate_profile_mismatch")
    return _report("synthetic_documentary_binding_complete", True)
