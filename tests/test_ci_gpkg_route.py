import copy
import itertools
import os
import subprocess
import textwrap
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import ci_gpkg_route as route

ROOT = Path(__file__).resolve().parents[1]
REV = "a" * 40


def fixtures(n, mode="sparse"):
    digest, counts, modules, _, _ = route.shard.plan(ROOT, 1, 0)
    q, remainder = divmod(counts[2], len(modules))
    grouped = {m: [f"test_{j:03} ({m}.Case.test_{j:03})" for j in range(q + (i < remainder))]
               for i, m in enumerate(modules)}
    main = [v for m in modules for v in grouped[m]]
    reports = {}
    for i in range(n):
        _, _, _, selected, steps = route.shard.plan(ROOT, n, i)
        evidence = []
        for k, cmd in steps:
            s = dict(index=k, command=cmd, seconds=1)
            if k in (0, 3):
                s["packages"] = ["pip==1"]
            elif k in (1, 2):
                s["identities"] = s["discovered"] = [f"test_{j} (topology{k}.Case.test_{j})" for j in range(counts[k-1])]
            else:
                s.update(discovered=main, identities=[v for m in selected for v in grouped[m]])
            evidence.append(s)
        reports[i] = dict(revision=REV, workflow_sha256=digest, n=n, i=i, mode=mode,
                          checkout=dict(tracked=100, materialized=20 if mode=="sparse" else 100,
                                        excluded_tracked=80, excluded_materialized=0 if mode=="sparse" else 80, bytes=123),
                          runtime=dict.fromkeys(("python", "system", "machine", "image_os", "image_version", "sqlite"), "fixture"),
                          elapsed=10, steps=evidence)
    return reports


class RouteTests(unittest.TestCase):
    def test_exclusive_route_exhaustive(self):
        for r, s, p in itertools.product(("serial", "parallel", "", "invalid"),
                                         ("success", "skipped", "failure", "cancelled", "", "neutral"),
                                         ("success", "skipped", "failure", "cancelled", "", "neutral")):
            with self.subTest(route=r, serial=s, parallel=p):
                if (r,s,p) == ("serial","success","skipped"):
                    self.assertEqual(route.route_size(r,s,p), 1)
                elif (r,s,p) == ("parallel","skipped","success"):
                    self.assertEqual(route.route_size(r,s,p), 4)
                else:
                    with self.assertRaises(ValueError):
                        route.route_size(r,s,p)

    def test_both_routes_and_checkout_modes(self):
        for mode in ("full","sparse"):
            a = route.validate(fixtures(1,mode), ROOT, REV, mode, 1)
            b = route.validate(fixtures(4,mode), ROOT, REV, mode, 4)
            self.assertTrue(a["complete"] and b["complete"])
            self.assertEqual(a["identities"], b["identities"])
            self.assertEqual(a["packages"], b["packages"])

    def test_adversarial_evidence(self):
        cases = [
            lambda r: r.pop(3),
            lambda r: r[1].update(revision="wrong"),
            lambda r: r[1].update(workflow_sha256="wrong"),
            lambda r: r[1].update(mode="full"),
            lambda r: r[1].update(i=0),
            lambda r: r[1]["runtime"].update(image_version="other"),
            lambda r: r[1]["checkout"].update(excluded_materialized=1),
            lambda r: r[1]["checkout"].update(materialized=21),
            lambda r: r[1]["steps"][0]["packages"].append("extra==1"),
            lambda r: r[0]["steps"][1]["identities"].pop(),
            lambda r: r[1]["steps"].insert(1,r[0]["steps"][1]),
            lambda r: r[1]["steps"][-1]["identities"].pop(),
            lambda r: r[1]["steps"][-1]["identities"].reverse(),
            lambda r: r[1]["steps"][-1]["discovered"].pop(),
            lambda r: r[1]["steps"][-1].update(discovered=list(reversed(r[1]["steps"][-1]["discovered"]))),
            lambda r: r[1]["steps"][-1].update(command="python -m unittest"),
            lambda r: r[1].update(elapsed=0.1),
            lambda r: r[1]["steps"][-1].update(seconds=float("nan")),
        ]
        for j, mutate in enumerate(cases):
            with self.subTest(case=j):
                r = fixtures(4)
                # Isolate shared fixture arrays so mutations cannot change the independent reference.
                r = {i:copy.deepcopy(v) for i,v in r.items()}
                for report in r.values():
                    for step in report["steps"]:
                        if "identities" in step:
                            step["identities"] = list(step["identities"])
                mutate(r)
                with self.assertRaises(ValueError):
                    route.validate(r, ROOT, REV, "sparse", 4)

    def test_discovery_uses_unittest_loader_and_rejects_wrong_count(self):
        class Fixture(unittest.TestCase):
            def test_alpha(self):
                raise AssertionError("discovery must never execute test")
            def test_beta(self):
                raise AssertionError("discovery must never execute test")
        Fixture.__qualname__ = "Fixture"
        suite = unittest.TestLoader().loadTestsFromTestCase(Fixture)
        with patch.object(route.gate, "profile", return_value=("digest", (10,1,2), ["", "", "", "", "python -m unittest tests.fixture -v"])), \
             patch.object(unittest.TestLoader, "loadTestsFromNames", return_value=suite):
            self.assertEqual(route.discover(ROOT,4), [str(t) for t in suite])
        with patch.object(route.gate,"profile",return_value=("digest",(10,1,3),["","","","","python -m unittest tests.fixture -v"])), \
             patch.object(unittest.TestLoader,"loadTestsFromNames",return_value=suite), self.assertRaises(ValueError):
            route.discover(ROOT,4)

    def test_versioned_route_selection(self):
        # Exercise the actual shell from the permanent workflow, not a second implementation.
        raw = (ROOT / route.gate.WORKFLOW).read_text()
        if "id: select" not in raw:
            self.skipTest("historical rehearsal workflow")
        block = raw.split("id: select", 1)[1].split("        run: |\n", 1)[1].split("  parallel:", 1)[0]
        shell = textwrap.dedent(block).strip()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / ".github/gpkg-test-route.txt"
            p.parent.mkdir()
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, text=True).strip()
            git("init", "-q")
            git("config", "user.email", "fixture@example.test")
            git("config", "user.name", "fixture")
            for configured in ("parallel", "serial", "invalid"):
                p.write_text(configured + "\n")
                git("add", ".")
                git("commit", "-qm", "fixture")
                revision = git("rev-parse", "HEAD")
                for event, requested in itertools.product(("pull_request", "push", "workflow_dispatch", "other"),
                                                           ("configured", "parallel", "serial", "invalid")):
                    output = root / "output"
                    output.unlink(missing_ok=True)
                    env = dict(os.environ, GITHUB_SHA=revision, EVENT=event, REQUESTED=requested,
                               GPKG_CHECKOUT_MODE="sparse", GITHUB_OUTPUT=str(output))
                    proc = subprocess.run(["bash", "-c", shell], cwd=root, env=env, capture_output=True)
                    valid = configured != "invalid" and (
                        event in ("pull_request", "push") and requested == "configured" or
                        event == "workflow_dispatch" and requested in ("configured", "parallel", "serial"))
                    with self.subTest(configured=configured, event=event, requested=requested):
                        self.assertEqual(proc.returncode == 0, valid)
                        if valid:
                            selected = configured if requested == "configured" else requested
                            self.assertEqual(output.read_text(), "selected=" + selected + "\n")
                        else:
                            self.assertFalse(output.exists())

    def test_report_set(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):
                route.read_reports(root,1)
            p=root/"gpkg-route-1-0"/"report.json"
            p.parent.mkdir()
            p.write_text("{}")
            self.assertEqual(route.read_reports(root,1),{0:{}})
            (root/"unexpected").write_text("{}")
            with self.assertRaises(ValueError):
                route.read_reports(root,1)


if __name__ == "__main__":
    unittest.main()
