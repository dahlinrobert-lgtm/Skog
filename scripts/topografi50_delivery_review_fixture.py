"""Offline, synthetic normalized delivery-review contract.

NOT the supplier's uttag.json schema. No path, URL, credentials, source
adapter, retrieval, order, file access or production authorization.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

MAX_REVIEW_BYTES = 16 * 1024
# Exercise limits only. These are NOT a real delivery resource decision.
MAX_FIXTURE_RESOURCE_BYTES = 8 * 1024 * 1024
MAX_FIXTURE_MEMBERS = 128

SCOPE = {
    "fixture_only": True,
    "contract_version": 1,
    "product": "Topografi 50",
    "document_version": "2026.05",
    "geographic_scope": "county",
    "county_code": "25",
    "delivery_kind": "one_time",
    "format": "GeoPackage",
    "crs": 3006,
    "license_declared": "CC0",
    "theme": "mark",
}
NUMERIC_FIELDS = {
    "archive_exact_bytes", "planned_expanded_ceiling_bytes",
    "planned_member_ceiling",
}


class ReviewError(ValueError):
    """Fixed diagnostic only; no untrusted source data in error text."""


@dataclass(frozen=True)
class FixtureBudget:
    archive_bytes: int
    expanded_bytes: int
    scratch_bytes: int
    members: int


def _positive_int(value, limit):
    return type(value) is int and 0 < value <= limit


def _strict_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ReviewError("review_invalid")
        result[key] = value
    return result


def _reject_constant(_value):
    raise ReviewError("review_invalid")


def review_fixture(raw: bytes, expected_sha256: str, budget: FixtureBudget):
    """Compare one invented, normalized review record with separate fixture limits.

    The hash pins the synthetic review bytes, NOT a ZIP or supplier attestation.
    Expanded/member ceilings are plans, NOT measured ZIP directory evidence.
    A pass never authorizes or attempts retrieval or confirms a real delivery.
    """
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_REVIEW_BYTES:
        raise ReviewError("review_size")
    if type(expected_sha256) is not str or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ReviewError("review_digest")
    if type(budget) is not FixtureBudget or not all((
        _positive_int(budget.archive_bytes, MAX_FIXTURE_RESOURCE_BYTES),
        _positive_int(budget.expanded_bytes, MAX_FIXTURE_RESOURCE_BYTES),
        _positive_int(budget.scratch_bytes, MAX_FIXTURE_RESOURCE_BYTES),
        _positive_int(budget.members, MAX_FIXTURE_MEMBERS),
    )):
        raise ReviewError("fixture_budget_invalid")
    try:
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=_strict_object,
                            parse_constant=_reject_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise ReviewError("review_invalid") from None
    if type(record) is not dict or set(record) != set(SCOPE) | NUMERIC_FIELDS:
        raise ReviewError("review_invalid")
    if any(type(record[k]) is not type(v) or record[k] != v for k, v in SCOPE.items()):
        raise ReviewError("fixture_scope_denied")
    archive, expanded, members = (record[k] for k in (
        "archive_exact_bytes", "planned_expanded_ceiling_bytes", "planned_member_ceiling"))
    if not (_positive_int(archive, MAX_FIXTURE_RESOURCE_BYTES)
            and _positive_int(expanded, MAX_FIXTURE_RESOURCE_BYTES)
            and _positive_int(members, MAX_FIXTURE_MEMBERS)):
        raise ReviewError("review_sizes_invalid")
    if archive > budget.archive_bytes:
        raise ReviewError("archive_budget_exceeded")
    if expanded > budget.expanded_bytes:
        raise ReviewError("expanded_budget_exceeded")
    if members > budget.members:
        raise ReviewError("member_budget_exceeded")
    # Simultaneous ZIP + expanded bytes; this is only an arithmetic lower
    # bound for fixture planning, not measured disk usage or a real budget.
    if archive + expanded > budget.scratch_bytes:
        raise ReviewError("scratch_budget_exceeded")
    return {
        "status": "synthetic_delivery_review_complete",
        "scope_checked": True,
        "review_digest_checked": True,
        "fixture_budget_checked": True,
        "real_delivery_verified": False,
        "supplier_checksum_verified": False,
        "actual_archive_inspected": False,
        "commercial_rights_verified": False,
        "download_authorized": False,
        "customer_publication": False,
    }
