"""Only synthetic JSON, never supplier metadata or real delivery bytes."""
import hashlib
import json
import unittest

from scripts import topografi50_delivery_review_fixture as review


BUDGET = review.FixtureBudget(archive_bytes=1024, expanded_bytes=4096,
                              scratch_bytes=5120, members=4)
RECORD = {**review.SCOPE, "archive_exact_bytes": 1024,
          "planned_expanded_ceiling_bytes": 4096, "planned_member_ceiling": 4}


def encode(record):
    return json.dumps(record).encode("utf-8")


def check(raw=None, budget=BUDGET):
    raw = encode(RECORD) if raw is None else raw
    return review.review_fixture(raw, hashlib.sha256(raw).hexdigest(), budget)


class ReviewTests(unittest.TestCase):
    def test_exact_budget_boundaries_and_negative_flags(self):
        report = check()
        self.assertEqual(report["status"], "synthetic_delivery_review_complete")
        self.assertTrue(report["scope_checked"])
        self.assertTrue(report["review_digest_checked"])
        self.assertTrue(report["fixture_budget_checked"])
        for flag in ("real_delivery_verified", "supplier_checksum_verified",
                     "actual_archive_inspected", "commercial_rights_verified",
                     "download_authorized", "customer_publication"):
            self.assertIs(report[flag], False)

    def test_dirty_review_bytes(self):
        original = encode(RECORD)
        with self.assertRaisesRegex(review.ReviewError, "^review_digest$"):
            review.review_fixture(original + b" ", hashlib.sha256(original).hexdigest(), BUDGET)

    def test_national_other_county_subscription_and_other_theme(self):
        for changed in ({"geographic_scope": "national"}, {"county_code": "01"},
                        {"county_code": 25}, {"delivery_kind": "subscription"},
                        {"theme": "hydrografi"}, {"fixture_only": False}):
            with self.subTest(changed=changed):
                with self.assertRaisesRegex(review.ReviewError, "^fixture_scope_denied$"):
                    check(encode({**RECORD, **changed}))

    def test_crs_format_license_version_and_types(self):
        for changed in ({"crs": 4326}, {"crs": 3006.0}, {"format": "Shapefile"},
                        {"license_declared": "CC-BY-4.0"}, {"document_version": "2027.01"},
                        {"contract_version": True}, {"fixture_only": 1}):
            with self.subTest(changed=changed):
                with self.assertRaisesRegex(review.ReviewError, "^fixture_scope_denied$"):
                    check(encode({**RECORD, **changed}))

    def test_missing_and_unreviewed_fields_denied(self):
        for key in RECORD:
            with self.subTest(key=key):
                value = dict(RECORD)
                del value[key]
                with self.assertRaisesRegex(review.ReviewError, "^review_invalid$"):
                    check(encode(value))
        for key in ("url", "token", "order_id", "download_authorized", "budget"):
            with self.subTest(key=key):
                with self.assertRaisesRegex(review.ReviewError, "^review_invalid$"):
                    check(encode({**RECORD, key: "synthetic-untrusted"}))

    def test_duplicate_keys_denied(self):
        raw = encode(RECORD)[:-1] + b', "county_code": "25"}'
        with self.assertRaisesRegex(review.ReviewError, "^review_invalid$"):
            check(raw)

    def test_wrong_json_encoding_non_object_and_constants(self):
        for raw in (b"[]", b"null", b"{", b'{"a":NaN}', b'{"a":Infinity}',
                    b'{"a":"\xff"}', encode(RECORD).decode().encode("utf-16")):
            with self.subTest(raw_type=type(raw)):
                with self.assertRaisesRegex(review.ReviewError, "^review_invalid$"):
                    check(raw)

    def test_input_size(self):
        for raw in (b"", b"x" * (review.MAX_REVIEW_BYTES + 1)):
            with self.assertRaisesRegex(review.ReviewError, "^review_size$"):
                check(raw)

    def test_exact_byte_and_member_integer_types(self):
        for key in review.NUMERIC_FIELDS:
            for val in (0, -1, True, 1.0, "1024", None, 10**20):
                with self.subTest(key=key, val=val):
                    with self.assertRaisesRegex(review.ReviewError, "^review_sizes_invalid$"):
                        check(encode({**RECORD, key: val}))

    def test_budget_is_separate_and_bounded(self):
        for budget in (None, {}, review.FixtureBudget(True, 4096, 5120, 4),
                       review.FixtureBudget(1024, 4096, 10**20, 4),
                       review.FixtureBudget(1024, 4096, 5120, 129)):
            with self.assertRaisesRegex(review.ReviewError, "^fixture_budget_invalid$"):
                check(budget=budget)

    def test_archive_budget_one_byte_over(self):
        with self.assertRaisesRegex(review.ReviewError, "^archive_budget_exceeded$"):
            check(encode({**RECORD, "archive_exact_bytes": 1025}))

    def test_expanded_budget_one_byte_over(self):
        with self.assertRaisesRegex(review.ReviewError, "^expanded_budget_exceeded$"):
            check(encode({**RECORD, "planned_expanded_ceiling_bytes": 4097}))

    def test_member_budget_one_over(self):
        with self.assertRaisesRegex(review.ReviewError, "^member_budget_exceeded$"):
            check(encode({**RECORD, "planned_member_ceiling": 5}))

    def test_scratch_simultaneous_archive_and_expanded(self):
        with self.assertRaisesRegex(review.ReviewError, "^scratch_budget_exceeded$"):
            check(budget=review.FixtureBudget(1024, 4096, 5119, 4))

    def test_error_does_not_echo_input(self):
        raw = encode({**RECORD, "county_code": "synthetic-private-marker"})
        with self.assertRaises(review.ReviewError) as err:
            check(raw)
        self.assertEqual(str(err.exception), "fixture_scope_denied")
