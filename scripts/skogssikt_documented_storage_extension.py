"""GD9.4c documentary extension only; compose with the existing exact v1 inspector."""
import hashlib
import json
from datetime import date

from scripts import skogssikt_documented_storage_register as base

EXTENSION_PIN = "91c287d89d094ed5db567a7f0884e3bdbe08337500fcee94754e27b523cb6abd"
MAX_EXTENSION_BYTES = 16384
SOURCE_PINS = {"storage":"79768a75ed36ba0a8ef1fe9088ff311fd8cbc0b9","overview":"21af314f6ededd02746e45a3449c1d6adcaaff7b","status":"d2136122d9d3916243bd0d64e653be53badfc921"}
ALIASES = ("completed-harvest", "trafikverket-miljowebb", "trafikverket-nvdb-wildlife-frequency", "trafikverket-nvdb-lastkajen", "lm-ortnamn", "rovbase-four-species", "viltdata-kill-statistics", "skogsstyrelsen-burned-areas", "police-events-raw-archive", "nvr",)
ROLES = ("azure_documented_raw_archive", "azure_synthetic_only", "github_historical_outputs", "github_regional_pilot", "google_drive_historical_backup", "local_historical_index", "onedrive_documented_originals", "onedrive_documented_production_original", "onedrive_documented_reserve", "original_custody_unknown", "supabase_historical_test_partition", "usb_historical_backup",)
SCOPES = ("azure_restore_20261111", "azure_synthetic_payload", "county_geometry_sample", "county_zip_metadata", "first_geography_qa", "google_drive_20261110_readback", "grasmyr_20261125_pilot", "lulea_test_partition_readback", "national_local_index", "national_report_20261202", "national_zip_owner_readback", "original_gpkg", "original_zip", "original_zip_and_gpkg", "regional_snapshot_pilot", "usb_20261113_restore",)
UNITS = ("archive_objects", "bytes", "files", "layers", "metadata_records", "parsed_records", "partitions", "records", "sample_records", "species_files", "unique_event_ids",)
RESTORE_SCOPES = {"police-events-raw-archive": "azure_restore_20261111",
                  "nvr": "usb_20261113_restore"}


def _require(condition):
    if not condition:
        raise ValueError("invalid_extension")


def _keys(obj, keys):
    _require(type(obj) is dict and set(obj) == set(keys))


def _enum(value, choices):
    _require(type(value) is str and value in choices)


def _unique(values, choices):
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
    raise ValueError("invalid_extension")


def _validate(doc):
    _keys(doc, ("schema_version", "scope", "documented_on", "coverage",
                "base_register_sha256", "source_doc_blobs", "rows"))
    _require(type(doc["schema_version"]) is int and doc["schema_version"] == 1)
    _require(doc["scope"] == "gd9_4c_documentary_extension" and doc["coverage"] == "partial")
    _require(doc["documented_on"] == "2026-12-27" and doc["base_register_sha256"] == base.REGISTER_PIN)
    _require(doc["source_doc_blobs"] == SOURCE_PINS)
    rows = doc["rows"]
    _require(type(rows) is list and len(rows) == len(ALIASES))
    for alias, row in zip(ALIASES, rows):
        _keys(row, ("alias", "kind", "custody", "observations", "metrics",
                    "historical_restore", *base.NOW_FIELDS))
        _require(row["alias"] == alias and row["kind"] == ("supplement" if alias == "nvr" else "source"))
        _unique(row["custody"], ROLES)
        _require(all(row[k] == "unknown" for k in base.NOW_FIELDS))
        observations = row["observations"]
        _require(type(observations) is list and 0 < len(observations) <= 8)
        seen = set()
        restore = []
        for obs in observations:
            _keys(obs, ("scope", "codes", "source", "observed_on"))
            _enum(obs["scope"], SCOPES)
            _enum(obs["source"], SOURCE_PINS)
            _require(obs["scope"] not in seen)
            seen.add(obs["scope"])
            _unique(obs["codes"], base.CODES)
            day = obs["observed_on"]
            if day is not None:
                _require(type(day) is str and len(day) == 10)
                _require(date.fromisoformat(day).isoformat() == day and day <= doc["documented_on"])
            if "R" in obs["codes"]:
                _require(obs["codes"] == ["R", "B"] and obs["source"] == "overview"
                         and obs["scope"] == RESTORE_SCOPES.get(alias))
                restore.append(obs["scope"])
        _require(restore == ([RESTORE_SCOPES[alias]] if alias in RESTORE_SCOPES else []))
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


def inspect_extended_register(base_raw, extension_raw):
    """Review exact paired public document bytes; no I/O, freshness or authority.

    Maximum bounds apply only to already supplied bytes, not provider transfer.
    A supplemental scope never counts as a new data family or replaces v1.
    """
    result = dict.fromkeys(base.AUTHORITY, False)
    result.update(decision="HOLD", classification="invalid_register_pair", coverage="unknown",
                  source_analysis_count=None, synthetic_count=None, supplemental_scope_count=None,
                  historical_scoped_restore_aliases=[], current_unknown_aliases=[])
    prior = base.inspect_register(base_raw)
    if prior["classification"] != "documentary_register_for_review":
        return result
    if type(extension_raw) is not bytes or not 0 < len(extension_raw) <= MAX_EXTENSION_BYTES:
        return result
    try:
        doc = json.loads(extension_raw.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_bad_constant)
        _validate(doc)
        if hashlib.sha256(extension_raw).hexdigest() != EXTENSION_PIN:
            return result
    except (ValueError, TypeError, RecursionError, OverflowError):
        return result
    new_aliases = [r["alias"] for r in doc["rows"] if r["kind"] == "source"]
    supplement = [r["alias"] for r in doc["rows"] if r["kind"] == "supplement"]
    if set(new_aliases) & set(prior["current_unknown_aliases"]) or not set(supplement) <= set(prior["current_unknown_aliases"]):
        return result
    result.update(classification="documentary_register_pair_for_review", coverage="partial",
                  source_analysis_count=prior["source_analysis_count"] + len(new_aliases),
                  synthetic_count=prior["synthetic_count"], supplemental_scope_count=len(supplement),
                  historical_scoped_restore_aliases=prior["historical_scoped_restore_aliases"] +
                      [r["alias"] for r in doc["rows"] if r["historical_restore"] == "scoped_historical"],
                  current_unknown_aliases=prior["current_unknown_aliases"] + new_aliases)
    return result
