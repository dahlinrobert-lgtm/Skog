"""Inert common-grid and temporal-support rehearsal, not a resampler.

Invented EPSG:3006 grids only, using 1 m laser and 10 m normalized Sentinel
cells. No imagery, CRS transform, reflectance, event inference or actual QA.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_laser_sentinel_overlap_contract"}')
    raise SystemExit(2)

import hashlib
import json
import struct
from . import sentinel_reference_laser_scan_date_contract as scan

MAX_COARSE_SIDE = 8
_FIXED = {"synthetic_only": True, "product": "fixture_sentinel_common_grid",
          "epsg": 3006, "mask_semantics": "fixture_0_invalid_1_valid"}
_KEYS = set(_FIXED) | {"width", "height", "transform", "bounds", "before_day", "after_day"}


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_overlap_consistent": census is not None, "synthetic_overlap_census": census,
            "actual_common_grid_verified": False, "actual_coverage_verified": False,
            "actual_temporal_alignment_verified": False, "actual_pixel_values_verified": False,
            "actual_change_verified": False, "actual_independent_validation_verified": False,
            "actual_provider_rights_verified": False, "owner_approval_verified": False,
            "listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "network_requests": 0}


def rehearse_overlap(header, payload, mask, raster_receipt, index_rows, associations,
                     scan_receipt, coarse, before_mask, after_mask, receipt):
    """Count support; no resampling values and no inference of forest change.

    Each fine cell lies wholly in one coarse cell or outside the normalized
    grid, by integer edges. Count geometric overlap before applying masks.
    A usable laser date strictly inside the invented two-observation bracket
    is eligible support, not an event date. Require all 100 fine cells for
    the artificial full-support category; not a production threshold.
    """
    dates = scan.rehearse_scan_dates(header, payload, mask, raster_receipt,
                                     index_rows, associations, scan_receipt)
    if dates["synthetic_scan_date_consistent"] is not True:
        return _report("fixture_scan_date_required")
    if (type(coarse) is not dict or set(coarse) != _KEYS or
            any(type(coarse[k]) is not type(v) or coarse[k] != v for k, v in _FIXED.items())):
        return _report("fixture_coarse_header_rejected")
    w, h = coarse["width"], coarse["height"]
    if (type(w) is not int or type(h) is not int or
            not 1 <= w <= MAX_COARSE_SIDE or not 1 <= h <= MAX_COARSE_SIDE):
        return _report("fixture_coarse_dimensions_rejected")
    t, b = coarse["transform"], coarse["bounds"]
    if (type(t) is not list or len(t) != 6 or type(b) is not list or len(b) != 4
            or any(type(v) is not int or abs(v) > 10_000 for v in t + b)):
        return _report("fixture_coarse_grid_rejected")
    cx, dx, rx, cy, ry, dy = t
    if (dx, rx, ry, dy) != (10, 0, 0, -10) or b != [cx, cy - 10*h, cx + 10*w, cy]:
        return _report("fixture_coarse_grid_rejected")
    before, after = coarse["before_day"], coarse["after_day"]
    if not scan._day(before) or not scan._day(after) or not before < after:
        return _report("fixture_observation_bracket_rejected")
    n = w*h
    if any(type(m) is not bytes or len(m) != n or any(v not in (0, 1) for v in m)
           for m in (before_mask, after_mask)):
        return _report("fixture_coarse_masks_rejected")
    expected = {"synthetic_only": True, "scan_receipt_sha256": _hash(scan_receipt),
                "coarse_header_sha256": _hash(coarse),
                "before_mask_sha256": hashlib.sha256(before_mask).hexdigest(),
                "after_mask_sha256": hashlib.sha256(after_mask).hexdigest()}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_overlap_receipt_rejected")

    footprint = [0]*n
    support = [0]*n
    pair_masked = laser_excluded = temporal_excluded = outside = 0
    fw = header["width"]
    fx, _, _, fy, _, _ = header["transform"]
    for i, ((value,), valid, association) in enumerate(zip(struct.iter_unpack("<h", payload),
                                                            mask, associations)):
        row, col = divmod(i, fw)
        j = (fx + col - cx)//10
        k = (cy - fy + row)//10
        if not (0 <= j < w and 0 <= k < h):
            outside += 1
            continue
        p = k*w + j
        footprint[p] += 1
        if not before_mask[p] or not after_mask[p]:
            pair_masked += 1
        elif not valid or value < 5:
            laser_excluded += 1
        elif not before < association["acquisition_day"] < after:
            temporal_excluded += 1
        else:
            support[p] += 1
    overlap = sum(footprint)
    supported = sum(support)
    if (overlap + outside != header["width"]*header["height"]
            or supported + pair_masked + laser_excluded + temporal_excluded != overlap
            or any(not 0 <= s <= f <= 100 for s, f in zip(support, footprint))):
        return _report("fixture_overlap_denominator_rejected")
    return _report("synthetic_overlap_complete", {
        "coarse_cells": n, "full_footprint_cells": footprint.count(100),
        "partial_footprint_cells": sum(0 < f < 100 for f in footprint),
        "no_overlap_cells": footprint.count(0), "full_support_cells": support.count(100),
        "overlap_fine_pixels": overlap, "uncovered_coarse_area_m2": n*100-overlap,
        "laser_pixels_outside_common_grid": outside, "pair_masked_overlap_pixels": pair_masked,
        "laser_excluded_overlap_pixels": laser_excluded,
        "temporal_excluded_overlap_pixels": temporal_excluded, "supported_overlap_pixels": supported})
