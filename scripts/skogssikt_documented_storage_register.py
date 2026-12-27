"""Inert GD9.4b documentary register; never consults storage or authorizes actions."""
import hashlib
import json
from datetime import date

MAX_BYTES = 16384
DOCUMENT_PIN = "44715dd8832eca89e316b9df3fecc6492747dc44"
REGISTER_PIN = "a84fa6eebf9501de5b294d5e07b1247139ca57b90e336b6b0789d5bce28a9fe0"
ALIASES = ("national-harvest", "scb-municipality", "lm-property", "lm-municipality-county-country", "life2taiga", "lansstyrelsen-diary", "samrad", "nvr", "algdata", "satmosaik", "sentinel-laser", "ai-workspace-synthetic",)
ROLES = ("azure_candidate", "azure_historical_analysis_copy", "github_authoritative_original", "github_historical_outputs", "github_separate_register", "github_synthetic_fixtures", "google_drive_synthetic_test_area", "onedrive_documented_archive", "onedrive_documented_copies", "onedrive_documented_originals", "onedrive_historical_analysis_copy", "original_custody_unknown", "private_historical_archive", "separate_repo_historical_outputs", "synthetic_routing_candidate",)
SCOPES = ("archive_pin_and_local_qa", "azure_container_metadata", "azure_create_only_candidate", "azure_json", "azure_three_byte_matches", "configured_scope_snapshots", "each_historical_run", "five_exact_fixture_roundtrips", "git_five_snapshots", "gml_2016_2026", "gml_2024_2026_qa", "gml_2026", "gpkg", "historical_comparison_reports", "largest_fixture", "offline_capacity_plan", "onedrive_zip", "output_tree_census", "report_copy_metadata", "synthetic_archive_chain", "synthetic_storage_replay", "two_historical_runs", "two_municipality_pilot", "zip", "zip_and_standalone_gpkg",)
UNITS = ("afo_files", "bytes", "commits", "distinct_blobs", "entries", "files", "logical_metadata_bytes", "records", "reported_observations", "reports", "snapshots", "unique_metadata_bytes",)
CODES = ("R", "B", "M", "Q", "S")
NOW_FIELDS = ("current_availability", "current_freshness", "absence", "independent_backup")
AUTHORITY = ("read_allowed", "write_allowed", "migration_allowed", "delete_allowed",
             "restore_allowed", "release_allowed", "current_custody_verified",
             "independent_backup_verified", "capacity_verified")


def _require(condition):
    if not condition:
        raise ValueError("invalid_register")


def _keys(obj, keys):
    _require(type(obj) is dict and set(obj) == set(keys))


def _enum(value, choices):
    _require(type(value) is str and value in choices)


def _unique_enum(values, choices):
    _require(type(values) is list and 0 < len(values) <= len(choices))
    for value in values:
        _enum(value, choices)
    _require(len(values) == len(set(values)))


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result)
        result[key] = value
    return result


def _bad_constant(_):
    raise ValueError("invalid_register")


def _validate(doc):
    _keys(doc, ("schema_version", "scope", "documented_on", "source_doc_blob", "coverage", "rows"))
    _require(type(doc["schema_version"]) is int and doc["schema_version"] == 1)
    _require(doc["scope"] == "gd9_4a_prioritized_subset" and doc["coverage"] == "partial")
    _require(doc["documented_on"] == "2026-12-27" and doc["source_doc_blob"] == DOCUMENT_PIN)
    rows = doc["rows"]
    _require(type(rows) is list and len(rows) == len(ALIASES))
    for row, alias in zip(rows, ALIASES):
        _keys(row, ("alias", "kind", "custody", "observations", "metrics", "historical_restore", *NOW_FIELDS))
        _require(row["alias"] == alias)
        expected_kind = ("synthetic" if alias == "ai-workspace-synthetic" else
                         "analysis" if alias in ("satmosaik", "sentinel-laser") else "source")
        _require(row["kind"] == expected_kind)
        _unique_enum(row["custody"], ROLES)
        _require(("github_authoritative_original" in row["custody"]) == (alias == "national-harvest"))
        _require(all(row[k] == "unknown" for k in NOW_FIELDS))
        observations = row["observations"]
        _require(type(observations) is list and 0 < len(observations) <= 8)
        seen = set()
        restore = False
        for obs in observations:
            _keys(obs, ("scope", "codes", "observed_on"))
            _enum(obs["scope"], SCOPES)
            _require(obs["scope"] not in seen)
            seen.add(obs["scope"])
            _unique_enum(obs["codes"], CODES)
            day = obs["observed_on"]
            if day is not None:
                _require(type(day) is str and len(day) == 10)
                _require(date.fromisoformat(day).isoformat() == day and day <= doc["documented_on"])
            if "R" in obs["codes"]:
                _require(alias == "national-harvest" and obs["scope"] == "git_five_snapshots"
                         and obs["codes"] == ["R"] and day == "2026-12-11")
                restore = True
        _require(restore == (alias == "national-harvest"))
        _require(row["historical_restore"] == ("scoped_historical" if restore else "unknown"))
        metrics = row["metrics"]
        _require(type(metrics) is list and len(metrics) <= 8)
        seen = set()
        for metric in metrics:
            _keys(metric, ("scope", "unit", "value"))
            _enum(metric["scope"], SCOPES)
            _enum(metric["unit"], UNITS)
            _require(type(metric["value"]) is int and 0 < metric["value"] <= 2**53 - 1)
            key = (metric["scope"], metric["unit"])
            _require(key not in seen)
            seen.add(key)


def inspect_register(raw):
    """Return only scoped, historical review status for one pinned UTF-8 register.

    Size cap is on caller-provided bytes, not a transfer limit. Pin is consistency,
    not authentication. No filesystem/network or current custody inference.
    """
    result = dict.fromkeys(AUTHORITY, False)
    result.update(decision="HOLD", classification="invalid_register",
                  coverage="unknown", source_analysis_count=None, synthetic_count=None,
                  historical_scoped_restore_aliases=[], current_unknown_aliases=[])
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        return result
    try:
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_bad_constant)
        _validate(doc)
        if hashlib.sha256(raw).hexdigest() != REGISTER_PIN:
            return result
    except (ValueError, TypeError, RecursionError, OverflowError):
        return result
    result.update(classification="documentary_register_for_review",
                  coverage="partial", source_analysis_count=11, synthetic_count=1,
                  historical_scoped_restore_aliases=[
                      r["alias"] for r in doc["rows"] if r["historical_restore"] == "scoped_historical"],
                  current_unknown_aliases=[r["alias"] for r in doc["rows"]])
    return result
