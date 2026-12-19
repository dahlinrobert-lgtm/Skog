import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_http_status_contract as m


class HttpStatusContractTests(unittest.TestCase):
    def assert_blocked(self, value):
        self.assertEqual(value["status"], "blocked")
        for flag in m.FLAGS:
            self.assertIs(value[flag], False)

    def test_all_500_codes_both_roles(self):
        for index, role in enumerate(("tree_height", "scan_date")):
            for status in range(100, 600):
                with self.subTest(index=index, status=status):
                    value = m.classify_status(index, status)
                    self.assertEqual(value["service"], role)
                    self.assertEqual(value["http_status"], status)
                    expected = ("informational", "success", "redirect",
                                "client_error", "server_error")[status // 100 - 1]
                    self.assertEqual(value["http_status_class"], expected)
                    self.assertEqual(value["reason"], "http_200_unvalidated" if status == 200 else "http_status")
                    self.assert_blocked(value)
                    self.assertEqual(m.validate_receipt(value, index), value)

    def test_no_status_remains_unknown(self):
        for index in (0, 1):
            value = m.classify_status(index, None)
            self.assertIsNone(value["http_status"])
            self.assertIsNone(value["http_status_class"])
            self.assertEqual(value["reason"], "http_status_unavailable")
            self.assert_blocked(value)
            self.assertEqual(m.validate_receipt(value, index), value)

    def test_invalid_status_strict_types_and_bounds(self):
        class Integer(int):
            pass
        for status in (99, 600, -1, 10**50, True, False, 403.0, "403",
                       "PRIVATE_UNTRUSTED", b"403", [], {}, Integer(403)):
            with self.subTest(status_type=type(status)):
                with self.assertRaisesRegex(m.Blocked, "^invalid_http_status$"):
                    m.classify_status(0, status)

    def test_invalid_role(self):
        for index in (-1, 2, True, False, None, "0", 0.0):
            with self.assertRaisesRegex(m.Blocked, "^request_outside_plan$"):
                m.classify_status(index, 403)
            with self.assertRaisesRegex(m.Blocked, "^request_outside_plan$"):
                m.validate_receipt({}, index)

    def test_200_never_authorizes_schema_or_execution(self):
        value = m.classify_status(0, 200)
        self.assertEqual(value["reason"], "http_200_unvalidated")
        self.assert_blocked(value)

    def test_wrong_role_and_derived_fields(self):
        good = m.classify_status(0, 403)
        with self.assertRaisesRegex(m.Blocked, "^invalid_diagnostic_receipt$"):
            m.validate_receipt(good, 1)
        for changes in ({"service_index": False}, {"service": "scan_date"},
                        {"contract": "other"}, {"reason": "http_200_unvalidated"},
                        {"http_status_class": "redirect"}, {"http_status": 302},
                        {"http_status": True}, {"http_status": "403"},
                        {"http_status": None}, {"status": "schema_observed"}):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(m.Blocked, "^invalid_diagnostic_receipt$"):
                    m.validate_receipt({**good, **changes}, 0)

    def test_authority_mutations(self):
        good = m.classify_status(1, 503)
        for flag in m.FLAGS:
            for value in (True, 0, None, "false"):
                with self.assertRaisesRegex(m.Blocked, "^invalid_diagnostic_receipt$"):
                    m.validate_receipt({**good, flag: value}, 1)

    def test_extra_missing_and_non_mapping_fields(self):
        good = m.classify_status(0, 302)
        for key in ("Location", "headers", "body", "reason_phrase", "url",
                    "exception", "credential", "retry", "redirect_target"):
            with self.assertRaisesRegex(m.Blocked, "^invalid_diagnostic_receipt$"):
                m.validate_receipt({**good, key: "PRIVATE_UNTRUSTED"}, 0)
        for key in good:
            with self.assertRaisesRegex(m.Blocked, "^invalid_diagnostic_receipt$"):
                m.validate_receipt({k: v for k, v in good.items() if k != key}, 0)
        for value in (None, [], "", {1: "PRIVATE_UNTRUSTED"}):
            with self.assertRaisesRegex(m.Blocked, "^invalid_diagnostic_receipt$"):
                m.validate_receipt(value, 0)

    def test_canonical_copy_exact_and_bounded(self):
        value = m.classify_status(1, 429)
        canonical = m.validate_receipt(value, 1)
        self.assertIsNot(canonical, value)
        self.assertLess(len(json.dumps(canonical)), 512)
        self.assertEqual(canonical["http_status"], 429)
        value["http_status"] = 500
        self.assertEqual(canonical["http_status"], 429)

    def test_cli_always_inert(self):
        for args in ([], ["403"], ["--confirm-owner-one-shot-root-metadata-only", "PRIVATE_UNTRUSTED"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", m.__file__, *args],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["network_requests"], 0)
            self.assertEqual(payload["reason"], "offline_diagnostic_only")
            self.assertNotIn("PRIVATE_UNTRUSTED", result.stdout.decode())
            self.assert_blocked(payload)


if __name__ == "__main__":
    unittest.main()
