"""Offline-only initial-directory discovery and separate documentary review.
No server, credentials, actual paths, connection, retry or directory traversal.
Synthetic evidence is never permission to run a second listing.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import hashlib

from . import sentinel_reference_laser_ftps_inventory_contract as inventory
from . import sentinel_reference_laser_ftps_transport_rehearsal as transport
from . import sentinel_reference_laser_ftps_mlsd_rehearsal as wire

SCOPE = {
    "synthetic_only": True, "directory_scope": "initial_login_directory",
    "operation": "single_mlsd", "listing_limit": 1, "change_directory_limit": 0,
    "retr_limit": 0, "retry_limit": 0, "row_limit": inventory.MAX_ROWS,
    "wire_byte_limit": inventory.MAX_FIXTURE_BYTES,
    "elapsed_ms_limit": transport.MAX_ELAPSED_MS,
}
REVIEW_KEYS = {"synthetic_only", "listing_sha256", "fixture_directory_name",
               "fixture_product_reviewed", "fixture_terms_reviewed"}


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v
                    for k, v in expected.items()))


def _report(reason, census=None, digest=None, matched=False):
    return {**transport._report(reason, census),
            "synthetic_listing_sha256": digest,
            "synthetic_directory_review_consistent": matched,
            "actual_directory_verified": False, "actual_rights_verified": False,
            "second_listing_authorized": False}


def _inspect(scope, transcript):
    if not _exact(scope, SCOPE):
        return "synthetic_scope_mismatch", None, None, None
    reason, raw = transport._validated_payload(transcript)
    if reason is not None:
        return reason, None, None, None
    try:
        entries = wire._wire_entries(raw)
        census = inventory._census({"fixture_complete": True, "entries": entries})
    except inventory.Stop as exc:
        return exc.args[0], None, None, None
    except (ValueError, TypeError, RecursionError, OverflowError):
        return "wire_invalid", None, None, None
    return None, entries, census, hashlib.sha256(raw).hexdigest()


def rehearse_initial_discovery(scope, transcript):
    """Produce aggregate fixture evidence, not a path or a real directory."""
    reason, entries, census, digest = _inspect(scope, transcript)
    if reason is not None:
        return _report(reason)
    return _report("synthetic_initial_directory_census_complete", census, digest)


def rehearse_separate_directory_review(scope, transcript, review):
    """Bind the independent artificial review to an exact listed directory.
    Never infer a product from a name or dispatch another listing.
    """
    reason, entries, census, digest = _inspect(scope, transcript)
    if reason is not None:
        return _report(reason)
    if (type(review) is not dict or set(review) != REVIEW_KEYS
            or review["synthetic_only"] is not True
            or review["fixture_product_reviewed"] is not True
            or review["fixture_terms_reviewed"] is not True):
        return _report("synthetic_documentary_review_required")
    if type(review["listing_sha256"]) is not str or review["listing_sha256"] != digest:
        return _report("synthetic_listing_binding_mismatch")
    name = review["fixture_directory_name"]
    try:
        inventory._safe_name(name)
    except inventory.Stop:
        return _report("synthetic_directory_name_invalid")
    if not any(row["name"] == name and row["facts"]["type"] == "dir" for row in entries):
        return _report("synthetic_directory_not_listed")
    return _report("synthetic_separate_review_consistent", census, digest, True)
