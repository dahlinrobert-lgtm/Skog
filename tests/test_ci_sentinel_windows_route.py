import copy
from pathlib import Path
import tempfile
import json
import subprocess
import unittest

from scripts import ci_sentinel_windows_route as r

REV = "a" * 40
DIGEST = "b" * 64


def raw_workflow():
    return subprocess.check_output(["git", "show", f"HEAD:{r.b.WORKFLOW}"])


def reports(commands, n):
    return {i: dict(revision=REV, workflow_sha256=DIGEST,
                    runtime=["3.12 fixture", "AMD64", "win", "fixture"], n=n, i=i,
                    elapsed=100.0,
                    results={str(j): dict(seconds=1.0, identities=[
                        f"test_{k} (m{j}.C.test_{k})" for k in range(commands[j][1])])
                        for j in r.split(commands, n)[i]}) for i in range(n)}


class RouteTests(unittest.TestCase):
    def test_strict_source_and_forward_addition(self):
        raw = raw_workflow()
        commands = r.plan(raw)
        self.assertGreaterEqual(len(commands), 37)
        self.assertGreaterEqual(sum(c for _, c in commands), 684)
        pattern = "test_sentinel_reference_ci_new_fixture.py"
        extra = ('      - name: Synthetic added command\n        run: python -I -S -B -c "'
                 + r.b.TEMPLATE.format(pattern=pattern, count=3) + '"\n').encode()
        self.assertEqual(r.plan(raw + extra), commands + [(pattern, 3)])
        for bad in (raw.replace(b'python-version: \'3.12\'', b'python-version: \'3.13\''),
                    raw + b'      - run: echo unsafe\n',
                    raw + extra + extra,
                    raw.replace(b'assert suite.countTestCases() == 13;', b'assert suite.countTestCases() == 1;'),
                    raw.replace(b'python -I -S -B -c', b'python -S -B -c'),
                    raw.replace(b'jobs:\n', b'defaults:\n  run:\n    shell: bash\njobs:\n')):
            with self.assertRaises(ValueError):
                r.plan(bad)

    def test_exclusive_status_gate(self):
        self.assertEqual(r.route_size("serial", "success", "skipped"), 1)
        self.assertEqual(r.route_size("parallel", "skipped", "success"), 2)
        for route in ("serial", "parallel", "invalid"):
            for serial in ("success", "skipped", "failure", "cancelled"):
                for parallel in ("success", "skipped", "failure", "cancelled"):
                    if (route, serial, parallel) in (("serial", "success", "skipped"),
                                                     ("parallel", "skipped", "success")):
                        continue
                    with self.assertRaises(ValueError):
                        r.route_size(route, serial, parallel)

    def test_route_reports_and_mutations(self):
        commands = r.plan(raw_workflow())
        serial = r.validate(REV, commands, DIGEST, 1, reports(commands, 1))
        parallel = r.validate(REV, commands, DIGEST, 2, reports(commands, 2))
        self.assertEqual(serial["identities"], parallel["identities"])
        for n in (1, 2):
            self.assertEqual(sorted(j for g in r.split(commands, n) for j in g),
                             list(range(len(commands))))
        for mutation in ("omit", "extra", "revision", "digest", "runtime", "identity",
                         "duplicate", "count", "elapsed"):
            with self.subTest(mutation=mutation):
                rr = copy.deepcopy(reports(commands, 2))
                group = rr[0]["results"]
                k = next(iter(group))
                if mutation == "omit":
                    del rr[1]
                elif mutation == "extra":
                    group["999"] = group[k]
                elif mutation == "revision":
                    rr[0]["revision"] = "c" * 40
                elif mutation == "digest":
                    rr[0]["workflow_sha256"] = "c" * 64
                elif mutation == "runtime":
                    rr[1]["runtime"] = ["other"] * 4
                elif mutation == "identity":
                    group[k]["identities"][0] = "bad identity"
                elif mutation == "duplicate":
                    group[k]["identities"][0] = group[k]["identities"][1]
                elif mutation == "count":
                    group[k]["identities"].pop()
                else:
                    rr[0]["elapsed"] = -1
                with self.assertRaises(ValueError):
                    r.validate(REV, commands, DIGEST, 2, rr)

    def test_direct_serial_gate_and_current_canonical_commands(self):
        raw = raw_workflow()
        commands = r.plan(raw)
        self.assertGreaterEqual(len(commands), 38)
        self.assertGreaterEqual(sum(c for _, c in commands), 708)
        summary = r.verify_direct_serial(REV, commands, DIGEST, "serial", "success", "skipped")
        self.assertEqual(summary["expected_test_count"], sum(c for _, c in commands))
        self.assertNotIn("reported_passes", summary)
        self.assertNotIn("identities", summary)
        for args in (("parallel", "skipped", "success"), ("serial", "success", "success"),
                     ("serial", "failure", "skipped"), ("serial", "success", "cancelled")):
            with self.assertRaises(ValueError):
                r.verify_direct_serial(REV, commands, DIGEST, *args)
        if b"  laser-windows-serial:\n" in raw:
            for bad in (raw.replace(b"    if: needs.windows-route-plan.outputs.route == 'serial'",
                                    b"    if: always()"),
                        raw.replace(b"  laser-windows-synthetic:\n", b"  renamed-gate:\n")):
                with self.assertRaises(ValueError):
                    r.plan(bad)

    def test_artifacts_exclusive(self):
        commands = r.plan(raw_workflow())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i, report in reports(commands, 2).items():
                p = root / f"sentinel-route-2-{i}" / "report.json"
                p.parent.mkdir()
                p.write_text(json.dumps(report), encoding="utf-8")
            self.assertEqual(r.load_reports(root, 2), reports(commands, 2))
            with self.assertRaises(ValueError):
                r.load_reports(root, 1)
            (root / "unexpected.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                r.load_reports(root, 2)


if __name__ == "__main__":
    unittest.main()
