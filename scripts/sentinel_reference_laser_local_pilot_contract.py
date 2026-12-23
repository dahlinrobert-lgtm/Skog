"""One-cell, one-whole-object local-first pilot rehearsal, not acquisition.

Artificial local integer geometry and byte/time limits; no actual Luleå
coordinates, provider directory, transfer, format decoding or approval.
Reuse the closed source and complete listing/name-selection boundaries.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_local_pilot_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_source_scope_contract as source
from . import sentinel_reference_laser_archive_selection_contract as selection
from . import sentinel_reference_laser_ftps_inventory_contract as inventory
from . import sentinel_reference_laser_scan_date_contract as scan

# Deliberately tiny invented limits; not a proposed real transfer budget.
MAX_BYTES = 65536
MAX_OBJECT_PIXELS = 4096
MAX_SECONDS = 30
_INTENT_STATIC = {
    "synthetic_only": True, "scope": "fixture-local-first-single-cell",
    "generation": "fixture-g3-cog-v1", "cell": "fixture_index_a",
    "format": "fixture_g3_cog", "target": "fixture_local_staging_only",
}
_MAPPING_STATIC = {
    "synthetic_only": True, "cell": "fixture_index_a",
    "generation": "fixture-g3-cog-v1", "format": "fixture_g3_cog",
    "whole_object": True, "self_contained": True,
    "mapping_census_complete": True,
}


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_local_pilot_consistent": census is not None,
            "synthetic_local_pilot_census": census,
            "actual_cell_verified": False, "actual_delivery_extent_verified": False,
            "actual_object_format_verified": False, "actual_listing_verified": False,
            "actual_scan_dates_verified": False, "actual_pixel_dates_verified": False,
            "actual_capacity_verified": False, "actual_rights_verified": False,
            "actual_independent_validation_verified": False,
            "owner_approval_verified": False, "listing_authorized": False,
            "download_authorized": False, "storage_write_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def _exact(value, static, extra):
    return (type(value) is dict and set(value) == set(static) | set(extra)
            and all(type(value[k]) is type(v) and value[k] == v for k, v in static.items()))


def _bounds(value):
    return (type(value) is list and len(value) == 4
            and all(type(x) is int and -64 <= x <= 64 for x in value)
            and value[0] < value[2] and value[1] < value[3])


def _bounded_int(value, maximum):
    return type(value) is int and 1 <= value <= maximum


def rehearse_local_pilot(source_plan, intent, mappings, transcript, receipt):
    """Bind one artificial cell to one independently specified entire object.

    A complete mapping flag is only fixture input. Bounds of the index cell
    never determine object bounds, file size, acquisition day or coverage.
    Multiple candidate days remain candidates, even when only one is listed.
    """
    if source.rehearse_source_scope(source_plan)["synthetic_source_scope_consistent"] is not True:
        return _report("fixture_source_scope_required")
    if (not _exact(intent, _INTENT_STATIC, {"cell_bounds", "max_transfer_bytes",
                                           "max_object_pixels", "max_transfer_seconds"})
            or not _bounds(intent["cell_bounds"])
            or not _bounded_int(intent["max_transfer_bytes"], MAX_BYTES)
            or not _bounded_int(intent["max_object_pixels"], MAX_OBJECT_PIXELS)
            or not _bounded_int(intent["max_transfer_seconds"], MAX_SECONDS)):
        return _report("fixture_pilot_intent_rejected")
    # Only one explicit mapping for the nominated fixture cell, no ranking,
    # fallback, stitching, partial-object transfer or reliance on a filename.
    if type(mappings) is not list or len(mappings) != 1:
        return _report("fixture_unambiguous_single_mapping_required")
    row = mappings[0]
    if (not _exact(row, _MAPPING_STATIC, {"name", "object_bounds", "declared_bytes", "scan_days"})
            or not _bounds(row["object_bounds"])
            or not _bounded_int(row["declared_bytes"], MAX_BYTES)):
        return _report("fixture_object_mapping_rejected")
    days = row["scan_days"]
    if (type(days) is not list or not 1 <= len(days) <= scan.MAX_DATES
            or not all(scan._day(d) for d in days) or days != sorted(set(days))):
        return _report("fixture_scan_candidates_rejected")
    name = row["name"]
    # Fixed artificial object identifiers, never a provider filename or path.
    if type(name) is not str or name not in ("fixture-object-a.tif", "fixture-object-b.tif"):
        return _report("fixture_object_identity_rejected")
    cell, obj = intent["cell_bounds"], row["object_bounds"]
    if not (obj[0] <= cell[0] < cell[2] <= obj[2] and obj[1] <= cell[1] < cell[3] <= obj[3]):
        return _report("fixture_object_does_not_cover_cell")
    area = (obj[2] - obj[0]) * (obj[3] - obj[1])
    if area > intent["max_object_pixels"]:
        return _report("fixture_whole_object_area_budget")
    try:
        # Existing selection validates the complete bounded listing, including
        # unselected rows; exact listed size is separate from geometry.
        selected_sha, selected = selection._selection(transcript, intent["generation"], [name])
    except inventory.Stop:
        return _report("fixture_listing_or_selection_rejected")
    size, _modified = selected[name]
    if size != row["declared_bytes"]:
        return _report("fixture_listed_size_mismatch")
    if size > intent["max_transfer_bytes"]:
        return _report("fixture_full_transfer_budget")
    expected = {"synthetic_only": True, "source_scope_sha256": _hash(source_plan),
                "intent_sha256": _hash(intent), "mapping_sha256": _hash(mappings),
                "selection_sha256": selected_sha}
    if not _exact(receipt, expected, set()):
        return _report("fixture_pilot_receipt_rejected")
    return _report("synthetic_local_pilot_complete", {
        "metadata_cells": 1, "whole_objects": 1,
        "cell_fixture_pixels": (cell[2] - cell[0]) * (cell[3] - cell[1]),
        "object_fixture_pixels": area, "declared_transfer_bytes": size,
        "scan_candidate_days": len(days), "pixel_dates_resolved": 0,
        "fixture_transfer_seconds_ceiling": intent["max_transfer_seconds"],
    })
