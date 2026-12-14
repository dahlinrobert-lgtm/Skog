import unittest
from scripts.summarize_private_property_managed_load import parse


def line(count, **changes):
    data = dict(readers=count, elapsed_s=1.0, revoke_ms=10.0,
                attempts_per_s=100.0, p95_ms=1.0, lock_wait_p95_ms=0.1,
                successful=100, blocked=6*count, lock_timeouts=0,
                post_commit_blocked=5*count)
    data.update(changes)
    import json
    return "2026-12-14T00:00:00Z MANAGED_LOAD " + json.dumps(data)


class ManagedLoadSummaryTests(unittest.TestCase):
    def setUp(self):
        self.log = "\n".join(line(n) for n in (1, 2, 4, 8))

    def test_complete_run(self):
        result = parse(self.log)
        self.assertEqual([v["readers"] for v in result], [1, 2, 4, 8])
        self.assertEqual([v["post_commit_blocked"] for v in result], [5, 10, 20, 40])

    def test_repeated_balanced_runs(self):
        result = parse(self.log + "\n" + "\n".join(line(n, revoke_ms=20) for n in (1, 2, 4, 8)))
        self.assertEqual(result[0]["runs"], 2)
        self.assertEqual(result[0]["revoke_ms_median"], 15)

    def test_missing_and_unbalanced_fail(self):
        with self.assertRaises(ValueError):
            parse("\n".join(line(n) for n in (1, 2, 4)))
        with self.assertRaises(ValueError):
            parse(self.log + "\n" + line(8))

    def test_safety_failure_rejected(self):
        for changed in (dict(post_commit_blocked=0), dict(lock_timeouts=1),
                        dict(blocked=0), dict(successful=0)):
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    parse("\n".join(line(n, **(changed if n == 4 else {})) for n in (1, 2, 4, 8)))

    def test_invalid_finite_and_schema(self):
        for changed in (dict(p95_ms=float("nan")), dict(revoke_ms=-1),
                        dict(readers=True), dict(successful=True),
                        dict(elapsed_s=0)):
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    parse("\n".join(line(n, **(changed if n == 4 else {})) for n in (1, 2, 4, 8)))
