"""Owner-reported structural census reconciliation and synthetic topology controls.

No native imports, real-data topology adapter, CLI, or execution authorization.
"""
from collections import Counter
from dataclasses import dataclass
import hashlib
import struct

ARCHIVE_SHA = "029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5"
MEMBER_SHA = "bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558"
# Polygon, MultiPolygon, parts, rings, coordinates, max blob bytes.
OBSERVED = {"2580": (635, 393, 1716, 2539, 720060, 130723),
            "2582": (1015, 634, 2914, 4661, 1446026, 216226)}


def _exact(value, expected):
    """JSON-like equality without bool/int or float/int equivalence."""
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return value.keys() == expected.keys() and all(_exact(value[k], v) for k, v in expected.items())
    return value == expected


def reconcile_owner_census(report):
    """Check selected published aggregate fields, not source authenticity."""
    if type(report) is not dict:
        raise ValueError("invalid_census")
    expected = {
        "status": "completed_backup_candidate_wkb_structure_census_complete",
        "sha256": ARCHIVE_SHA, "member_sha256": MEMBER_SHA,
        "archive_bytes": 2690834814, "member_bytes_read": 7546355712,
        "member_crc32": "b511bb82", "gpkg_member_crc_verified": True,
        "national_rows_read": 1385498, "feature_rows_read": 1385498,
        "candidate_rows_read": 2677, "geometry_header_issue_rows": 1027,
        "geometry_structure_issue_rows": 0, "geometry_structure_verified": True,
        "full_wkb_decoded": True, "geometry_values_read": "full_wkb",
        "prior_geometry_prefix_census_reconciled": True,
        "prior_root_type_census_reconciled": True, "written_anchor_census_reconciled": True,
        "original_file_preserved": True, "two_local_hash_reads_equal": True,
        "temporary_cleanup_complete": True, "network_requests": 0, "azure_writes": 0,
        "geometry_verified": False, "schema_conformance_verified": False,
        "topology_verified": False, "geographic_containment_verified": False,
        "actual_reference_verified": False, "actual_selection_verified": False,
        "model_evaluation_authorized": False, "customer_publication": False,
        "assets_requested": False, "area_calculated": False,
    }
    groups, headers, roots = {}, {}, {}
    for k, (p, m, parts, rings, points, max_blob) in OBSERVED.items():
        types = {"prior_polygon_prefix_pass": p, "multipolygon_2d": m}
        groups[k] = {"rows": p + m, "clean_by_type": types, "issues": {}, "issues_by_type": {},
                     "envelopes": {"xy": p + m}, "polygon_parts_in_clean_rows": parts,
                     "rings_in_clean_rows": rings, "coordinate_pairs_in_clean_rows": points}
        headers[k] = {"rows": p + m, "envelopes": {"xy": p},
                      "issues": {"root_not_2d_polygon": m}, "max_blob_bytes": max_blob}
        roots[k] = types
    expected.update(candidate_wkb_by_municipality=groups,
                    candidate_geometry_by_municipality=headers,
                    root_type_categories_by_municipality=roots)
    if any(not _exact(report.get(k), v) for k, v in expected.items()):
        raise ValueError("owner_census_pin_mismatch")
    return {"owner_report_reconciled": True, "candidate_rows": 2677,
            "polygon_parts": 4630, "rings": 7200, "coordinate_pairs": 2166086,
            "original_independently_accessed": False, "topology_verified": False,
            "actual_selection_verified": False, "native_execution_authorized": False}


def _polygon(points):
    return struct.pack("<BIII", 1, 3, 1, len(points)) + b"".join(struct.pack("<dd", *p) for p in points)


def _square(x):
    return _polygon(((x, 0), (x+2, 0), (x+2, 2), (x, 2), (x, 0)))


def _multi(*parts):
    return struct.pack("<BII", 1, 6, len(parts)) + b"".join(parts)


@dataclass(frozen=True)
class Fixture:
    token: str
    wkb: bytes
    geometry_type: str
    expected_valid: bool


def fixtures():
    """Frozen fictional coordinates, never derived from real source geometry."""
    return (
        Fixture("polygon_simple", _square(0), "Polygon", True),
        Fixture("polygon_bowtie", _polygon(((0,0),(2,2),(0,2),(2,0),(0,0))), "Polygon", False),
        Fixture("multi_separate", _multi(_square(0), _square(4)), "MultiPolygon", True),
        Fixture("multi_overlap", _multi(_square(0), _square(1)), "MultiPolygon", False),
    )


@dataclass(frozen=True)
class SyntheticOutcome:
    token: str
    wkb_sha256: str
    status: str
    geometry_type: str | None
    empty: bool | None
    valid: bool | None


def review_synthetic_outcomes(outcomes, *, confirm_synthetic=False):
    """Reconcile simulated engine responses; no actual engine is called."""
    if confirm_synthetic is not True:
        raise ValueError("synthetic_confirmation_required")
    expected = {f.token: f for f in fixtures()}
    if type(outcomes) is not tuple or len(outcomes) != len(expected):
        raise ValueError("synthetic_coverage_mismatch")
    seen, counts = set(), Counter()
    mismatches = 0
    for result in outcomes:
        if type(result) is not SyntheticOutcome or type(result.token) is not str:
            raise ValueError("synthetic_outcome_invalid")
        fixture = expected.get(result.token)
        if fixture is None or result.token in seen:
            raise ValueError("synthetic_coverage_mismatch")
        seen.add(result.token)
        if (type(result.wkb_sha256) is not str
                or result.wkb_sha256 != hashlib.sha256(fixture.wkb).hexdigest()):
            raise ValueError("synthetic_wkb_identity_mismatch")
        if result.status == "engine_failure":
            if any(v is not None for v in (result.geometry_type, result.empty, result.valid)):
                raise ValueError("synthetic_outcome_invalid")
            category = "engine_failure"
        elif result.status == "decoded":
            if (type(result.geometry_type) is not str or result.geometry_type != fixture.geometry_type
                    or type(result.empty) is not bool or type(result.valid) is not bool):
                raise ValueError("synthetic_outcome_invalid")
            category = "empty" if result.empty else ("valid" if result.valid else "invalid")
        else:
            raise ValueError("synthetic_outcome_invalid")
        counts[category] += 1
        if category != ("valid" if fixture.expected_valid else "invalid"):
            mismatches += 1
    return {"fixture_count": len(expected), "synthetic_outcome_counts": dict(counts),
            "fixture_expectation_mismatches": mismatches,
            "synthetic_expectations_met": mismatches == 0,
            "actual_engine_executed": False, "native_execution_authorized": False,
            "topology_verified": False, "actual_selection_verified": False}
