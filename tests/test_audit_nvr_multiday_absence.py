import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.audit_nvr_multiday_absence import (
    AuditError, Observation, analyze_target, build_report, read_observation, validate_output_path
)


def obs(day, present=False, scope="scope-a"):
    return Observation(day, f"run-{day}", scope, {"793921"} if present else {"other"}, 1)


class NvrMultidayAbsenceTests(unittest.TestCase):
    def test_first_missing_is_streak_one_after_presence(self):
        report = analyze_target([obs("2026-11-22", True), obs("2026-11-23")], "793921")
        self.assertEqual(report["active_episode"]["valid_missing_observations"], 1)
        self.assertEqual(report["active_episode"]["classification"], "FIRST_ABSENCE")

    def test_three_complete_missing_observations_are_persistent(self):
        report = analyze_target([obs("20", True), obs("21"), obs("22"), obs("23")], "793921")
        self.assertEqual(report["active_episode"]["valid_missing_observations"], 3)
        self.assertEqual(report["active_episode"]["classification"], "PERSISTENT_ABSENCE")

    def test_seven_missing_observations_are_long_term(self):
        report = analyze_target([obs("00", True)] + [obs(str(i)) for i in range(1, 8)], "793921")
        self.assertEqual(report["active_episode"]["classification"], "LONG_TERM_ABSENCE")

    def test_absent_without_presence_baseline_never_alarms(self):
        report = analyze_target([obs("20"), obs("21")], "793921")
        self.assertIsNone(report["active_episode"])
        self.assertEqual(report["timeline"][-1]["status"], "UNANCHORED_ABSENCE")

    def test_reappearance_closes_episode_and_preserves_history(self):
        report = analyze_target([obs("20", True), obs("21"), obs("22"), obs("23", True)], "793921")
        self.assertIsNone(report["active_episode"])
        self.assertEqual(report["closed_episodes"][0]["end_reason"], "returned")
        self.assertEqual(report["timeline"][-1]["status"], "RETURNED")

    def test_scope_change_resets_baseline_without_false_return(self):
        report = analyze_target([obs("20", True), obs("21", False, "scope-b")], "793921")
        self.assertIsNone(report["active_episode"])
        self.assertEqual(report["timeline"][-1]["status"], "UNANCHORED_SCOPE_BASELINE")

    def test_rejected_partial_run_does_not_count(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            # One valid synthetic run, then a run with an explicitly non-identical comparison.
            make_run(root, "2026-11-20", "run1", ["793921"], identical=True)
            make_run(root, "2026-11-21", "run2", ["other"], identical=False)
            make_run(root, "2026-11-22", "run3", ["other"], identical=True)
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 2)
            self.assertEqual(report["rejected_run_count"], 1)
            self.assertEqual(report["active_episode"]["valid_missing_observations"], 1)

    def test_bad_checksum_fails_closed_for_that_run(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_run(root, "2026-11-20", "run1", ["793921"], identical=True, corrupt=True)
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 0)
            self.assertEqual(report["rejected_run_count"], 1)
            self.assertIsNone(report["active_episode"])


    def test_duplicate_djurid_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_run(root, "2026-11-20", "run1", ["793921", "793921"], identical=True)
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 0)
            self.assertIn("duplicate DjurID", report["rejected_runs"][0]["reason"])
    
    def test_blank_djurid_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_run(root, "2026-11-20", "run1", [""], identical=True)
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 0)
            self.assertIn("blank DjurID", report["rejected_runs"][0]["reason"])
    
    def test_raw_animal_scope_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run = make_run(root, "2026-11-20", "run1", ["793921"], identical=True)
            raw_manifest = run / "raw" / "raw-export" / "manifest.json"
            data = json.loads(raw_manifest.read_text(encoding="utf-8"))
            data["requested_date_from"] = "2025-01-01"
            raw_manifest.write_text(json.dumps(data), encoding="utf-8")
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 0)
            self.assertIn("year-to-date", report["rejected_runs"][0]["reason"])
    
    
    
    def test_semicolon_cp1252_with_consistent_trailing_empty_field_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_run(root, "2026-11-20", "run1", ["793921"], identical=True, delimiter=";", trailing_empty_header=True, trailing_empty_rows=True)
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 1)
            self.assertEqual(report["rejected_run_count"], 0)
            self.assertEqual(report["timeline"][0]["status"], "PRESENT_SCOPE_BASELINE")

    def test_trailing_empty_field_must_be_consistent_in_header_and_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_run(root, "2026-11-20", "run1", ["793921"], identical=True, delimiter=";", trailing_empty_header=True, trailing_empty_rows=False)
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 0)
            self.assertIn("fields", report["rejected_runs"][0]["reason"])

    def test_pipe_delimiter_is_not_accepted_without_manifest_match(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            make_run(root, "2026-11-20", "run1", ["793921"], identical=True, delimiter="|")
            report = build_report(root, "793921")
            self.assertEqual(report["complete_observations_used"], 0)
            self.assertIn("delimiter/header", report["rejected_runs"][0]["reason"])
    def test_output_path_inside_source_archive_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "runs"
            root.mkdir()
            with self.assertRaises(AuditError):
                validate_output_path(root, root / "report.json")

def make_run(root, day, run_id, ids, identical=True, corrupt=False, delimiter=",", trailing_empty_header=False, trailing_empty_rows=False):
    run = root / day / run_id
    animal_dir = run / "animal" / "2026" / "animal-export"
    raw_dir = run / "raw" / "raw-export"
    audit_dir = run / "audit"
    for folder in (animal_dir, raw_dir, audit_dir):
        folder.mkdir(parents=True)
    columns = ["DjurID", "Viltslag"]
    header = delimiter.join(columns) + (delimiter if trailing_empty_header else "")
    rows = "".join(delimiter.join((value, "Rådjur")) + (delimiter if trailing_empty_rows else "") + "\n" for value in ids)
    csv_bytes = (header + "\n" + rows).encode("cp1252")
    (animal_dir / "animal.csv").write_bytes(csv_bytes)
    (raw_dir / "raw.csv").write_bytes(csv_bytes if identical else csv_bytes + b" ")
    animal_hash = hashlib.sha256((animal_dir / "animal.csv").read_bytes()).hexdigest()
    raw_hash = hashlib.sha256((raw_dir / "raw.csv").read_bytes()).hexdigest()
    if corrupt:
        animal_hash = "0" * 64

    def manifest(filename, digest, records):
        return {
            "source": "Nationella Viltolycksrådet (NVR)",
            "selected_year": 2026,
            "filters": {"region": "all"},
            "http_status": 200,
            "status": "staged_pending_manual_review",
            "filename": filename,
            "bytes": (animal_dir / filename).stat().st_size if filename == "animal.csv" else (raw_dir / filename).stat().st_size,
            "sha256": digest,
            "validation": {"records": records, "columns": columns},
        }
    animal_manifest = manifest("animal.csv", animal_hash, len(ids))
    raw_manifest = manifest("raw.csv", raw_hash, len(ids))
    # The real raw-export manifest uses a requested date interval rather than
    # the animal webform's selected_year/filters fields.
    raw_manifest.pop("selected_year")
    raw_manifest.pop("filters")
    raw_manifest["requested_date_from"] = "2026-01-01"
    raw_manifest["requested_date_to"] = "2026-11-30"
    raw_manifest["validation"].update({
        "event_date_min": "2026-01-01",
        "event_date_max": "2026-11-20",
        "rows_outside_requested_interval": 0,
    })
    (animal_dir / "manifest.json").write_text(json.dumps(animal_manifest), encoding="utf-8")
    (raw_dir / "manifest.json").write_text(json.dumps(raw_manifest), encoding="utf-8")
    (audit_dir / "comparison.json").write_text(json.dumps({
        "schema_version": "1.0",
        "status": "identical" if identical else "different",
        "read_only": True,
        "production_import_performed": False,
        "raw": {
            "bytes": len((raw_dir / "raw.csv").read_bytes()),
            "sha256": raw_hash,
            "rows": len(ids),
            "columns": columns,
        },
        "animal": {
            "bytes": len((animal_dir / "animal.csv").read_bytes()),
            "sha256": animal_hash,
            "rows": len(ids),
            "columns": columns,
        },
        "comparison": {
            "byte_identical": identical,
            "same_column_order": identical,
            "common_djurid": len(ids) if identical else 0,
            "only_in_raw": 0 if identical else len(ids),
            "only_in_animal": 0,
            "identical_rows_by_djurid": len(ids) if identical else 0,
            "different_rows_by_djurid": 0 if identical else len(ids),
            "field_difference_counts": {},
            "safe_to_treat_as_same_export": identical,
        },
    }), encoding="utf-8")
    return run


if __name__ == "__main__":
    unittest.main()
