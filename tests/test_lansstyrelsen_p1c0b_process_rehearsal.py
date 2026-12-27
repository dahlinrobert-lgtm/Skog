"""Local synthetic-only pipe fault qualification, no provider calls."""
import signal
import sys
import unittest

from scripts import lansstyrelsen_p1c0b_process_rehearsal as b
from scripts import lansstyrelsen_p1c0a_synthetic_decode as a


@unittest.skipUnless(sys.platform == "linux", "Linux resource rehearsal only")
class ProcessTests(unittest.TestCase):
    def result(self, case, expected):
        row = b.run(case)
        self.assertEqual(row["result"], expected, row)
        self.assertEqual(row["attempts"], 1)
        self.assertLessEqual(row["input_bytes"], b.WIRE_CAP)
        self.assertLessEqual(row["response_bytes"], b.RESPONSE_CAP+1)
        self.assertEqual(row["decision"], "HOLD")
        self.assertTrue(all(v is False for k, v in row.items() if k.endswith("_allowed")))
        return row

    def test_exact_local_pipe(self):
        row = self.result("valid", "SYNTHETIC_PASS")
        self.assertEqual(row["input_bytes"], a.BASE64_CHARS)
        self.assertEqual(row["response_bytes"], len(b.encode(b.receipt("SYNTHETIC_PASS"))))
        self.assertEqual(row["exit_code"], 0)

    def test_truncated_envelope(self):
        self.assertEqual(self.result("truncated", "ENVELOPE_HOLD")["input_bytes"], a.BASE64_CHARS-4)

    def test_overlong_envelope(self):
        self.assertEqual(self.result("overlong", "ENVELOPE_HOLD")["input_bytes"], a.BASE64_CHARS+1)

    def test_equal_size_mutation(self):
        self.assertEqual(self.result("mutated", "ENVELOPE_HOLD")["input_bytes"], a.BASE64_CHARS)

    def test_expansion_cap(self):
        self.result("expansion", "DECODE_CAP_HOLD")

    def test_json_duplicate(self):
        self.result("json", "JSON_HOLD")

    def test_memory_limit(self):
        self.result("memory", "MEMORY_LIMIT")

    def test_cpu_limit(self):
        self.assertEqual(self.result("cpu", "EXIT_HOLD")["exit_code"], -signal.SIGKILL)

    def test_file_limit(self):
        self.result("file", "FILE_LIMIT")

    def test_deadline(self):
        self.assertEqual(self.result("stall", "DEADLINE_HOLD")["exit_code"], -signal.SIGKILL)

    def test_oversized_response(self):
        self.assertEqual(self.result("overresponse", "RESPONSE_CAP_HOLD")["response_bytes"], b.RESPONSE_CAP+1)

    def test_partial_and_wrong_receipt(self):
        self.result("partial_response", "RECEIPT_HOLD")
        self.result("wrong_receipt", "RECEIPT_HOLD")

    def test_nonzero_exit_overrides_good_receipt(self):
        row = self.result("exit_after_receipt", "EXIT_HOLD")
        self.assertEqual(row["exit_code"], 17)
        self.assertEqual(row["response_bytes"], len(b.encode(b.receipt("SYNTHETIC_PASS"))))

    def test_no_arbitrary_input(self):
        for bad in (None, b"valid", "/tmp/file", "https://example.invalid", "real"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    b.run(bad)


if __name__ == "__main__":
    unittest.main()
