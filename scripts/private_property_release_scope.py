"""Synthetic-only search-release gate, reusing existing national cadastral manifest model.

No real property payload, no database service, no network and no customer access.
The caller-supplied inventory is NOT authenticated by this wrapper.
"""
from scripts.lantmateriet_inventory_envelope import (
    validate_inventory_envelope, municipality_codes,
)
from scripts.private_property_search_index import search


def evaluate_search_release(index, designation, release, envelope, indexed_packages):
    """Reject incomplete or inconsistent version scope before interpreting index hits.

    The return object is internal validation evidence, not a customer response.
    """
    base = {"customer_publication": False, "read_only": True, "synthetic": True,
            "source_attested": False, "national_coverage_verified": False}
    try:
        trusted_shape = validate_inventory_envelope(envelope)
        expected = municipality_codes(trusted_shape)
        if type(release) is not dict or release.get("status") != "complete":
            raise ValueError("release_incomplete")
        if release.get("source_inventory_sha256") != trusted_shape["inventory_sha256"]:
            raise ValueError("inventory_mismatch")
        if release.get("source_inventory") != trusted_shape:
            raise ValueError("inventory_envelope_mismatch")
        members = release.get("members")
        if type(members) is not list:
            raise ValueError("missing_members")
        codes = [member.get("municipality_code") for member in members if type(member) is dict]
        if len(codes) != len(members) or codes != expected:
            raise ValueError("release_members_incomplete")
        if type(indexed_packages) is not dict or set(indexed_packages) != set(expected):
            raise ValueError("index_scope_incomplete")
        for member in members:
            code = member["municipality_code"]
            if member.get("source_sha256") != indexed_packages[code]:
                raise ValueError("source_hash_mismatch")
            if type(member.get("source_sha256")) is not str or len(member["source_sha256"]) != 64:
                raise ValueError("invalid_source_hash")
            if type(member.get("total_layer_rows")) is not int or member["total_layer_rows"] < 0:
                raise ValueError("invalid_row_count")
        result = search(index, designation)
        if result["status"] == "no_match_in_fixture":
            return {**base, "status": "no_match_in_complete_synthetic_scope",
                    "national_coverage_verified": False, "scope_complete_within_fixture": True}
        return {**base, "status": result["status"],
                "scope_complete_within_fixture": True, "matches": result["matches"]}
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        # Fail closed. Never equate invalid/incomplete scope with a negative search hit.
        return {**base, "status": "blocked", "reason": str(exc),
                "scope_complete_within_fixture": False}
