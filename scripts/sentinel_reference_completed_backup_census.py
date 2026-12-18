"""Bounded aggregate municipality and date representation census.

Reads only the two allowed attributes, no feature identifiers or geometry
values. Date-year buckets describe stored representations, not harvest truth.
"""
from datetime import date, datetime
import json
import re
import sqlite3
import sys
import time

from scripts import sentinel_reference_completed_backup_schema as source

Error = source.Error
MEMBER_BYTES = 7546355712
MEMBER_CRC = 0xb511bb82
MEMBER_SHA = "bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558"
EXPECTED_ROWS = 1385498
TARGETS = ("2580", "2582")
MAX_SECONDS = 600
MAX_VM_STEPS = 50_000_000
DATE_KINDS = ("null", "blank", "integer", "real", "blob", "other_text",
              "invalid_iso", "iso_date", "iso_datetime_naive", "iso_datetime_offset")
YEARS = ("before_2022", "2022", "2023", "2024", "2025", "after_2025")
ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
ISO_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})?\Z")


def _date(value):
    if value is None:
        return "null", None
    if type(value) is int:
        return "integer", None
    if type(value) is float:
        return "real", None
    if type(value) is bytes:
        return "blob", None
    if not isinstance(value, str):
        raise Error("unexpected_date_value_type")
    if not value.strip():
        return "blank", None
    if len(value) > 40:
        return "other_text", None
    try:
        if ISO_DATE.fullmatch(value):
            return "iso_date", date.fromisoformat(value).year
        if ISO_TIME.fullmatch(value):
            parsed = datetime.fromisoformat(value)
            return ("iso_datetime_offset" if parsed.tzinfo is not None
                    else "iso_datetime_naive"), parsed.year
    except ValueError:
        return "invalid_iso", None
    return "other_text", None


def _year(year):
    if year < 2022:
        return "before_2022"
    if year > 2025:
        return "after_2025"
    return str(year)


def _records(rows, deadline):
    groups = {key: {"rows": 0, "date_kinds": dict.fromkeys(DATE_KINDS, 0),
                    "stored_years": dict.fromkeys(YEARS, 0)} for key in TARGETS}
    outside = missing = malformed = total = 0
    for municipality, value in rows:
        total += 1
        if total > EXPECTED_ROWS or time.monotonic() > deadline:
            raise Error("attribute_census_budget_denied")
        if municipality in TARGETS:
            group = groups[municipality]
            group["rows"] += 1
            kind, year = _date(value)
            group["date_kinds"][kind] += 1
            if year is not None:
                group["stored_years"][_year(year)] += 1
        else:
            if value is not None:
                raise Error("out_of_scope_date_projection_denied")
            if municipality is None or (isinstance(municipality, str) and not municipality.strip()):
                missing += 1
            elif isinstance(municipality, str) and re.fullmatch(r"[0-9]{4}", municipality):
                outside += 1
            else:
                malformed += 1
        if total % 250000 == 0:
            print(json.dumps({"status": "local_progress", "phase": "attribute_scan",
                              "rows_read": total}), flush=True)
    if total != EXPECTED_ROWS:
        raise Error("completed_row_count_mismatch")
    return {"national_rows_read": total, "target_municipalities": groups,
            "other_four_digit_code_rows": outside, "missing_municipality_rows": missing,
            "malformed_municipality_rows": malformed}


def _scan(path):
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&cache=private", uri=True, timeout=1)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        if (conn.execute("PRAGMA trusted_schema").fetchone() != (0,)
                or conn.execute("PRAGMA query_only").fetchone() != (1,)):
            raise Error("sqlite_readonly_policy_unavailable")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2 * 1024**2)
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
                    and b in ("Kommunnr", "Avvdatum")):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_progress_handler(progress, 1000)
        conn.set_authorizer(authorizer)
        # Exact text comparison; no date values projected for other municipalities.
        rows = conn.execute('SELECT "Kommunnr", CASE WHEN "Kommunnr" COLLATE BINARY '
                            'IN (?, ?) THEN "Avvdatum" ELSE NULL END '
                            'FROM main."UtfordAvverkningYta"', TARGETS)
        return _records(rows, deadline)
    finally:
        conn.close()


def _inspect(path, census, copied, checksum, digest):
    if (copied, checksum, digest) != (MEMBER_BYTES, MEMBER_CRC, MEMBER_SHA):
        raise Error("observed_member_pin_mismatch")
    feature, = census["feature_tables"]
    fields = {col["name"]: col["declared_type"] for col in feature["columns"]}
    if (census["gpkg_user_version"] != 10400 or census["feature_columns_total"] != 20
            or census["other_contents_count"] != 0
            or feature["geometry_type"] != "POLYGON" or feature["geometry_column"] != "geom"
            or feature["z"] != 0 or feature["m"] != 0
            or fields.get("Kommunnr") != "TEXT(4)" or fields.get("Avvdatum") != "DATETIME"):
        raise Error("observed_schema_pin_mismatch")
    print('{"status":"local_progress","phase":"bounded_attribute_census"}', flush=True)
    return _scan(path)


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    report = source._review(path, confirmed=True, inspect=_inspect)
    report.update({"status": "completed_backup_attribute_census_complete",
                   "feature_rows_read": report["national_rows_read"],
                   "date_values_read": True, "geometry_values_read": False,
                   "date_semantics_verified": False, "geographic_containment_verified": False,
                   "attribute_census_verified": True})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-census":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_attribute_census_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
