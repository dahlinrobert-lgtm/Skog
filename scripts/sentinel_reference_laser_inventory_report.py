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


# Fixed categories for metadata hints; suffix is not content/schema evidence.
SUFFIX_GROUPS = {
    "archive": {".zip", ".7z", ".gz", ".tar"},
    "raster_or_point_cloud": {".tif", ".tiff", ".las", ".laz"},
    "vector_or_database": {".gpkg", ".shp", ".gml", ".geojson", ".sqlite", ".db"},
    "structured_or_text": {".json", ".xml", ".csv", ".txt", ".md"},
    "image_or_document": {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".docx"},
}
LASER_KEYS = ("tree_height", "scan_date", "laser_general")
EXPECTED_COUNTS = {"tree_height": 0, "scan_date": 3, "laser_general": 5, "volume": 87}


def candidate_census(report):
    result = census(report)
    require(result["inventory_status"] == "complete" and result["discovery_complete"] and
            result["report_rows"] == 14548 and result["lexical_match_rows"] == EXPECTED_COUNTS,
            "prior_census_mismatch")
    matrix = {key: {"filename_match": 0, "path_only_match": 0}
              for key in (*SUFFIX_GROUPS, "other")}
    keys = dict.fromkeys(LASER_KEYS, 0)
    by_category = {key: dict.fromkeys(matrix, 0) for key in LASER_KEYS}
    union = 0
    for row in report["files"]:
        name, relative = row["name"], row["relative_path"]
        name_matches = {key for key in LASER_KEYS if PATTERNS[key].search(name)}
        matches = name_matches | {key for key in LASER_KEYS if PATTERNS[key].search(relative)}
        if not matches:
            continue
        union += 1
        for key in matches:
            keys[key] += 1
        # Treat both Windows and POSIX separators as data, not OS paths.
        leaf = re.split(r"[/\\\\]", relative)[-1]
        require(name == leaf and "/" not in name and "\\" not in name, "inconsistent_candidate_name")
        suffix = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
        group = next((key for key, suffixes in SUFFIX_GROUPS.items() if suffix in suffixes), "other")
        matrix[group]["filename_match" if name_matches else "path_only_match"] += 1
        for key in matches:
            by_category[key][group] += 1
    require(keys == {key: EXPECTED_COUNTS[key] for key in LASER_KEYS} and union <= 8,
            "candidate_accounting_mismatch")
    result.update(status="laser_inventory_candidate_metadata_census_complete",
                  distinct_matching_report_rows=union, suffix_name_match_counts=matrix,
                  category_suffix_counts=by_category,
                  suffix_is_content_evidence=False, original_file_access_authorized=False)
    return result


# Owner-reported five-row aggregate, not a byte identity or source attestation.
PRIVATE_EXPECTED_GROUPS = {
    "archive": (0, 1), "raster_or_point_cloud": (0, 0),
    "vector_or_database": (0, 0), "structured_or_text": (0, 1),
    "image_or_document": (0, 0), "other": (3, 0),
}
PRIVATE_EXPECTED_CATEGORY_GROUPS = {
    "tree_height": (0, 0, 0, 0, 0, 0),
    "scan_date": (1, 0, 0, 1, 0, 1),
    "laser_general": (1, 0, 0, 1, 0, 3),
}


def private_record_review(report):
    """Display five recorded hints privately; never resolve or open a referenced path."""
    summary = candidate_census(report)
    require(summary["distinct_matching_report_rows"] == 5 and
            summary["suffix_name_match_counts"] == {
                key: {"filename_match": a, "path_only_match": b}
                for key, (a, b) in PRIVATE_EXPECTED_GROUPS.items()} and
            summary["category_suffix_counts"] == {
                key: dict(zip(PRIVATE_EXPECTED_GROUPS, counts))
                for key, counts in PRIVATE_EXPECTED_CATEGORY_GROUPS.items()},
            "prior_candidate_census_mismatch")
    records = []
    for row in report["files"]:
        name, relative = row["name"], row["relative_path"]
        categories = [key for key in LASER_KEYS
                      if PATTERNS[key].search(name) or PATTERNS[key].search(relative)]
        if not categories:
            continue
        parts = re.split(r"[/\\\\]", relative)
        require(not any(part in ("", ".", "..") or ":" in part for part in parts),
                "unsafe_record_path")
        require(not any(ord(char) < 32 or ord(char) == 127 for char in relative),
                "unsafe_record_path")
        size = row.get("size_bytes")
        require(type(size) is int and 0 <= size <= 2**63 - 1, "invalid_record_size")
        records.append({"candidate": "C" + str(len(records) + 1),
                        "recorded_relative_path": relative, "recorded_size_bytes": size,
                        "lexical_categories": categories})
    require(len(records) == 5, "private_record_count_mismatch")
    summary.update(status="laser_private_record_review_complete",
                   private_local_only_do_not_share=records,
                   return_only_candidate_ids_and_owner_classification=True)
    return summary


def review(path, candidate_mode=False, private_mode=False):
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
    report = json.loads(raw.decode("utf-8-sig"))
    if private_mode:
        return private_record_review(report)
    return candidate_census(report) if candidate_mode else census(report)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--confirm-local-inventory-report-only", action="store_true")
    mode.add_argument("--confirm-local-laser-candidate-metadata-only", action="store_true")
    mode.add_argument("--confirm-private-laser-record-review-only", action="store_true")
    parser.add_argument("report", nargs="?")
    args = parser.parse_args()
    if not (args.confirm_local_inventory_report_only or args.confirm_local_laser_candidate_metadata_only
            or args.confirm_private_laser_record_review_only):
        print(json.dumps({"status": "blocked", "reason": "confirmation_required"}))
        return 2
    try:
        require(args.report, "report_required")
        result = review(args.report, candidate_mode=args.confirm_local_laser_candidate_metadata_only,
                        private_mode=args.confirm_private_laser_record_review_only)
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"status": "blocked", "reason": "report_unavailable_or_invalid"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
