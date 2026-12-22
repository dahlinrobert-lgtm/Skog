"""Fixed synthetic Windows SSL chain-policy receipt; no certificate APIs.

The receipt is an artificial test assertion, never native trust evidence.
No certificate store, networking, DNS, context, credential or execution access.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_windows_chain_policy_contract"}')
    raise SystemExit(2)

import hashlib
from types import MappingProxyType

HOST = "ftps.example.invalid"
LEAF = b"synthetic leaf identifier; not a certificate"
LEAF_SHA256 = hashlib.sha256(LEAF).hexdigest()
# Public Wincrypt flag values. This is a proposed offline negative/positive
# fixture policy only, not a sufficient guarantee of network isolation.
CACHE_ONLY_URL = 0x00000004
DISABLE_AUTH_ROOT_AUTO_UPDATE = 0x00000100
REVOCATION_CHAIN_EXCLUDE_ROOT = 0x40000000
REVOCATION_CACHE_ONLY = 0x80000000
CHAIN_FLAGS = (CACHE_ONLY_URL | DISABLE_AUTH_ROOT_AUTO_UPDATE |
               REVOCATION_CHAIN_EXCLUDE_ROOT | REVOCATION_CACHE_ONLY)
PLAN = MappingProxyType({
    "synthetic_only": True, "hostname": HOST,
    "chain_flags": CHAIN_FLAGS, "expected_usage": "server_auth",
    "policy": "ssl_server", "policy_flags": 0, "ssl_ignore_flags": 0,
    "common_name_fallback": False, "custom_trust": False,
    "store_modified": False, "leaf_sha256": LEAF_SHA256,
})
OBSERVATION = MappingProxyType({
    "synthetic_only": True, "leaf_sha256": LEAF_SHA256,
    "chain_returned": True, "chain_error_status": 0,
    "leaf_error_status": 0, "intermediate_error_status": 0, "root_error_status": 0,
    "leaf_cached_revocation": "fixture_fresh_good",
    "intermediate_cached_revocation": "fixture_fresh_good",
    "explicit_distrust_checked": True, "server_auth_usage_checked": True,
    "ssl_policy_checked": True, "ssl_policy_error": 0,
    "san_dns_name_matched": HOST, "common_name_used": False,
    "peer_leaf_binding_equal": True, "cleanup_observed": True,
    "network_requests": 0, "store_modified": False,
})


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()))


def _report(reason, consistent=False):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_chain_policy_consistent": consistent,
            "actual_chain_verified": False, "actual_revocation_verified": False,
            "actual_hostname_verified": False, "actual_trust_store_verified": False,
            "actual_network_isolation_verified": False,
            "certificate_check_authorized": False, "connection_authorized": False,
            "listing_authorized": False, "download_authorized": False}


def rehearse_chain_policy(plan, leaf, observation):
    """Distinguish successful policy API dispatch from a passing policy.

    Only the exact artificial three-element fixture is representable here.
    Real chain lengths, cache freshness and SAN parsing require later review.
    """
    if not _exact(plan, PLAN):
        return _report("fixture_chain_plan_rejected")
    if type(leaf) is not bytes or leaf != LEAF:
        return _report("fixture_leaf_rejected")
    if type(observation) is not dict or set(observation) != set(OBSERVATION):
        return _report("fixture_observation_shape_rejected")
    # Refuse unknown DWORD bits as well as known trust failures. Booleans are
    # not DWORD status values, even when Python equality would allow them.
    status_keys = ("chain_error_status", "leaf_error_status",
                   "intermediate_error_status", "root_error_status")
    if observation["chain_returned"] is not True:
        return _report("fixture_chain_call_rejected")
    if any(type(observation[k]) is not int or observation[k] != 0 for k in status_keys):
        return _report("fixture_chain_status_rejected")
    if any(type(observation[k]) is not str or observation[k] != "fixture_fresh_good"
           for k in ("leaf_cached_revocation", "intermediate_cached_revocation")):
        return _report("fixture_cached_revocation_unconfirmed")
    if observation["ssl_policy_checked"] is not True:
        return _report("fixture_ssl_policy_call_rejected")
    if type(observation["ssl_policy_error"]) is not int or observation["ssl_policy_error"] != 0:
        return _report("fixture_ssl_policy_status_rejected")
    if not _exact(observation, OBSERVATION):
        return _report("fixture_chain_binding_rejected")
    return _report("synthetic_chain_policy_complete", True)
