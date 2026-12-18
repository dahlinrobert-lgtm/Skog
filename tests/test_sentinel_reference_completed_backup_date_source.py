import contextlib
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_date_source as c


class DateSourceTests(unittest.TestCase):
    def fixture(self):
        return [("2580", "2024-01-01T00:00:00", "Förändringsanalys"),
                ("2580", "2024-01-02T00:00:00", "secret-other"),
                ("2580", None, "Uppgift saknas"),
                ("2582", "2025-01-01T00:00:00", None),
                ("2501", None, None)]

    @contextlib.contextmanager
    def pins(self):
        with patch.object(c.base, "EXPECTED_ROWS", 5), patch.object(c, "OBSERVED", {
            "2580": (3, 1, (0, 0, 0, 2, 0, 0)),
            "2582": (1, 0, (0, 0, 0, 0, 1, 0)),
        }):
            yield

    def test_exact_cross_tab_and_no_raw(self):
        with self.pins():
            r = c._records(self.fixture(), time.monotonic() + 10)
        cross = r["date_source_by_stored_year"]
        self.assertEqual(cross["2580"]["2024"]["change_analysis"], 1)
        self.assertEqual(cross["2580"]["2024"]["other_text"], 1)
        self.assertEqual(cross["2580"]["unparseable_or_missing"]["source_unspecified"], 1)
        self.assertEqual(cross["2582"]["2025"]["null"], 1)
        self.assertNotIn("secret-other", str(r))
        self.assertNotIn("2024-01-01", str(r))

    def test_classification_exact(self):
        for label, category in c.LABELS.items():
            self.assertEqual(c._category(label), category)
            self.assertEqual(c._category(label + " "), "other_text")
        self.assertEqual(c._category(" "), "blank")
        self.assertEqual(c._category(b"x"), "nontext")

    def test_prior_mismatch(self):
        rows = self.fixture()
        rows[0] = ("2580", "2023-01-01T00:00:00", "Bildanalys")
        with self.pins(), self.assertRaisesRegex(c.Error, "prior_attribute_census_mismatch"):
            c._records(rows, time.monotonic() + 10)

    def test_projection_denied(self):
        rows = self.fixture()
        rows[-1] = ("2501", None, "secret")
        with self.pins(), self.assertRaisesRegex(c.Error, "out_of_scope_source_projection_denied"):
            c._records(rows, time.monotonic() + 10)

    def test_deadline(self):
        with self.pins(), self.assertRaisesRegex(c.Error, "budget_denied"):
            c._records(self.fixture(), time.monotonic() - 1)

    def test_sql_readonly_and_exact_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "data.gpkg"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE UtfordAvverkningYta(Kommunnr TEXT COLLATE RTRIM, Avvdatum DATETIME, KallaDatum TEXT, geom BLOB)")
                rows = self.fixture()
                rows[-1] = ("2501", "secret-outside-date", "secret-outside-source")
                db.executemany("INSERT INTO UtfordAvverkningYta VALUES(?,?,?,X'FF')", rows)
            db.close()
            before = path.read_bytes()
            with self.pins():
                r = c._scan(path)
            self.assertEqual(r["other_four_digit_code_rows"], 1)
            self.assertNotIn("secret-outside", str(r))
            self.assertEqual(before, path.read_bytes())
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_confirmation_first(self):
        with patch.object(c.source, "_review", side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error, "confirmation_required"):
                c.review(None)

    def test_member_pin(self):
        with patch.object(c, "_scan", side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error, "member_pin_mismatch"):
                c._inspect(None, {}, 0, 0, "bad")

    def test_schema_source_pin(self):
        report = {"feature_tables": [{"columns": [{"name": "Kommunnr", "declared_type": "TEXT(4)"},
                  {"name": "Avvdatum", "declared_type": "DATETIME"}],
                  "geometry_type": "POLYGON", "geometry_column": "geom", "z": 0, "m": 0}],
                  "gpkg_user_version": 10400, "feature_columns_total": 20, "other_contents_count": 0}
        with patch.object(c, "_scan", side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error, "schema_pin_mismatch"):
                c._inspect(None, report, c.MEMBER_BYTES, c.MEMBER_CRC, c.MEMBER_SHA)


if __name__ == "__main__":
    unittest.main()

