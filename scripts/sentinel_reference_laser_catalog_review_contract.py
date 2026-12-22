"""Offline composition of documentary policy and a bounded initial listing.

All inputs are artificial and caller-supplied. Digests bind fixture observations,
not identities, server certificates, permissions, consent or execution.
No network, files, credentials, actual paths, storage or activation interface.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_catalog_review_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_ftps_documentary_gate as gate
from . import sentinel_reference_laser_ftps_directory_discovery as discovery

INTENT = "fixture-initial-catalog-v1"


def _digest_json(value):
    raw = json.dumps(value, ensure_ascii=True, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def _report(reason, census=None, consistent=False):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_initial_census": census,
            "synthetic_catalog_binding_consistent": consistent,
            "actual_provider_profile_verified": False,
            "actual_tls_verified": False, "actual_listing_verified": False,
            "actual_directory_verified": False, "actual_rights_verified": False,
            "owner_approval_verified": False, "listing_authorized": False,
            "second_listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "network_requests": 0}


def rehearse_catalog(review, evidence, candidate, policy, observation,
                    scope, transcript, receipt):
    """Compose the prior strict fixtures, retaining no raw names or peer data.

    The synthetic timeline is one shared origin. Both TLS observations must
    fall inside the corresponding transcript phases, before authentication
    or any data payload. The separate receipt binds the *exact* finite
    transcript, scope and profile observations, never claims authority.
    """
    connection = gate.rehearse_connection_policy(review, evidence, candidate,
                                                  policy, observation)
    if connection["synthetic_connection_policy_consistent"] is not True:
        return _report("fixture_connection_policy_rejected")
    result = discovery.rehearse_initial_discovery(scope, transcript)
    if result["reason"] != "synthetic_initial_directory_census_complete":
        return _report("fixture_initial_listing_rejected")
    timeline = {row["phase"]: row["elapsed_ms"] for row in transcript}
    if not (observation["resolution"]["elapsed_ms"] <= timeline["greeting"]
            <= timeline["explicit_tls"] <= observation["control"]["elapsed_ms"]
            <= timeline["peer_verified"] < timeline["fixture_authenticated"]
            and timeline["single_inventory_start"] <= observation["data"]["elapsed_ms"]
            <= timeline["data_peer_verified"] < timeline["inventory_data"]):
        return _report("fixture_peer_timeline_rejected")
    # Prior validators checked exact primitive shapes and bounded payload.
    # Encode chunks separately, preserving order and boundaries, not only
    # their concatenation. No raw bytes or digest are exposed in the report.
    normalized = [{**row, "value": [chunk.hex() for chunk in row["value"]]
                   if row["phase"] == "inventory_data" else row["value"]}
                  for row in transcript]
    expected = {"synthetic_only": True, "intent": INTENT,
                "review_sha256": _digest_json(review),
                "candidate_sha256": _digest_json(candidate),
                "policy_sha256": _digest_json(policy),
                "peer_observation_sha256": _digest_json(observation),
                "scope_sha256": _digest_json(scope),
                "transcript_sha256": _digest_json(normalized),
                "listing_sha256": result["synthetic_listing_sha256"]}
    if (type(receipt) is not dict or set(receipt) != set(expected)
            or any(type(receipt[k]) is not type(v) or receipt[k] != v
                   for k, v in expected.items())):
        return _report("fixture_catalog_receipt_rejected")
    return _report("synthetic_catalog_binding_complete", result["synthetic_census"], True)
