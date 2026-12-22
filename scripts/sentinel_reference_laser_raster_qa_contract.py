"""Offline normalized-raster QA rehearsal, not a TIFF/MRF decoder.

Closed synthetic generation-3 header, little-endian samples and synthetic
validity mask. No actual file, coordinates, provider mask mapping or evidence
of date/coverage/eligibility. All actual decisions remain HOLD.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_raster_qa_contract"}')
    raise SystemExit(2)

import hashlib
import json
import struct

MAX_SIDE = 64
MAX_PIXELS = 4096
_STATIC = {
    "synthetic_only": True, "product": "fixture_laser_skog",
    "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
    "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
    "mask_semantics": "fixture_0_invalid_1_valid",
}
_KEYS = set(_STATIC) | {"width", "height", "transform", "bounds"}


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_raster_qa_consistent": census is not None,
            "synthetic_pixel_census": census,
            "actual_format_verified": False, "actual_geometry_verified": False,
            "actual_pixel_semantics_verified": False, "actual_scan_dates_verified": False,
            "actual_coverage_verified": False, "actual_independent_validation_verified": False,
            "actual_provider_rights_verified": False, "owner_approval_verified": False,
            "listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "network_requests": 0}


def rehearse_raster_qa(header, payload, mask, receipt):
    """Check a tiny normalized raster and an exact synthetic byte receipt.

    Transform order is (x origin, x step, row rotation, y origin,
    column rotation, y step). Bounds order is west, south, east, north.
    All coordinates are artificial; actual pixel/date mapping is unverified.
    Masks are supplied fixture conventions, not an inference from COG.
    """
    if (type(header) is not dict or set(header) != _KEYS
            or any(type(header[k]) is not type(v) or header[k] != v
                   for k, v in _STATIC.items())):
        return _report("fixture_header_rejected")
    w, h = header["width"], header["height"]
    if (type(w) is not int or type(h) is not int or
            not 1 <= w <= MAX_SIDE or not 1 <= h <= MAX_SIDE or w * h > MAX_PIXELS):
        return _report("fixture_dimensions_rejected")
    t, b = header["transform"], header["bounds"]
    if (type(t) is not list or len(t) != 6 or
            type(b) is not list or len(b) != 4 or
            any(type(v) is not int or abs(v) > 10_000 for v in t + b)):
        return _report("fixture_grid_rejected")
    x, dx, rx, y, ry, dy = t
    if (dx, rx, ry, dy) != (1, 0, 0, -1) or b != [x, y - h, x + w, y]:
        return _report("fixture_grid_rejected")
    n = w * h
    if type(payload) is not bytes or len(payload) != 2 * n:
        return _report("fixture_sample_bytes_rejected")
    if type(mask) is not bytes or len(mask) != n or any(v not in (0, 1) for v in mask):
        return _report("fixture_mask_rejected")
    raw_header = json.dumps(header, sort_keys=True, ensure_ascii=True,
                            separators=(",", ":"), allow_nan=False).encode("ascii")
    expected = {"synthetic_only": True, "header_sha256": hashlib.sha256(raw_header).hexdigest(),
                "samples_sha256": hashlib.sha256(payload).hexdigest(),
                "mask_sha256": hashlib.sha256(mask).hexdigest()}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_raster_receipt_rejected")

    census = dict(total_pixels=n, masked_pixels=0, ambiguous_zero_pixels=0,
                  low_height_uncertain_pixels=0, usable_height_pixels=0)
    for (value,), valid in zip(struct.iter_unpack("<h", payload), mask):
        if not valid:
            census["masked_pixels"] += 1
        elif value < 0:
            # Unknown real provider negative/nodata semantics: no coercion.
            return _report("fixture_negative_unmasked_height_rejected")
        elif value == 0:
            census["ambiguous_zero_pixels"] += 1
        elif value < 5:
            census["low_height_uncertain_pixels"] += 1
        else:
            census["usable_height_pixels"] += 1
    # Successful structural QA can still have no usable observations.
    # Do not infer clearing, mean height, temporal change or usable coverage.
    return _report("synthetic_raster_qa_complete", census)
