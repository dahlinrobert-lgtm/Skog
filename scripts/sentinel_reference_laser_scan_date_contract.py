"""Inert scan-date association rehearsal on an artificial normalized raster.

Index cells describe candidate dates; never infer a delivery footprint or
pixel date from a cell, publication year, filename, or latest date. The
separate per-pixel associations are invented evidence, not provider proof.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_scan_date_contract"}')
    raise SystemExit(2)

from datetime import date
import hashlib
import json
import struct
from . import sentinel_reference_laser_raster_qa_contract as raster

# Fixed artificial dates and cell identifiers; not actual catalogue bounds.
FIRST_DAY = date(2025, 1, 1)
AS_OF = date(2026, 12, 22)
CELLS = ("fixture_index_a", "fixture_index_b", "fixture_index_c", "fixture_index_d")
MAX_DATES = 8


def _day(value):
    if (type(value) is not str or len(value) != 10 or
            value[4] != "-" or value[7] != "-" or
            any(c not in "0123456789" for c in value[:4] + value[5:7] + value[8:])):
        return False
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return False
    return FIRST_DAY <= parsed <= AS_OF


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_scan_date_consistent": census is not None,
            "synthetic_date_census": census,
            "actual_scan_dates_verified": False, "actual_pixel_date_link_verified": False,
            "actual_index_geometry_verified": False, "actual_delivery_extent_verified": False,
            "actual_temporal_alignment_verified": False, "actual_independent_validation_verified": False,
            "actual_provider_rights_verified": False, "owner_approval_verified": False,
            "listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "network_requests": 0}


def rehearse_scan_dates(header, payload, mask, raster_receipt, index_rows, associations, receipt):
    """Compose normalized raster QA with closed artificial date associations.

    Exactly one assignment slot per sample in row-major order. Excluded
    samples must have None; usable samples need an explicit fixture cell and
    acquisition day (even if that cell lists only one candidate date).
    No interpolation, default date, raster extent inference or date label.
    """
    qa = raster.rehearse_raster_qa(header, payload, mask, raster_receipt)
    if qa["synthetic_raster_qa_consistent"] is not True:
        return _report("fixture_raster_qa_required")
    pixels = qa["synthetic_pixel_census"]
    if not pixels["usable_height_pixels"]:
        return _report("fixture_no_usable_height")
    if type(index_rows) is not list or not 1 <= len(index_rows) <= len(CELLS):
        return _report("fixture_index_rows_rejected")
    index = {}
    for row in index_rows:
        if (type(row) is not dict or set(row) != {"cell", "scan_days"}
                or type(row["cell"]) is not str or row["cell"] not in CELLS
                or row["cell"] in index):
            return _report("fixture_index_identity_rejected")
        days = row["scan_days"]
        if (type(days) is not list or not 1 <= len(days) <= MAX_DATES
                or not all(_day(d) for d in days) or days != sorted(set(days))):
            return _report("fixture_index_days_rejected")
        index[row["cell"]] = days
    if type(associations) is not list or len(associations) != pixels["total_pixels"]:
        return _report("fixture_association_count_rejected")
    used, linked_days = set(), set()
    linked = multiple_candidates = 0
    for (sample,), valid, association in zip(struct.iter_unpack("<h", payload), mask, associations):
        if not valid or sample < 5:
            if association is not None:
                return _report("fixture_excluded_pixel_association_rejected")
            continue
        if association is None:
            return _report("fixture_pixel_date_link_missing")
        if (type(association) is not dict or set(association) != {"cell", "acquisition_day"}
                or type(association["cell"]) is not str or association["cell"] not in index):
            return _report("fixture_pixel_cell_rejected")
        cell = association["cell"]
        day = association["acquisition_day"]
        if day is None:
            return _report("fixture_ambiguous_pixel_date" if len(index[cell]) > 1
                           else "fixture_pixel_date_link_missing")
        if not _day(day) or day not in index[cell]:
            return _report("fixture_pixel_day_conflict")
        used.add(cell)
        linked_days.add(day)
        linked += 1
        multiple_candidates += int(len(index[cell]) > 1)
    if used != set(index) or linked != pixels["usable_height_pixels"]:
        return _report("fixture_index_or_denominator_mismatch")
    expected = {"synthetic_only": True, "raster_receipt_sha256": _hash(raster_receipt),
                "index_rows_sha256": _hash(index_rows), "associations_sha256": _hash(associations)}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_scan_date_receipt_rejected")
    return _report("synthetic_scan_date_complete",
                   {"total_pixels": pixels["total_pixels"], "linked_pixels": linked,
                    "excluded_pixels": pixels["total_pixels"] - linked,
                    "linked_index_cells": len(used), "distinct_linked_days": len(linked_days),
                    "linked_pixels_in_multi_date_cells": multiple_candidates})
