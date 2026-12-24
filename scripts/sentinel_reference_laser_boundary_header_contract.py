"""Bounded GeoPackage header/root screen for a future private 2580 review.

No database/file access, native GIS, WKB body traversal or topology.
See OGC GeoPackage 1.4 section 2.1.3.1.1 and table 5.
The caller must separately establish source/row custody and authorization.
An accepted screen is not acceptance of the polygon, envelope or real geography.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_boundary_header_contract"}')
    raise SystemExit(2)

import math
import struct
from hashlib import sha256

# Existing documented 2025 GPKG size; not a new file-size observation.
MAX_GEOMETRY_BYTES = 10981376
MAX_PARTS = 100000


def _report(reason, summary=None):
    return {"decision": "HOLD", "reason": reason,
            "header_screen_consistent": summary is not None, "header_summary": summary,
            "actual_source_verified": False, "actual_municipality_verified": False,
            "actual_geometry_validated": False, "actual_envelope_verified": False,
            "actual_coverage_verified": False, "actual_runtime_verified": False,
            "actual_cell_selected": False, "owner_approval_verified": False,
            "geometry_read_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "customer_release_authorized": False,
            "network_requests": 0}


def screen_boundary_header(prefix, total_geometry_bytes):
    """Screen exactly standard header plus nine WKB root bytes.

    Header and root WKB have independent byte-order flags. Accept 2D/no
    envelope or 2D XY envelope, EPSG:3006, nonempty flag and MultiPolygon
    root type 6. The root count is only a declaration, not a feature census.
    Deliberately never read ring/vertex bytes, validate topology, or infer area.
    """
    if (type(prefix) is not bytes or len(prefix) not in (17, 49)
            or type(total_geometry_bytes) is not int
            or not len(prefix) < total_geometry_bytes <= MAX_GEOMETRY_BYTES):
        return _report("boundary_prefix_or_size_rejected")
    if prefix[:3] != b"GP\x00":
        return _report("boundary_magic_or_version_rejected")
    flags = prefix[3]
    if flags & 0xF0:
        return _report("boundary_reserved_extended_or_empty_flag_rejected")
    envelope_code = (flags >> 1) & 7
    if envelope_code not in (0, 1):
        return _report("boundary_non_2d_envelope_rejected")
    offset = 8 + 32 * envelope_code
    if len(prefix) != offset + 9:
        return _report("boundary_prefix_extent_rejected")
    header_order = "<" if flags & 1 else ">"
    if struct.unpack_from(header_order + "i", prefix, 4)[0] != 3006:
        return _report("boundary_srs_rejected")
    if envelope_code:
        x1, x2, y1, y2 = struct.unpack_from(header_order + "4d", prefix, 8)
        # Conservative engineering plausibility screen, not proof of coverage.
        if (not all(math.isfinite(x) for x in (x1, x2, y1, y2))
                or not (0 <= x1 < x2 <= 1500000 and 6000000 <= y1 < y2 <= 8000000)):
            return _report("boundary_envelope_plausibility_rejected")
    wkb_flag = prefix[offset]
    if wkb_flag not in (0, 1):
        return _report("boundary_wkb_endian_rejected")
    root_order = "<" if wkb_flag else ">"
    root_type, parts = struct.unpack_from(root_order + "II", prefix, offset + 1)
    if root_type != 6:
        return _report("boundary_wkb_root_type_rejected")
    # Even an empty polygon record needs byte order, type and ring count.
    # This is only a necessary size bound, not parsing or validation.
    if not 1 <= parts <= min(MAX_PARTS, (total_geometry_bytes - len(prefix)) // 9):
        return _report("boundary_declared_part_count_rejected")
    return _report("boundary_header_screen_complete", {
        "prefix_bytes": len(prefix), "declared_geometry_bytes": total_geometry_bytes,
        "declared_srs": 3006, "declared_wkb_root_type": "MultiPolygon",
        "declared_parts": parts, "xy_envelope_present": bool(envelope_code),
        "header_byte_order": "little" if flags & 1 else "big",
        "root_byte_order": "little" if wkb_flag else "big",
        "prefix_sha256": sha256(prefix).hexdigest(),
        "wkb_body_read": False, "coordinates_reported": False})
