"""Bounded candidate GeoPackage POLYGON prefix census; no complete WKB/topology."""
import json
import math
import sqlite3
import struct
import sys
import time
from collections import Counter

from scripts import sentinel_reference_completed_backup_written_anchor as written

base = written.base
prior = written.prior
source = written.source
Error = written.Error
MEMBER_BYTES, MEMBER_CRC, MEMBER_SHA = written.MEMBER_BYTES, written.MEMBER_CRC, written.MEMBER_SHA
TARGETS, MAX_SECONDS, MAX_VM_STEPS = written.TARGETS, written.MAX_SECONDS, written.MAX_VM_STEPS
MAX_BLOB = 64 * 1024**2
EXPECTED_CANDIDATES = {"2580": 1028, "2582": 1649}


def _prefix(kind, size, data):
    if kind != "blob" or type(size) is not int or type(data) is not bytes:
        return "missing_or_nonblob", None
    if size > MAX_BLOB:
        raise Error("candidate_geometry_blob_budget_denied")
    if size < 17 or len(data) != min(size, 49):
        return "short_prefix", None
    if data[:3] != b"GP\x00":
        return "gpkg_magic_or_version", None
    flags = data[3]
    indicator = (flags >> 1) & 7
    if flags & 0xE0 or indicator not in (0, 1):
        return "unsupported_header_flags", None
    if flags & 0x10:
        return "empty_flag", None
    endian = "<" if flags & 1 else ">"
    if struct.unpack_from(endian + "i", data, 4)[0] != 3006:
        return "header_srs_mismatch", None
    offset = 8
    if indicator == 1:
        if len(data) < 49:
            return "short_prefix", None
        bounds = struct.unpack_from(endian + "dddd", data, 8)
        if not all(math.isfinite(x) for x in bounds) or bounds[0] > bounds[1] or bounds[2] > bounds[3]:
            return "invalid_envelope", None
        offset = 40
    if len(data) < offset + 9 or data[offset] not in (0, 1):
        return "wkb_prefix_invalid", None
    order = "<" if data[offset] else ">"
    root, rings = struct.unpack_from(order + "II", data, offset + 1)
    if root != 3:
        return "root_not_2d_polygon", None
    if not rings or rings > (size - offset - 9) // 68:
        return "root_ring_count_invalid", None
    return None, "xy" if indicator == 1 else "absent"


def _records(rows, deadline):
    groups = {k: {"rows": 0, "issues": Counter(), "envelopes": Counter(),
                  "max_blob_bytes": 0} for k in TARGETS}

    def projected():
        for municipality, value, provenance, marker, kind, size, prefix in rows:
            if time.monotonic() > deadline:
                raise Error("candidate_geometry_deadline_denied")
            candidate = municipality in TARGETS and written._status(value) == "written_window_mature"
            if candidate:
                if marker != 1:
                    raise Error("candidate_geometry_projection_mismatch")
                group = groups[municipality]
                group["rows"] += 1
                if group["rows"] > EXPECTED_CANDIDATES[municipality]:
                    raise Error("candidate_count_mismatch")
                issue, envelope = _prefix(kind, size, prefix)
                if kind == "blob" and type(size) is int:
                    group["max_blob_bytes"] = max(group["max_blob_bytes"], size)
                if issue:
                    group["issues"][issue] += 1
                else:
                    group["envelopes"][envelope] += 1
            elif any(x is not None for x in (marker, kind, size, prefix)):
                raise Error("out_of_scope_geometry_projection_denied")
            yield municipality, value, provenance

    result = written._records(projected(), deadline)
    for k, g in groups.items():
        if g["rows"] != EXPECTED_CANDIDATES[k] or sum(g["issues"].values()) + sum(g["envelopes"].values()) != g["rows"]:
            raise Error("candidate_count_mismatch")
        for year, statuses in result["written_anchor_status_by_year_source"][k].items():
            for status, counts in statuses.items():
                expected_status = ("written_window_mature" if year in ("2022","2023","2024","2025")
                                   else "missing_or_unusable" if year == "unparseable_or_missing"
                                   else "outside_anchor_period")
                if status != expected_status and any(counts.values()):
                    raise Error("prior_written_anchor_census_mismatch")
    return {"national_rows_read": result["national_rows_read"],
            "candidate_geometry_by_municipality": groups,
            "candidate_rows_read": sum(g["rows"] for g in groups.values()),
            "geometry_header_issue_rows": sum(sum(g["issues"].values()) for g in groups.values())}


def _scan(path, *, records=None, full_blob=False):
    if full_blob and records is None:
        raise Error("full_geometry_consumer_required")
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&cache=private", uri=True, timeout=1)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        if (conn.execute("PRAGMA trusted_schema").fetchone() != (0,)
                or conn.execute("PRAGMA query_only").fetchone() != (1,)):
            raise Error("sqlite_readonly_policy_unavailable")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_BLOB + 1024**2)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 8192)
        conn.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        deadline = time.monotonic() + MAX_SECONDS
        steps = 0

        def progress():
            nonlocal steps
            steps += 1000
            return int(steps > MAX_VM_STEPS or time.monotonic() > deadline)

        def authorizer(action, a, b, database, trigger):
            if trigger is not None:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if (action == sqlite3.SQLITE_READ and database == "main" and a == source.TABLE
                    and b in ("Kommunnr", "Avvdatum", "KallaDatum", "geom")):
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and b in ("typeof", "length", "substr"):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_progress_handler(progress, 1000)
        conn.set_authorizer(authorizer)
        # Prefix columns are evaluated only for exact target and written-day candidates.
        # Python independently checks the projection against the reviewed window policy.
        target = '"Kommunnr" COLLATE BINARY IN (?, ?)'
        candidate = target + " AND typeof(Avvdatum)='text' AND substr(Avvdatum,1,10) COLLATE BINARY BETWEEN '2022-01-01' AND '2025-12-22'"
        columns = ['"Kommunnr"', f'CASE WHEN {target} THEN Avvdatum END',
                   f'CASE WHEN {target} THEN KallaDatum END']
        geometry = ("CASE WHEN typeof(geom)='blob' AND length(geom)<=216226 THEN geom END"
                    if full_blob else "CASE WHEN typeof(geom)='blob' THEN substr(geom,1,49) END")
        columns += [f'CASE WHEN {candidate} THEN {value} END' for value in
                    ("1", "typeof(geom)", "length(geom)",
                     geometry)]
        rows = conn.execute('SELECT ' + ','.join(columns) + ' FROM main."UtfordAvverkningYta"',
                            TARGETS * 6)
        return (records or _records)(rows, deadline)
    finally:
        conn.close()


def _inspect(path, census, copied, checksum, digest, *, scan=None):
    if (copied, checksum, digest) != (MEMBER_BYTES, MEMBER_CRC, MEMBER_SHA):
        raise Error("observed_member_pin_mismatch")
    feature, = census["feature_tables"]
    fields = {col["name"]: col["declared_type"] for col in feature["columns"]}
    if (census["gpkg_user_version"] != 10400 or census["feature_columns_total"] != 20
            or census["other_contents_count"] != 0
            or feature["geometry_type"] != "POLYGON" or feature["geometry_column"] != "geom"
            or feature["z"] != 0 or feature["m"] != 0
            or fields.get("Kommunnr") != "TEXT(4)" or fields.get("Avvdatum") != "DATETIME"
            or fields.get("KallaDatum") != "TEXT(50)"):
        raise Error("observed_schema_pin_mismatch")
    print('{"status":"local_progress","phase":"bounded_candidate_geometry_prefix"}', flush=True)
    return (scan or _scan)(path)


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    report = source._review(path, confirmed=True, inspect=_inspect)
    report.update({"status": "completed_backup_candidate_geometry_prefix_census_complete",
                   "feature_rows_read": report["national_rows_read"],
                   "date_values_read": True, "date_source_values_read": True,
                   "written_anchor_census_reconciled": True,
                   "geometry_values_read": "prefix_only", "geometry_header_census_verified": True,
                   "full_wkb_decoded": False, "geometry_verified": False,
                   "date_semantics_verified": False, "geographic_containment_verified": False,
                   "event_maturity_verified": False, "area_calculated": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-candidate-geometry-prefix":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_candidate_geometry_prefix_census_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
