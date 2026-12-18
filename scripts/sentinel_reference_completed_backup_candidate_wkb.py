"""Bounded local 2D Polygon/MultiPolygon structural census, not topology."""
import json
import math
import struct
import sys
import time
from collections import Counter

from scripts import sentinel_reference_completed_backup_candidate_root_types as root

prefix = root.prefix
Error = root.Error
OBSERVED_TYPES = {
    "2580": {"prior_polygon_prefix_pass": 635, "multipolygon_2d": 393},
    "2582": {"prior_polygon_prefix_pass": 1015, "multipolygon_2d": 634},
}
MAX_BLOB = 216226


def _decode(data, category, deadline):
    """Fixed-depth parser; no repair, coordinate output or topology claims."""
    if time.monotonic() > deadline:
        raise Error("candidate_wkb_deadline_denied")
    if type(data) is not bytes or len(data) > MAX_BLOB:
        raise Error("candidate_full_blob_budget_denied")
    if category not in ("prior_polygon_prefix_pass", "multipolygon_2d"):
        raise Error("candidate_root_type_not_supported")
    if root._category("blob", len(data), data[:49]) != category:
        raise Error("candidate_root_type_mismatch")
    has_xy = ((data[3] >> 1) & 7) == 1
    expected = struct.unpack_from(("<" if data[3] & 1 else ">") + "dddd", data, 8) if has_xy else None
    pos = 40 if has_xy else 8
    xmin = ymin = math.inf
    xmax = ymax = -math.inf
    rings = points = 0

    def read(fmt, order):
        nonlocal pos
        size = struct.calcsize(order + fmt)
        if pos + size > len(data):
            raise ValueError("truncated_wkb")
        out = struct.unpack_from(order + fmt, data, pos)
        pos += size
        return out

    def geom_type(want):
        bo, = read("B", "<")
        if bo not in (0, 1):
            raise ValueError("invalid_wkb_byte_order")
        order = "<" if bo else ">"
        kind, = read("I", order)
        if kind != want:
            raise ValueError("unexpected_wkb_type")
        return order

    def polygon(order):
        nonlocal pos, xmin, xmax, ymin, ymax, rings, points
        count, = read("I", order)
        if not count or count > (len(data) - pos) // 68:
            raise ValueError("ring_count_invalid")
        for _ in range(count):
            if time.monotonic() > deadline:
                raise Error("candidate_wkb_deadline_denied")
            n, = read("I", order)
            if n < 4 or n > (len(data) - pos) // 16:
                raise ValueError("ring_point_count_invalid")
            first = last = None
            end = pos + n * 16
            for x, y in struct.iter_unpack(order + "dd", memoryview(data)[pos:end]):
                if not math.isfinite(x) or not math.isfinite(y):
                    raise ValueError("nonfinite_coordinate")
                if first is None:
                    first = (x, y)
                last = (x, y)
                xmin, xmax = min(xmin, x), max(xmax, x)
                ymin, ymax = min(ymin, y), max(ymax, y)
            if first != last:
                raise ValueError("ring_not_closed")
            pos = end
            rings += 1
            points += n

    try:
        if category == "prior_polygon_prefix_pass":
            parts = 1
            polygon(geom_type(3))
        else:
            order = geom_type(6)
            parts, = read("I", order)
            if not parts or parts > (len(data) - pos) // 77:
                raise ValueError("polygon_count_invalid")
            for _ in range(parts):
                polygon(geom_type(3))
        if pos != len(data):
            raise ValueError("trailing_wkb_bytes")
        if expected is not None and (xmin, xmax, ymin, ymax) != expected:
            raise ValueError("envelope_coordinate_mismatch")
    except Error:
        raise
    except ValueError as exc:
        return str(exc), 0, 0, 0
    return None, parts, rings, points


def _records(rows, deadline):
    groups = {k: {"rows": 0, "issues": Counter(), "issues_by_type": Counter(),
                  "clean_by_type": Counter(), "envelopes": Counter(),
                  "polygon_parts_in_clean_rows": 0, "rings_in_clean_rows": 0,
                  "coordinate_pairs_in_clean_rows": 0} for k in prefix.TARGETS}

    def projected():
        for municipality, value, provenance, marker, kind, size, data in rows:
            if time.monotonic() > deadline:
                raise Error("candidate_wkb_deadline_denied")
            candidate = municipality in prefix.TARGETS and prefix.written._status(value) == "written_window_mature"
            if not candidate:
                if any(x is not None for x in (marker, kind, size, data)):
                    raise Error("out_of_scope_geometry_projection_denied")
                yield municipality, value, provenance, marker, kind, size, None
                continue
            if (marker != 1 or kind != "blob" or type(size) is not int
                    or type(data) is not bytes or size != len(data)
                    or size > MAX_BLOB or size > root.OBSERVED[municipality]["max_blob_bytes"]):
                raise Error("candidate_full_blob_projection_denied")
            group = groups[municipality]
            group["rows"] += 1
            if group["rows"] > root.OBSERVED[municipality]["rows"]:
                raise Error("candidate_count_mismatch")
            category = root._category(kind, size, data[:49])
            issue, parts, rings, points = _decode(data, category, deadline)
            group["envelopes"]["xy" if ((data[3] >> 1) & 7) == 1 else "absent"] += 1
            if issue:
                group["issues"][issue] += 1
                group["issues_by_type"][category] += 1
            else:
                group["clean_by_type"][category] += 1
                group["polygon_parts_in_clean_rows"] += parts
                group["rings_in_clean_rows"] += rings
                group["coordinate_pairs_in_clean_rows"] += points
            yield municipality, value, provenance, marker, kind, size, data[:49]

    result = root._records(projected(), deadline)
    if result["root_type_categories_by_municipality"] != OBSERVED_TYPES:
        raise Error("observed_candidate_root_type_census_mismatch")
    for municipality, group in groups.items():
        expected = OBSERVED_TYPES[municipality]
        if (group["rows"] != sum(expected.values())
                or group["clean_by_type"] + group["issues_by_type"] != expected
                or sum(group["issues"].values()) != sum(group["issues_by_type"].values())
                or sum(group["envelopes"].values()) != group["rows"]):
            raise Error("candidate_wkb_census_reconciliation_failed")
    issues = sum(sum(g["issues"].values()) for g in groups.values())
    result.update({"candidate_wkb_by_municipality": groups,
                   "geometry_structure_issue_rows": issues,
                   "geometry_structure_verified": issues == 0,
                   "full_wkb_decoded": issues == 0})
    return result


def _scan(path):
    return prefix._scan(path, records=_records, full_blob=True)


def _inspect(path, census, copied, checksum, digest):
    return prefix._inspect(path, census, copied, checksum, digest, scan=_scan)


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    report = prefix.source._review(path, confirmed=True, inspect=_inspect)
    report.update({"status": "completed_backup_candidate_wkb_structure_census_complete",
                   "feature_rows_read": report["national_rows_read"],
                   "geometry_values_read": "full_wkb", "geometry_header_census_verified": True,
                   "prior_geometry_prefix_census_reconciled": True,
                   "written_anchor_census_reconciled": True,
                   "prior_root_type_census_reconciled": True, "root_type_census_verified": True,
                   "geometry_verified": False, "schema_conformance_verified": False,
                   "topology_verified": False, "date_values_read": True, "date_source_values_read": True,
                   "date_semantics_verified": False, "event_maturity_verified": False,
                   "geographic_containment_verified": False, "area_calculated": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-candidate-wkb":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_candidate_wkb_census_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
