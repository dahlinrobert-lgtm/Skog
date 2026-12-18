import contextlib
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_written_anchor as c


class WrittenAnchorTests(unittest.TestCase):
    def rows(self):
        return [("2580", "2025-12-22T23:59:59", "Bildanalys"),
                ("2580", "2025-12-23T00:00:00", "Bildanalys"),
                ("2582", "2021-01-01T00:00:00", "Förändringsanalys"),
                ("2582", None, None), ("2501", None, None)]

    @contextlib.contextmanager
    def pins(self):
        sparse = {k: {y: {} for y in c.prior.BUCKETS} for k in c.TARGETS}
        sparse["2580"]["2025"] = {"image_analysis": 2}
        sparse["2582"]["before_2022"] = {"change_analysis": 1}
        sparse["2582"]["unparseable_or_missing"] = {"null": 1}
        with patch.object(c.base, "EXPECTED_ROWS", 5), patch.object(c.prior, "OBSERVED", {
            "2580": (2, 0, (0, 0, 0, 0, 2, 0)),
            "2582": (2, 1, (1, 0, 0, 0, 0, 0)),
        }), patch.object(c, "OBSERVED_SOURCES", sparse):
            yield

    def test_strict_boundary(self):
        self.assertEqual(c._status("2025-12-22T23:59:59"), "written_window_mature")
        self.assertEqual(c._status("2025-12-23T00:00:00"), "written_window_not_mature")
        self.assertEqual(c._status("2022-01-01T00:00:00"), "written_window_mature")
        self.assertEqual(c._status("2026-01-01T00:00:00"), "outside_anchor_period")

    def test_do_not_infer_timezone_or_missing(self):
        for v in (None, "2024-01-01", "2025-12-22T12:00:00+02:00", "2025-02-29T00:00:00"):
            self.assertEqual(c._status(v), "missing_or_unusable")

    def test_count_reconciliation(self):
        with self.pins():
            r = c._records(self.rows(), time.monotonic() + 10)
        cross = r["written_anchor_status_by_year_source"]
        self.assertEqual(cross["2580"]["2025"]["written_window_mature"]["image_analysis"], 1)
        self.assertEqual(cross["2580"]["2025"]["written_window_not_mature"]["image_analysis"], 1)
        self.assertEqual(cross["2582"]["before_2022"]["outside_anchor_period"]["change_analysis"], 1)
        self.assertEqual(cross["2582"]["unparseable_or_missing"]["missing_or_unusable"]["null"], 1)
        self.assertNotIn("2025-12-22", str(r))

    def test_source_mismatch_fails(self):
        rows = self.rows()
        rows[0] = ("2580", rows[0][1], "unknown")
        with self.pins(), self.assertRaisesRegex(c.Error, "prior_date_source_census_mismatch"):
            c._records(rows, time.monotonic() + 10)

    def test_readonly_exact_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "data.gpkg"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE UtfordAvverkningYta(Kommunnr TEXT COLLATE RTRIM, Avvdatum DATETIME, KallaDatum TEXT, geom BLOB)")
                rows = self.rows()
                rows[-1] = ("2501", "outside", "outside source")
                db.executemany("INSERT INTO UtfordAvverkningYta VALUES(?,?,?,X'FF')", rows)
            db.close()
            before = path.read_bytes()
            with self.pins():
                r = c._scan(path)
            self.assertEqual(r["other_four_digit_code_rows"], 1)
            self.assertNotIn("outside source", str(r))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_confirmation_first(self):
        with patch.object(c.source, "_review", side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error, "confirmation_required"):
                c.review(None)

    def test_member_pin(self):
        with patch.object(c, "_scan", side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error, "member_pin_mismatch"):
                c._inspect(None, {}, 0, 0, "bad")

    def test_deadline(self):
        with self.pins(), self.assertRaisesRegex(c.Error, "budget_denied"):
            c._records(self.rows(), time.monotonic() - 1)


if __name__ == "__main__":
    unittest.main()
