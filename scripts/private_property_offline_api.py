"""Private no-network request/response contract over a synthetic active property index.

The caller supplies an explicit offline capability. This is not authentication,
a network API, production authorization or a customer publishing interface.
"""
from __future__ import annotations

from scripts.private_property_search_index import normalize
from scripts.private_property_versioned_index import SyntheticIndexStore

MAX_CANDIDATES = 100
MAX_REPRESENTATIONS = 1000
_STATUSES = frozenset({"candidate", "ambiguous", "missing_reference",
                       "no_match_in_synthetic_scope", "blocked"})


def private_search(store: SyntheticIndexStore, request: object, *, offline_authorized: bool = False) -> dict:
    """Fail closed on input, scope, integrity or result-size problems.

    This is a callable Python contract. There is deliberately no HTTP server,
    network client, token handling, logging of designations or cloud adapter.
    """
    base = {"read_only": True, "synthetic": True,
            "customer_publication": False, "source_attested": False,
            "national_coverage_verified": False}
    def block(reason: str) -> dict:
        return {**base, "status": "blocked", "reason": reason, "candidates": [],
                "unresolved_matching_features": [], "ambiguous_reasons": []}

    if offline_authorized is not True:
        return block("offline_capability_required")
    if type(store) is not SyntheticIndexStore:
        return block("unsupported_store")
    if type(request) is not dict or set(request) != {"designation"}:
        return block("invalid_request")
    designation = request["designation"]
    if type(designation) is not dict or set(designation) != {
            "kommunkod", "trakt", "block", "enhet"}:
        return block("invalid_designation")
    code, unit = designation["kommunkod"], designation["enhet"]
    if (type(code) is not str or len(code) != 4 or
            not code.isascii() or not code.isdigit() or
            type(unit) is not int or unit < 0):
        return block("invalid_designation")
    try:
        normalize(designation["trakt"])
        normalize(designation["block"])
    except (ValueError, TypeError):
        return block("invalid_designation")

    # Readback revalidates active pointer, manifest, inventory, checksums
    # and row census. Errors never degrade into a not-found response.
    try:
        result = store.search_current(designation)
    except (ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError):
        return block("index_integrity_unavailable")
    if type(result) is not dict or result.get("status") not in _STATUSES:
        return block("unexpected_index_response")
    if result["status"] == "blocked":
        return block(result.get("reason", "index_unavailable"))
    if (result.get("synthetic") is not True
            or result.get("customer_publication") is not False
            or result.get("source_attested") is not False
            or result.get("national_coverage_verified") is not False):
        return block("invalid_index_scope")
    candidates = result.get("candidates")
    unresolved = result.get("unresolved_matching_features")
    if type(candidates) is not list or type(unresolved) is not list:
        return block("invalid_index_result")
    if (len(candidates) > MAX_CANDIDATES or
            len(unresolved) > MAX_REPRESENTATIONS or
            sum(len(c.get("representations", [])) for c in candidates) > MAX_REPRESENTATIONS):
        return block("result_limit_exceeded")
    return {**base, "status": result["status"],
            "active_version_id": result["active_version_id"],
            "designation": dict(designation),
            "candidate_count": len(candidates),
            "candidates": candidates, "unresolved_matching_features": unresolved,
            "ambiguous_reasons": result["ambiguous_reasons"]}
