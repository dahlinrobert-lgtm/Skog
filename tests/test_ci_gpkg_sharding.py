import copy
from pathlib import Path
import unittest

from scripts import ci_gpkg_sharding as shard

ROOT = Path(__file__).resolve().parents[1]
REV = "a" * 40


class ShardingTests(unittest.TestCase):
    def setUp(self):
        digest, counts, commands = shard.gate.profile(ROOT)
        modules = commands[4].split()[3:-1]
        q, r = divmod(counts[2], len(modules))
        identities = {m: [f"test_{j:03} ({m}.Case.test_{j:03})" for j in range(q + (i < r))]
                      for i, m in enumerate(modules)}
        self.reports = {}
        for n, i in sorted(shard.COHORTS):
            _, _, _, selected, steps = shard.plan(ROOT, n, i)
            result = []
            for index, command in steps:
                evidence = dict(index=index, command=command, seconds=1.0)
                if index in (0, 3):
                    evidence["packages"] = ["pip==1"]
                elif index in (1, 2):
                    evidence["identities"] = [f"test_{j} (topology{index}.Case.test_{j})" for j in range(counts[index-1])]
                else:
                    evidence["identities"] = [x for m in selected for x in identities[m]]
                result.append(evidence)
            self.reports[n, i] = dict(revision=REV, workflow_sha256=digest, n=n, i=i,
                                     checkout=dict(excluded_materialized=0, excluded_tracked=100),
                                     runtime=dict.fromkeys(("python", "system", "machine", "image_os",
                                                            "image_version", "sqlite"), "fixture"),
                                     steps=result)

    def test_exact_parity(self):
        summary = shard.compare(self.reports, ROOT, REV)
        self.assertTrue(summary["exact_parity"])
        self.assertEqual([x["shards"] for x in summary["routes"]], [1, 2, 4])

    def test_corruptions_fail_closed(self):
        cases = [
            lambda r: r.pop((4, 3)),
            lambda r: r[2, 1].update(revision="b" * 40),
            lambda r: r[2, 1].update(workflow_sha256="bad"),
            lambda r: r[2, 1]["runtime"].update(image_version="other"),
            lambda r: r[2, 1]["checkout"].update(excluded_materialized=1),
            lambda r: r[2, 1]["steps"][0]["packages"].append("extra==1"),
            lambda r: r[2, 1]["steps"][-1]["identities"].pop(),
            lambda r: r[2, 1]["steps"][-1]["identities"].append(r[2, 1]["steps"][-1]["identities"][0]),
            lambda r: r[2, 1]["steps"][-1]["identities"].reverse(),
            lambda r: r[2, 1]["steps"][-1].update(command="python -m unittest"),
            lambda r: r[2, 1]["steps"][-1].update(seconds=float("nan")),
            lambda r: r[2, 0]["steps"][1]["identities"].pop(),
            lambda r: r[2, 1]["steps"].insert(1, r[2, 0]["steps"][1]),
            lambda r: r[4, 0]["steps"][-1]["identities"].__setitem__(0, r[4, 1]["steps"][-1]["identities"][0]),
        ]
        for j, mutate in enumerate(cases):
            with self.subTest(case=j):
                reports = copy.deepcopy(self.reports)
                mutate(reports)
                with self.assertRaises(ValueError):
                    shard.compare(reports, ROOT, REV)

    def test_new_module_kept_and_order_preserved(self):
        modules = ["tests.test_new", *list(shard.WEIGHTS)[:9]]
        for n in (1, 2, 4):
            groups = shard.assignments(modules, n)
            self.assertCountEqual([m for g in groups for m in g], modules)
            for g in groups:
                self.assertEqual(g, [m for m in modules if m in g])

    def test_failed_or_skipped_actual_runner_protocol_rejected(self):
        for result in ("FAIL", "skipped 'fixture'", "ERROR", "expected failure"):
            with self.subTest(result=result), self.assertRaises(ValueError):
                shard.gate.parse_tests(f"test_foo (tests.test_new.Case.test_foo) ... {result}\nRan 1 test in 1.0s\nOK")


if __name__ == "__main__":
    unittest.main()
