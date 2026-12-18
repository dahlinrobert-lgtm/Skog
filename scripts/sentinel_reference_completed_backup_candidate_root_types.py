"""Reconcile observed prefix outcomes and classify root types, without accepting geometry."""
import json
import struct
import sys
from collections import Counter

from scripts import sentinel_reference_completed_backup_candidate_geometry_prefix as prefix

Error = prefix.Error
OBSERVED = {
    "2580": {"rows": 1028, "issues": {"root_not_2d_polygon": 393}, "envelopes": {"xy": 635}, "max_blob_bytes": 130723},
    "2582": {"rows": 1649, "issues": {"root_not_2d_polygon": 634}, "envelopes": {"xy": 1015}, "max_blob_bytes": 216226},
}
ROOT_NAMES = {3: "polygon_2d", 6: "multipolygon_2d", 1003: "polygon_z", 1006: "multipolygon_z",
              2003: "polygon_m", 2006: "multipolygon_m", 3003: "polygon_zm", 3006: "multipolygon_zm"}


def _category(kind, size, data):
    issue, _ = prefix._prefix(kind, size, data)
    if issue is None:
        return "prior_polygon_prefix_pass"
    if issue != "root_not_2d_polygon":
        return "other_prefix_issue"
    # The existing prefix check has already validated SRS, flags, envelope and
    # WKB byte order before returning this exact issue. Do not infer validity
    # from the root type or interpret its following count as a ring count.
    offset = 40 if ((data[3] >> 1) & 7) == 1 else 8
    root = struct.unpack_from(("<" if data[offset] else ">") + "I", data, offset + 1)[0]
    return ROOT_NAMES.get(root, "other_root_type")


def _records(rows, deadline):
    counts = {k: Counter() for k in prefix.TARGETS}

    def projected():
        for row in rows:
            municipality, value, _, marker, kind, size, data = row
            if (municipality in prefix.TARGETS and marker == 1
                    and prefix.written._status(value) == "written_window_mature"):
                counts[municipality][_category(kind, size, data)] += 1
            yield row

    result = prefix._records(projected(), deadline)
    if result["candidate_geometry_by_municipality"] != OBSERVED:
        raise Error("observed_candidate_prefix_census_mismatch")
    for municipality, group in OBSERVED.items():
        diag = counts[municipality]
        if (sum(diag.values()) != group["rows"]
                or diag["prior_polygon_prefix_pass"] != sum(group["envelopes"].values())
                or diag["other_prefix_issue"] != 0
                or sum(diag.values()) - diag["prior_polygon_prefix_pass"] != group["issues"]["root_not_2d_polygon"]):
            raise Error("candidate_root_type_reconciliation_failed")
    result["root_type_categories_by_municipality"] = counts
    return result


def _scan(path):
    return prefix._scan(path, records=_records)


def _inspect(path, census, copied, checksum, digest):
    return prefix._inspect(path, census, copied, checksum, digest, scan=_scan)


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    report = prefix.source._review(path, confirmed=True, inspect=_inspect)
    report.update({"status": "completed_backup_candidate_root_type_census_complete",
                   "feature_rows_read": report["national_rows_read"],
                   "geometry_values_read": "prefix_only", "full_wkb_decoded": False,
                   "geometry_header_census_verified": True,
                   "prior_geometry_prefix_census_reconciled": True,
                   "written_anchor_census_reconciled": True,
                   "root_type_census_verified": True, "geometry_verified": False,
                   "schema_conformance_verified": False, "topology_verified": False,
                   "date_values_read": True, "date_source_values_read": True,
                   "date_semantics_verified": False, "event_maturity_verified": False,
                   "geographic_containment_verified": False, "area_calculated": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-candidate-root-types":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_candidate_root_type_census_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
