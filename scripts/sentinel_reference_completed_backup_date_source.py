"""Read-only, fixed-category source provenance census; never harvest truth."""
import json
import sqlite3
import sys
import time

from scripts import sentinel_reference_completed_backup_census as base

source = base.source
Error = base.Error
MEMBER_BYTES, MEMBER_CRC, MEMBER_SHA = base.MEMBER_BYTES, base.MEMBER_CRC, base.MEMBER_SHA
TARGETS, MAX_SECONDS, MAX_VM_STEPS = base.TARGETS, base.MAX_SECONDS, base.MAX_VM_STEPS
# Exact known labels from documented prior Gräsmyr inventory, not semantic approval.
LABELS = {"Förändringsanalys": "change_analysis", "Bildanalys": "image_analysis",
          "Uppgift saknas": "source_unspecified", "SKS annan uppgift": "agency_other",
          "Extern uppgift": "external_report"}
CATEGORIES = tuple(LABELS.values()) + ("null", "blank", "other_text", "nontext")
BUCKETS = base.YEARS + ("unparseable_or_missing",)
OBSERVED = {
    "2580": (6535, 6, (5212, 279, 204, 274, 271, 289)),
    "2582": (10200, 1, (8139, 522, 398, 386, 343, 411)),
}


def _category(value):
    if value is None:
        return "null"
    if not isinstance(value, str):
        return "nontext"
    if not value.strip():
        return "blank"
    return LABELS.get(value, "other_text")


def _records(rows, deadline):
    cross = {k: {y: dict.fromkeys(CATEGORIES, 0) for y in BUCKETS} for k in TARGETS}

    def projected():
        for municipality, value, provenance in rows:
            if time.monotonic() > deadline:
                raise Error("date_source_budget_denied")
            if municipality in TARGETS:
                _, year = base._date(value)
                bucket = base._year(year) if year is not None else "unparseable_or_missing"
                cross[municipality][bucket][_category(provenance)] += 1
            elif provenance is not None:
                raise Error("out_of_scope_source_projection_denied")
            yield municipality, value

    result = base._records(projected(), deadline)
    for k, (count, nulls, years) in OBSERVED.items():
        group = result["target_municipalities"][k]
        expected_kinds = dict.fromkeys(base.DATE_KINDS, 0)
        expected_kinds.update(null=nulls, iso_datetime_naive=count-nulls)
        if (group["rows"] != count or group["date_kinds"] != expected_kinds
                or group["stored_years"] != dict(zip(base.YEARS, years))):
            raise Error("prior_attribute_census_mismatch")
        for bucket, counts in cross[k].items():
            expected = nulls if bucket == "unparseable_or_missing" else group["stored_years"][bucket]
            if sum(counts.values()) != expected:
                raise Error("date_source_denominator_mismatch")
    if result["missing_municipality_rows"] or result["malformed_municipality_rows"]:
        raise Error("prior_municipality_census_mismatch")
    return {**result, "date_source_by_stored_year": cross}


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
                    and b in ("Kommunnr", "Avvdatum", "KallaDatum")):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_progress_handler(progress, 1000)
        conn.set_authorizer(authorizer)
        # Exact text comparison; no date values projected for other municipalities.
        rows = conn.execute('SELECT "Kommunnr", CASE WHEN "Kommunnr" COLLATE BINARY '
                            'IN (?, ?) THEN "Avvdatum" ELSE NULL END, CASE WHEN "Kommunnr" COLLATE BINARY '
                            'IN (?, ?) THEN "KallaDatum" ELSE NULL END '
                            'FROM main."UtfordAvverkningYta"', TARGETS * 2)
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
            or fields.get("Kommunnr") != "TEXT(4)" or fields.get("Avvdatum") != "DATETIME"
            or fields.get("KallaDatum") != "TEXT(50)"):
        raise Error("observed_schema_pin_mismatch")
    print('{"status":"local_progress","phase":"bounded_date_source_census"}', flush=True)
    return _scan(path)


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    report = source._review(path, confirmed=True, inspect=_inspect)
    report.update({"status": "completed_backup_date_source_census_complete",
                   "feature_rows_read": report["national_rows_read"],
                   "date_values_read": True, "date_source_values_read": True,
                   "date_source_census_verified": True, "attribute_census_reconciled": True,
                   "geometry_values_read": False, "date_semantics_verified": False,
                   "geographic_containment_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-date-source":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_date_source_census_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())

