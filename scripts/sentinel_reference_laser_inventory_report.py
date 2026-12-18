"""Read only the named daily inventory report; emit lexical aggregate counts.

No referenced path is opened, no supplier I/O, no geodata or archive parsing.
A report hit is not evidence that a file is currently hydrated or suitable.
"""
import argparse
import json
from pathlib import Path
import re
import stat

NAME = "local-storage-inventory-20261218T200002Z.json"
SIZE = 7759816
MAX_ROWS = 100_000
PATTERNS = {
    "tree_height": re.compile(r"trädhöjd|tradhojd|tradh[oö]jd|tree.?height|canopy.?height", re.I),
    "scan_date": re.compile(r"skanningsdatum|scanningsdatum|laser.?datum|flygdatum|scan.?date|laser.*metadata|metadata.*laser|skanningsmetadata", re.I),
    "laser_general": re.compile(r"laser|lidar|laz(?:$|[.\\/])", re.I),
    "volume": re.compile(r"volym|volume", re.I),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def census(report):
    require(type(report) is dict and report.get("schema_version") == "2.1" and
            report.get("scan_mode") == "read-only", "unsupported_report_schema")
    rows = report.get("files")
    require(type(rows) is list and len(rows) <= MAX_ROWS and
            type(report.get("file_count")) is int and report["file_count"] == len(rows), "file_count_mismatch")
    status = report.get("inventory_status")
    require(type(status) is str and status in ("complete", "partial", "failed"), "unknown_inventory_status")
    discovery = report.get("discovery_complete")
    require(type(discovery) is bool, "discovery_status_missing")
    counts = dict.fromkeys(PATTERNS, 0)
    for row in rows:
        require(type(row) is dict, "invalid_inventory_row")
        name, relative = row.get("name"), row.get("relative_path")
        require(type(name) is str and 0 < len(name) <= 1024 and
                type(relative) is str and 0 < len(relative) <= 32768, "invalid_inventory_name")
        for category, pattern in PATTERNS.items():
            if pattern.search(name) or pattern.search(relative):
                counts[category] += 1
    return {"status": "laser_inventory_report_census_complete", "inventory_status": status,
            "discovery_complete": discovery, "report_rows": len(rows),
            "lexical_match_rows": counts, "categories_may_overlap": True,
            "referenced_files_opened": 0, "network_requests": 0,
            "actual_source_presence_verified": False, "actual_historical_coverage_verified": False,
            "actual_reference_verified": False, "model_evaluation_authorized": False}


def review(path):
    path = Path(path)
    require(path.name == NAME, "wrong_report_name")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_size == SIZE, "report_size_or_type_mismatch")
    # Windows OFFLINE, RECALL_ON_OPEN, RECALL_ON_DATA_ACCESS: do not hydrate.
    require(not (getattr(before, "st_file_attributes", 0) & 0x441000), "report_not_locally_available")
    with path.open("rb") as source:
        raw = source.read(SIZE + 1)
    after = path.lstat()
    require(len(raw) == SIZE and (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) ==
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns), "report_changed")
    return census(json.loads(raw.decode("utf-8-sig")))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-local-inventory-report-only", action="store_true")
    parser.add_argument("report", nargs="?")
    args = parser.parse_args()
    if not args.confirm_local_inventory_report_only:
        print(json.dumps({"status": "blocked", "reason": "confirmation_required"}))
        return 2
    try:
        require(args.report, "report_required")
        result = review(args.report)
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"status": "blocked", "reason": "report_unavailable_or_invalid"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
