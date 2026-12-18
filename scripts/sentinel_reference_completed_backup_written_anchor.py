"""Fixed-as-of written-calendar maturity audit, not time semantics or eligibility."""
from datetime import datetime
import json
import sqlite3
import sys
import time

from scripts import sentinel_reference_completed_backup_date_source as prior
from scripts import sentinel_reference_coastal_pilot_scope as scope
from scripts.sentinel_window_plan import plan_windows

base = prior.base
source = prior.source
Error = prior.Error
MEMBER_BYTES, MEMBER_CRC, MEMBER_SHA = prior.MEMBER_BYTES, prior.MEMBER_CRC, prior.MEMBER_SHA
TARGETS, MAX_SECONDS, MAX_VM_STEPS = prior.TARGETS, prior.MAX_SECONDS, prior.MAX_VM_STEPS
# Owner-reported same-byte backup aggregate, no row-level data.
OBSERVED_SOURCES = {
  "2580": {
    "2022": {
      "image_analysis": 279
    },
    "2023": {
      "image_analysis": 203,
      "other_text": 1
    },
    "2024": {
      "image_analysis": 272,
      "other_text": 2
    },
    "2025": {
      "image_analysis": 271
    },
    "after_2025": {
      "image_analysis": 289
    },
    "before_2022": {
      "agency_other": 25,
      "change_analysis": 4520,
      "external_report": 6,
      "image_analysis": 524,
      "null": 1,
      "source_unspecified": 136
    },
    "unparseable_or_missing": {
      "change_analysis": 6
    }
  },
  "2582": {
    "2022": {
      "image_analysis": 520,
      "null": 1,
      "other_text": 1
    },
    "2023": {
      "image_analysis": 398
    },
    "2024": {
      "image_analysis": 386
    },
    "2025": {
      "image_analysis": 343
    },
    "after_2025": {
      "image_analysis": 411
    },
    "before_2022": {
      "agency_other": 2,
      "change_analysis": 6659,
      "image_analysis": 1203,
      "other_text": 1,
      "source_unspecified": 274
    },
    "unparseable_or_missing": {
      "change_analysis": 1
    }
  }
}
STATUSES = ("written_window_mature", "written_window_not_mature",
            "outside_anchor_period", "missing_or_unusable")


def _status(value):
    kind, _ = base._date(value)
    if kind != "iso_datetime_naive":
        return "missing_or_unusable"
    anchor = datetime.fromisoformat(value).date()
    if not scope.ANCHOR_FIRST <= anchor <= scope.ANCHOR_LAST:
        return "outside_anchor_period"
    window = next(w for w in plan_windows(anchor, scope.AS_OF)
                  if w["before_days"] == 60 and w["after_days"] == 360)
    return ("written_window_mature" if window["status"] == "eligible"
            else "written_window_not_mature")


def _records(rows, deadline):
    cross = {k: {y: {s: dict.fromkeys(prior.CATEGORIES, 0) for s in STATUSES}
                 for y in prior.BUCKETS} for k in TARGETS}

    def projected():
        for municipality, value, provenance in rows:
            if time.monotonic() > deadline:
                raise Error("written_anchor_budget_denied")
            if municipality in TARGETS:
                _, year = base._date(value)
                bucket = base._year(year) if year is not None else "unparseable_or_missing"
                cross[municipality][bucket][_status(value)][prior._category(provenance)] += 1
            yield municipality, value, provenance

    result = prior._records(projected(), deadline)
    for k in TARGETS:
        for y in prior.BUCKETS:
            expected = dict.fromkeys(prior.CATEGORIES, 0)
            expected.update(OBSERVED_SOURCES[k][y])
            if result["date_source_by_stored_year"][k][y] != expected:
                raise Error("prior_date_source_census_mismatch")
            for category, count in expected.items():
                if sum(cross[k][y][s][category] for s in STATUSES) != count:
                    raise Error("written_anchor_denominator_mismatch")
    return {**result, "written_anchor_status_by_year_source": cross}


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
    print('{"status":"local_progress","phase":"bounded_written_anchor_census"}', flush=True)
    return _scan(path)


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    report = source._review(path, confirmed=True, inspect=_inspect)
    report.update({"status": "completed_backup_written_anchor_census_complete",
                   "feature_rows_read": report["national_rows_read"],
                   "date_values_read": True, "date_source_values_read": True,
                   "date_source_census_reconciled": True, "written_anchor_census_verified": True,
                   "fixed_as_of": scope.AS_OF.isoformat(), "before_days": 60, "after_days": 360,
                   "geometry_values_read": False, "date_semantics_verified": False,
                   "event_maturity_verified": False, "geographic_containment_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-written-anchor":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_written_anchor_census_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
