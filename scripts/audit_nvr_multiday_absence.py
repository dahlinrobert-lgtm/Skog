#!/usr/bin/env python3
"""Read-only multi-observation absence audit for archived NVR daily exports.

This tool never edits source files and never emits production events or deletions.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import date
import io
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class AuditError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuditError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise AuditError(f"JSON root must be an object: {path}")
    return value


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise AuditError(f"cannot read source file {path}: {exc}") from exc
    return digest.hexdigest()


def scope_signature(manifest: dict[str, Any]) -> str:
    """Stable comparison scope; retrieval timestamps and filenames are excluded."""
    scope = {
        "source": manifest.get("source"),
        "selected_year": manifest.get("selected_year"),
        "filters": manifest.get("filters"),
        "columns": manifest.get("validation", {}).get("columns"),
    }
    if not scope["source"] or scope["selected_year"] is None or not isinstance(scope["filters"], dict):
        raise AuditError("manifest lacks source, selected_year or filters scope")
    if not isinstance(scope["columns"], list) or not scope["columns"]:
        raise AuditError("manifest lacks validation.columns")
    encoded = json.dumps(scope, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass
class Observation:
    date: str
    run_id: str
    scope: str
    ids: set[str]
    records: int


def locate_manifest_files(run_dir: Path) -> tuple[Path, Path, Path]:
    audit_dir = run_dir / "audit"
    animal_manifests = list((run_dir / "animal").glob("*/*/manifest.json"))
    raw_manifests = list((run_dir / "raw").glob("*/manifest.json"))
    comparisons = [audit_dir / "comparison.json"]
    if len(animal_manifests) != 1 or len(raw_manifests) != 1:
        raise AuditError(
            f"expected exactly one animal and one raw manifest; found "
            f"{len(animal_manifests)} and {len(raw_manifests)}"
        )
    if not comparisons[0].is_file():
        raise AuditError("missing audit/comparison.json")
    return animal_manifests[0], raw_manifests[0], comparisons[0]



def validate_raw_scope(raw: dict[str, Any], animal: dict[str, Any]) -> None:
    """Validate raw-export scope against the animal export's selected-year scope.

    The raw date-range manifest intentionally has a different schema from the
    animal-level webform manifest. Byte identity and matching content metadata
    are checked separately; here we verify that its requested interval belongs
    to the same selected year and does not report out-of-range rows.
    """
    if raw.get("source") != animal.get("source"):
        raise AuditError("raw and animal source identifiers differ")
    raw_validation = raw.get("validation", {})
    animal_validation = animal.get("validation", {})
    if raw_validation.get("columns") != animal_validation.get("columns"):
        raise AuditError("raw and animal column schemas differ")

    selected_year = animal.get("selected_year")
    if not isinstance(selected_year, int):
        raise AuditError("animal manifest selected_year is invalid")
    if raw.get("selected_year") is not None and raw.get("selected_year") != selected_year:
        raise AuditError("raw and animal selected years differ")
    if raw.get("filters") is not None and raw.get("filters") != animal.get("filters"):
        raise AuditError("raw and animal filters differ")

    if raw.get("selected_year") is None or raw.get("filters") is None:
        try:
            date_from = date.fromisoformat(raw["requested_date_from"])
            date_to = date.fromisoformat(raw["requested_date_to"])
        except (KeyError, TypeError, ValueError) as exc:
            raise AuditError("raw manifest lacks a valid requested date interval") from exc
        if date_from != date(selected_year, 1, 1) or date_to.year != selected_year or date_to < date_from:
            raise AuditError("raw requested date interval is not year-to-date for the animal scope")
        if raw_validation.get("rows_outside_requested_interval") != 0:
            raise AuditError("raw export reports rows outside its requested interval")
        for key in ("event_date_min", "event_date_max"):
            value = raw_validation.get(key)
            try:
                event_date = date.fromisoformat(value)
            except (TypeError, ValueError) as exc:
                raise AuditError(f"raw manifest has invalid {key}") from exc
            if event_date < date_from or event_date > date_to:
                raise AuditError(f"raw {key} is outside its requested date interval")


def parse_animal_csv(payload: bytes, expected_columns: list[str]) -> list[str]:
    """Parse archived animal CSV while preserving strict manifest validation.

    The observed NVR export is Windows-1252, semicolon-delimited, and has a
    trailing delimiter creating one empty final field in both header and rows.
    Only a unique delimiter matching the manifest, optionally with that one
    consistently empty final field, is accepted.
    """
    if not isinstance(expected_columns, list) or not expected_columns:
        raise AuditError("manifest validation.columns is missing or invalid")
    if "DjurID" not in expected_columns:
        raise AuditError("manifest columns do not include DjurID")

    try:
        decoded = payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = payload.decode("cp1252")

    delimiters = (",", ";", "\t", "|")
    matches: list[tuple[str, bool]] = []
    for delimiter in delimiters:
        try:
            reader = csv.reader(io.StringIO(decoded, newline=""), delimiter=delimiter, strict=True)
            header = next(reader, None)
        except csv.Error:
            continue
        if header == expected_columns:
            matches.append((delimiter, False))
        elif header == expected_columns + [""]:
            matches.append((delimiter, True))

    if not matches:
        raise AuditError("CSV delimiter/header does not match manifest columns")
    if len(matches) != 1:
        raise AuditError("CSV delimiter is ambiguous for manifest columns")

    delimiter, has_trailing_empty_field = matches[0]
    reader = csv.reader(io.StringIO(decoded, newline=""), delimiter=delimiter, strict=True)
    next(reader, None)
    ids: list[str] = []
    expected_width = len(expected_columns) + int(has_trailing_empty_field)
    djurid_index = expected_columns.index("DjurID")

    try:
        for row_number, row in enumerate(reader, start=2):
            if len(row) != expected_width:
                raise AuditError(f"CSV row {row_number} has {len(row)} fields; expected {expected_width}")
            if has_trailing_empty_field:
                if row[-1] != "":
                    raise AuditError(f"CSV row {row_number} has a non-empty trailing field")
                row = row[:-1]
            value = (row[djurid_index] or "").strip()
            if not value:
                raise AuditError("CSV contains blank DjurID; cannot use for absence")
            ids.append(value)
    except csv.Error as exc:
        raise AuditError(f"CSV parse error: {exc}") from exc

    if len(set(ids)) != len(ids):
        raise AuditError("CSV contains duplicate DjurID values")
    return ids


def read_observation(day_dir: Path, run_dir: Path) -> Observation:
    animal_manifest_path, raw_manifest_path, comparison_path = locate_manifest_files(run_dir)
    animal = load_json(animal_manifest_path)
    raw = load_json(raw_manifest_path)
    comparison = load_json(comparison_path)

    comparison_details = comparison.get("comparison")
    if not isinstance(comparison_details, dict):
        raise AuditError("comparison metadata object is missing")
    if comparison.get("status") != "identical" or comparison_details.get("byte_identical") is not True:
        raise AuditError("raw/animal comparison is not explicitly byte-identical")
    if comparison.get("read_only") is not True or comparison.get("production_import_performed") is not False:
        raise AuditError("comparison does not confirm read-only/no production import")

    for label, manifest in (("animal", animal), ("raw", raw)):
        if manifest.get("http_status") != 200:
            raise AuditError(f"{label} manifest HTTP status is not 200")
        if manifest.get("status") in {"partial", "failed", "error"}:
            raise AuditError(f"{label} manifest is partial/failed")
        validation = manifest.get("validation")
        if not isinstance(validation, dict) or not isinstance(validation.get("records"), int):
            raise AuditError(f"{label} manifest lacks validated record count")
        if validation["records"] <= 0:
            raise AuditError(f"{label} manifest has no validated records")
        if not manifest.get("sha256") or not manifest.get("filename"):
            raise AuditError(f"{label} manifest lacks filename or SHA-256")

    animal_scope = scope_signature(animal)
    validate_raw_scope(raw, animal)
    if animal.get("sha256") != raw.get("sha256"):
        raise AuditError("raw and animal manifest checksums differ")
    if animal.get("validation", {}).get("records") != raw.get("validation", {}).get("records"):
        raise AuditError("raw and animal manifest record counts differ")

    animal_csv = animal_manifest_path.parent / animal["filename"]
    raw_csv = raw_manifest_path.parent / raw["filename"]
    for label, path, manifest in (("animal", animal_csv, animal), ("raw", raw_csv, raw)):
        if not path.is_file():
            raise AuditError(f"{label} CSV missing: {path}")
        actual_hash = sha256_file(path)
        if actual_hash.lower() != str(manifest["sha256"]).lower():
            raise AuditError(f"{label} CSV SHA-256 mismatch")
        if path.stat().st_size != manifest.get("bytes"):
            raise AuditError(f"{label} CSV byte count mismatch")

    if sha256_file(animal_csv) != sha256_file(raw_csv):
        raise AuditError("raw and animal CSV bytes are not identical")

    expected_columns = animal["validation"]["columns"]
    try:
        payload = animal_csv.read_bytes()
        ids = parse_animal_csv(payload, expected_columns)
    except OSError as exc:
        raise AuditError(f"CSV encoding/read error: {exc}") from exc

    expected_records = animal["validation"]["records"]
    if len(ids) != expected_records:
        raise AuditError(f"CSV row count {len(ids)} differs from manifest {expected_records}")
    if len(set(ids)) != len(ids):
        raise AuditError("CSV contains duplicate DjurID values")
    if "DjurID" not in expected_columns:
        raise AuditError("manifest columns do not include DjurID")

    return Observation(
        date=day_dir.name,
        run_id=run_dir.name,
        scope=animal_scope,
        ids=set(ids),
        records=len(ids),
    )


def discover_observations(runs_root: Path) -> tuple[list[Observation], list[dict[str, str]]]:
    observations: list[Observation] = []
    rejected: list[dict[str, str]] = []
    if not runs_root.is_dir():
        raise AuditError(f"runs root does not exist: {runs_root}")
    for day_dir in sorted(p for p in runs_root.iterdir() if p.is_dir()):
        for run_dir in sorted(p for p in day_dir.iterdir() if p.is_dir()):
            try:
                observation = read_observation(day_dir, run_dir)
                observations.append(observation)
            except AuditError as exc:
                rejected.append({"date": day_dir.name, "run_id": run_dir.name, "reason": str(exc)})
    observations.sort(key=lambda item: (item.date, item.run_id))
    return observations, rejected


def analyze_target(observations: list[Observation], target_id: str) -> dict[str, Any]:
    if not target_id.strip():
        raise AuditError("target DjurID must not be blank")
    baseline_scope: str | None = None
    last_present_date: str | None = None
    first_absent_date: str | None = None
    streak = 0
    episodes: list[dict[str, Any]] = []
    timeline: list[dict[str, Any]] = []
    latest_status = "NO_COMPLETE_OBSERVATIONS"

    for obs in observations:
        if baseline_scope is None:
            baseline_scope = obs.scope
        elif obs.scope != baseline_scope:
            if first_absent_date is not None:
                episodes.append({
                    "first_absent_date": first_absent_date,
                    "last_absent_date": timeline[-1]["date"],
                    "valid_missing_observations": streak,
                    "end_reason": "scope_changed",
                })
            baseline_scope = obs.scope
            last_present_date = None
            first_absent_date = None
            streak = 0
            if target_id in obs.ids:
                last_present_date = obs.date
                latest_status = "PRESENT_SCOPE_BASELINE"
                timeline.append({"date": obs.date, "run_id": obs.run_id, "status": latest_status, "streak": 0})
            else:
                latest_status = "UNANCHORED_SCOPE_BASELINE"
                timeline.append({"date": obs.date, "run_id": obs.run_id, "status": latest_status, "streak": 0})
            continue

        if target_id in obs.ids:
            if first_absent_date is not None:
                episodes.append({
                    "first_absent_date": first_absent_date,
                    "last_absent_date": timeline[-1]["date"],
                    "valid_missing_observations": streak,
                    "end_reason": "returned",
                })
                latest_status = "RETURNED"
            else:
                latest_status = "PRESENT"
            last_present_date = obs.date
            first_absent_date = None
            streak = 0
        elif last_present_date is None:
            latest_status = "UNANCHORED_ABSENCE"
        else:
            if first_absent_date is None:
                first_absent_date = obs.date
            streak += 1
            latest_status = (
                "LONG_TERM_ABSENCE" if streak >= 7 else
                "PERSISTENT_ABSENCE" if streak >= 3 else
                "FIRST_ABSENCE"
            )
        timeline.append({
            "date": obs.date,
            "run_id": obs.run_id,
            "status": latest_status,
            "streak": streak,
            "last_confirmed_present_date": last_present_date,
            "first_absent_date": first_absent_date,
        })

    active_episode = None
    if first_absent_date is not None:
        active_episode = {
            "first_absent_date": first_absent_date,
            "last_confirmed_present_date": last_present_date,
            "valid_missing_observations": streak,
            "classification": latest_status,
        }
    return {
        "target_djurid": target_id,
        "complete_observations_used": len(observations),
        "first_complete_observation": observations[0].date if observations else None,
        "last_complete_observation": observations[-1].date if observations else None,
        "active_episode": active_episode,
        "closed_episodes": episodes,
        "timeline": timeline,
        "interpretation": (
            "Read-only source-observation diagnostic only. Absence does not prove deletion, "
            "cancellation, resolution, or cause. No production event or deletion is generated."
        ),
    }


def build_report(runs_root: Path, target_id: str) -> dict[str, Any]:
    observations, rejected = discover_observations(runs_root)
    report = analyze_target(observations, target_id)
    report.update({
        "schema_version": "1.0",
        "status": "completed_with_rejections" if rejected else "completed",
        "runs_root": str(runs_root),
        "rejected_runs": rejected,
        "rejected_run_count": len(rejected),
        "read_only": True,
        "production_import_performed": False,
        "source_files_modified": False,
    })
    return report



def validate_output_path(runs_root: Path, output_path: Path) -> None:
    """Prevent the report from being written into the immutable source archive."""
    root = runs_root.resolve()
    output = output_path.resolve()
    if output == root or root in output.parents:
        raise AuditError("output path must be outside the source runs-root")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-root", type=Path, required=True,
                        help="Local copy of daily-observation/runs")
    parser.add_argument("--djurid", required=True, help="Target NVR DjurID")
    parser.add_argument("--output", type=Path, required=True, help="Separate JSON report path")
    args = parser.parse_args()
    try:
        validate_output_path(args.runs_root, args.output)
        report = build_report(args.runs_root, args.djurid)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except AuditError as exc:
        print(json.dumps({"status": "failed_closed", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps({
        "status": report["status"],
        "complete_observations_used": report["complete_observations_used"],
        "rejected_run_count": report["rejected_run_count"],
        "output": str(args.output),
        "read_only": True,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
