"""Synthetic negative controls for offline authenticated-pin test identity evidence."""
import unittest
from scripts import ci_authenticated_pin_evidence as evidence

A = "test_one (tests.fixture.Case.test_one)"
B = "test_two (tests.fixture.Case.test_two)"
DIAG = 'SHARED_WRITER_PROGRESS {"matched": 1}'
def end(n):
    return "\n" + "-" * 70 + f"\nRan {n} test{'s' if n != 1 else ''} in 0.1s\n\nOK\n"

def simple(ids):
    return "\n".join(f"{i} ... ok" for i in ids) + end(len(ids))

class EvidenceTests(unittest.TestCase):
    def test_plain_and_interleaved_equivalent(self):
        ordinary = simple([A, B])
        interleaved = f"{A} ... {DIAG}\n{DIAG}\nok\n{B} ... ok" + end(2)
        hosted = f"{DIAG}\n{A} ... ok\n{B} ... ok" + end(2)
        for log in (ordinary, interleaved, hosted):
            self.assertEqual(evidence.parse_unittest(log, 2), [A, B])

    def test_known_diagnostics_with_variable_values(self):
        for prefix in evidence.DIAGNOSTICS:
            for n in (1, 123):
                log = f'{A} ... {prefix} {{"variable": {n}}}\nok' + end(1)
                self.assertEqual(evidence.parse_unittest(log, 1), [A])

    def test_repeat_identity_is_preserved(self):
        self.assertEqual(evidence.parse_unittest(simple([A, A]), 2), [A, A])

    def test_reject_invalid_or_incomplete_events(self):
        for body in (f"{A} ... FAIL", f"{A} ... ERROR", f"{A} ... skipped 'x'",
                     f"{A} ... {DIAG}", f"{A} ... {DIAG}\n{B} ... ok",
                     f"{A} ... {DIAG}\nFAIL", "ok", f"{A} ... UNKNOWN {{}}",
                     f"{A} ... SHARED_WRITER_PROGRESS []",
                     f"{A} ... SHARED_WRITER_PROGRESS {{", 
                     f'{A} ... SHARED_WRITER_PROGRESS {{"v": NaN}}\nok'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                evidence.parse_unittest(body + end(1), 1)

    def test_reject_terminal_and_count_mutations(self):
        baseline = simple([A])
        for log in (baseline.replace("Ran 1", "Ran 2"), baseline.replace("OK", "FAILED"),
                    baseline.replace("OK", ""), baseline + "OK\n", baseline + DIAG,
                    baseline.replace("-" * 70, ""), baseline.replace(" ... ok", " ... FAIL")):
            with self.subTest(log=log), self.assertRaises(ValueError):
                evidence.parse_unittest(log, 1)

    def test_compare_exact_counts_and_order(self):
        ids = [f"test_{n} (tests.fixture.Case.test_{n})" for n in range(219)]
        logs = [simple([A]), simple([A, B]), simple(ids)]
        result = evidence.compare(logs, logs)
        self.assertEqual(result["pass_occurrences"], 222)
        self.assertEqual(result["main_distinct_identities"], 219)
        with self.assertRaises(ValueError):
            evidence.compare(logs, [logs[0], logs[1], simple(ids[::-1])])
        with self.assertRaises(ValueError):
            evidence.compare(logs, [logs[0], logs[1], simple(ids[:-1] + [ids[0]])])
        with self.assertRaises(ValueError):
            evidence.summarize(logs[:2])

if __name__ == "__main__":
    unittest.main()
