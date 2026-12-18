import pathlib
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

from scripts import rewetting_pilot_custody_retail_primary_candidate as p
from test_rewetting_pilot_custody_retail_review import row, raw, DATE

BASE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "rewetting_pilot_custody_retail_review.py"


class PrimaryCandidateTests(unittest.TestCase):
    def setUp(self):
        self.code = BASE.read_bytes()
        self.reviewer = p.load_reviewer(self.code)

    def test_exact_primary_preview_query(self):
        query = urlsplit(p.URL)
        self.assertEqual((query.scheme, query.netloc, query.path, query.fragment),
                         ("https", "prices.azure.com", "/api/retail/prices", ""))
        self.assertEqual(parse_qs(query.query), {
            "api-version": ["2023-01-01-preview"], "meterRegion": ["'primary'"],
            "currencyCode": ["'USD'"], "$filter": [p.FILTER]})

    def test_scope_and_no_authority_no_socket(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            result = p.review(raw(row()), as_of=DATE, reviewer=self.reviewer)
        self.assertEqual(result["expected_url"], p.URL)
        self.assertNotEqual(result["baseline_validator_url"], p.URL)
        self.assertEqual(result["row_count"], 1)
        self.assertTrue(all(result[k] is False for k in p.FALSE_FLAGS))

    def test_mixed_primary_and_other_rejected_entirely(self):
        with self.assertRaises(p.Hold):
            p.review(raw(row(), row(isPrimaryMeterRegion=False)), as_of=DATE, reviewer=self.reviewer)

    def test_false_missing_null_int_string_rejected(self):
        missing = row()
        del missing["isPrimaryMeterRegion"]
        for r in (missing, *[row(isPrimaryMeterRegion=x) for x in (False, None, 1, "true")]):
            with self.subTest(r=r):
                with self.assertRaises(p.Hold):
                    p.review(raw(r), as_of=DATE, reviewer=self.reviewer)

    def test_original_other_gates_preserved(self):
        for data in (raw(), raw(row(), NextPageLink="next"), raw(row(skuName="hot zrs")),
                     raw(row(currencyCode="EUR")), raw(row(effectiveStartDate="2026-12-19T00:00:00Z")),
                     raw(row(unitPrice=.99)), raw(row(), row()), b'{"Count":1,"Count":1}'):
            with self.subTest(data=data):
                with self.assertRaises(p.Hold):
                    p.review(data, as_of=DATE, reviewer=self.reviewer)

    def test_exact_base_pin(self):
        for code in (self.code[:-1], self.code[:-1]+b" ", b"", bytearray(self.code)):
            with self.assertRaises(p.Hold):
                p.load_reviewer(code)

    def test_no_exec_of_changed_base(self):
        with patch("builtins.exec", side_effect=AssertionError("must not execute")):
            with self.assertRaises(p.Hold):
                p.load_reviewer(b"x" * p.BASE_REVIEW_BYTES)

    def test_read_reviewer_regular_only(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            f = root / "base.py"
            f.write_bytes(self.code)
            self.assertEqual(p.read_reviewer(f)["URL"], self.reviewer["URL"])
            link = root / "link"
            link.symlink_to(f)
            with self.assertRaises((p.Hold, OSError)):
                p.read_reviewer(link)
            with self.assertRaises((p.Hold, OSError)):
                p.read_reviewer(root)

    def test_plan_no_reviewer_no_network(self):
        with patch("sys.argv", ["primary", "--plan"]), patch("builtins.print") as out, patch("socket.socket", side_effect=AssertionError("no network")):
            self.assertEqual(p.main(), 0)
            out.assert_called_once_with(p.URL)

    def test_input_requires_reviewer_date(self):
        with patch("sys.argv", ["primary", "--input", "unknown"]), self.assertRaises(SystemExit):
            p.main()

    def test_cli_mixed_response_hold(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "raw.json"
            path.write_bytes(raw(row(isPrimaryMeterRegion=False)))
            with patch("sys.argv", ["primary", "--input", str(path), "--reviewer", str(BASE), "--as-of", DATE]), patch("builtins.print") as out:
                self.assertEqual(p.main(), 2)
                self.assertIn("hold_invalid_or_incomplete_response", out.call_args.args[0])
                self.assertNotIn("meterId", out.call_args.args[0])
