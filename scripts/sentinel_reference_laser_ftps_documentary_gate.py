"""Pure offline documentary boundary, not a provider connector or approval gate."""

if __name__ == "__main__":
    print('{"status":"blocked","reason":"documentary_review_only","network_requests":0}')
    raise SystemExit(2)

import hashlib
from types import MappingProxyType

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


# Separate inert connection-policy rehearsal. These are conservative fixture
# budgets, not observed provider capabilities or approved production settings.
FIXTURE_RESOLUTION_MAX_MS = 2000
FIXTURE_RESOLUTION_MAX_AGE_MS = 2000
FIXTURE_SESSION_MAX_MS = 10000
FIXTURE_CONTEXT_ID = "fixture_same_context"
FIXTURE_TRUST_POLICY = MappingProxyType({
    "synthetic_only": True,
    "trust_source": "system_default_only",
    "verify_certificate": True,
    "verify_hostname": True,
    "common_name_fallback": False,
    "custom_ca": False,
    "fixture_ca": False,
    "certificate_override": False,
    "keylog": False,
    "proxy": False,
    "environment_override": False,
    "minimum_tls": "TLSv1.2",
    "maximum_tls": "TLSv1.3",
    "resolution_attempts": 1,
    "control_connect_attempts": 1,
    "data_connect_attempts": 1,
    "fallback": False,
})


def _connection_report(reason, documentary=False, consistent=False):
    return {
        **_report(reason, documentary),
        "synthetic_connection_policy_consistent": consistent,
        "actual_resolution_verified": False,
        "actual_peer_verified": False,
        "actual_trust_store_verified": False,
        "actual_tls_verified": False,
        "actual_connection_authorized": False,
    }


def connection_policy_status():
    """Always HOLD: no production resolution, trust loading or activation."""
    return _connection_report("provider_connection_policy_held")


def _fixture_ip(value):
    # Use only IETF documentation IPv4 ranges. They are NOT an allowlist of
    # production addresses and may never be used to connect from this module.
    import ipaddress
    if type(value) is not str or len(value) > 15:
        return False
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return (str(address) == value and any(address in ipaddress.IPv4Network(prefix)
                for prefix in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24"))
            and address.packed[-1] not in (0, 255))


def _time_ms(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def _peer_observation(value, address, port, resumed):
    """Check exact artificial fields; never interpret them as actual TLS."""
    keys = {"address", "port", "elapsed_ms", "hostname", "certificate_verified",
            "hostname_verified", "context_id", "tls_version", "session_reused"}
    if type(value) is not dict or set(value) != keys:
        return False
    version = value["tls_version"]
    elapsed = value["elapsed_ms"]
    if (type(version) is not str or version not in ("TLSv1.2", "TLSv1.3")
            or not _time_ms(elapsed, FIXTURE_SESSION_MAX_MS)):
        return False
    return _exact(value, {
        "address": address, "port": port, "elapsed_ms": elapsed,
        "hostname": FIXTURE_HOST, "certificate_verified": True,
        "hostname_verified": True, "context_id": FIXTURE_CONTEXT_ID,
        "tls_version": version, "session_reused": resumed,
    })


def rehearse_connection_policy(review, evidence, candidate, policy, observation):
    """Validate a synthetic documentary-to-peer/trust policy, never connect.

    Resolution and handshake observations are supplied artificial values;
    this function cannot establish their truth, trust provenance or authority.
    It has no resolver/socket/context factory, caller-supplied executable,
    credential parameter, production endpoint or trust store access.
    """
    documentary = rehearse_documentary_binding(review, evidence, candidate)
    if documentary["synthetic_documentary_binding_consistent"] is not True:
        return _connection_report(documentary["reason"])
    if not _exact(policy, FIXTURE_TRUST_POLICY):
        return _connection_report("synthetic_trust_policy_mismatch", True)
    keys = {"resolution", "control", "epsv_port", "data"}
    if type(observation) is not dict or set(observation) != keys:
        return _connection_report("synthetic_observation_shape", True)
    resolution = observation["resolution"]
    if (type(resolution) is not dict
            or set(resolution) != {"host", "record_type", "answers", "attempts", "elapsed_ms"}
            or type(resolution["host"]) is not str or resolution["host"] != FIXTURE_HOST
            or type(resolution["record_type"]) is not str or resolution["record_type"] != "A"
            or type(resolution["attempts"]) is not int or resolution["attempts"] != 1
            or not _time_ms(resolution["elapsed_ms"], FIXTURE_RESOLUTION_MAX_MS)):
        return _connection_report("synthetic_resolution_mismatch", True)
    answers = resolution["answers"]
    # No guessing, choice among multiple answers or fallback to another peer.
    if type(answers) is not list or len(answers) != 1 or not _fixture_ip(answers[0]):
        return _connection_report("synthetic_resolution_answer_rejected", True)
    address = answers[0]
    control = observation["control"]
    if not _peer_observation(control, address, candidate["port"], False):
        return _connection_report("synthetic_control_peer_or_tls_mismatch", True)
    port = observation["epsv_port"]
    if type(port) is not int or not 1024 <= port <= 65535 or port == candidate["port"]:
        return _connection_report("synthetic_epsv_port_rejected", True)
    data = observation["data"]
    if (not _peer_observation(data, address, port, True)
            or data["tls_version"] != control["tls_version"]):
        return _connection_report("synthetic_data_peer_or_tls_mismatch", True)
    if not resolution["elapsed_ms"] <= control["elapsed_ms"] <= data["elapsed_ms"]:
        return _connection_report("synthetic_connection_order_rejected", True)
    if control["elapsed_ms"] - resolution["elapsed_ms"] > FIXTURE_RESOLUTION_MAX_AGE_MS:
        return _connection_report("synthetic_resolution_stale", True)
    return _connection_report("synthetic_connection_policy_complete", True, True)
