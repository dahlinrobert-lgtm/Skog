"""Diagnostic-only timestamp validation through the exact pinned schema."""
import unittest
from scripts.samrad_combined_schema import valid_date_time, strict_format_checker
from scripts.samrad_combined_audit_cli import load_schema_check
from scripts.samrad_history_host import ROOT


class CombinedSchemaTests(unittest.TestCase):
    def test_valid_calendar_and_offsets(self):
        for stamp in ("2024-02-29T23:59:59Z", "2026-01-01t00:00:00.123z",
                      "2026-12-31T12:34:56+01:00", "2026-12-31T00:00:00-00:00"):
            self.assertTrue(valid_date_time(stamp), stamp)

    def test_reject_invalid_or_ambiguous_timestamps(self):
        for stamp in ("2026-02-29T00:00:00Z", "2026-04-31T00:00:00Z",
                      "2026-01-01T24:00:00Z", "2026-01-01T00:00:60Z",
                      "2026-01-01T00:00:00+24:00", "2026-01-01T00:00:00+01:60",
                      "2026-01-01T00:00:00", "2026-01-01 00:00:00Z",
                      "2026-01-01T00:00:00.Z", "not-a-date-time", "0000-01-01T00:00:00Z"):
            self.assertFalse(valid_date_time(stamp), stamp)

    def test_instance_only_and_exact_pinned_validator(self):
        from jsonschema import FormatChecker
        global_before = dict(FormatChecker.checkers)
        check = strict_format_checker()
        self.assertFalse(check.conforms("not-a-date-time", "date-time"))
        self.assertTrue(check.conforms("2026-01-01T00:00:00Z", "date-time"))
        self.assertEqual(global_before, FormatChecker.checkers)
        validate = load_schema_check(ROOT)
        bundle = dict(schema_version=1, generated_at="2026-01-01T00:00:00Z",
                      source_runs=[], observations=[], events=[], evidence=[], relationships=[], chains=[])
        self.assertTrue(validate(bundle))
        self.assertFalse(validate(dict(bundle, generated_at="2026-02-30T00:00:00Z")))
        self.assertFalse(validate(dict(bundle, generated_at="2026-01-01T00:00:00")))
        self.assertFalse(validate(dict(bundle, generated_at=123)))
        self.assertEqual(global_before, FormatChecker.checkers)


if __name__ == "__main__":
    unittest.main()
