"""Offline static guard check (requires PyYAML already available).
No GitHub dispatch, source access or collector import.
"""
import itertools
import re
from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[2]
GUARD = "github.ref == 'refs/heads/main' && (github.event_name == 'schedule' || github.event_name == 'workflow_dispatch')"
WORKFLOWS = {
    "collect-samrad.yml": ("collect", "27 6 * * *", (
        "Collect point, line and polygon layers",
        "Build and validate combined harvest event bundle",
        "Create or update Samråd snapshot pull request",
    ), ()),
    "skogsstyrelsen-rewetting-archive.yml": ("archive", "37 5 * * *", (
        "Collect and validate rewetting agreement polygons",
        "Publish snapshot and history",
    ), ("Upload collection report",)),
    "skogsstyrelsen-monthly-source-audit.yml": ("audit", "17 7 1 * *", (
        "Collect complete Samråd pilot layers",
        "Snapshot completed-harvest pilot layer",
        "Probe planned-harvest notification service",
        "Create or update monthly snapshot pull request",
    ), ("Upload planned-harvest probe report",)),
}


class GuardTests(unittest.TestCase):
    def test_exact_step_conditions_and_matrix(self):
        for file, (job, cron, normal, report) in WORKFLOWS.items():
            parsed = yaml.load((ROOT / ".github/workflows" / file).read_text(
                encoding="utf-8"), Loader=yaml.BaseLoader)
            steps = parsed["jobs"][job]["steps"]
            by_name = {s["name"]: s for s in steps if "name" in s}
            self.assertEqual(parsed["on"]["schedule"], [{"cron": cron}])
            self.assertIn("pull_request", parsed["on"])
            self.assertIn("workflow_dispatch", parsed["on"])
            self.assertEqual("push" in parsed["on"], file == "collect-samrad.yml")
            tests = [s for s in steps if s.get("name", "").startswith("Test ")]
            self.assertEqual(len(tests), 1)
            self.assertNotIn("if", tests[0])
            for name in normal + report:
                step = by_name[name]
                expected_guard = ("always() && " if name in report else "") + GUARD
                self.assertEqual(step["if"], expected_guard)
                actual = step["if"]
                required_ref = re.search(r"github.ref == '([^']+)'", actual).group(1)
                allowed_events = re.findall(r"github.event_name == '([^']+)'", actual)
                runs_on_failure = actual.startswith("always() && ")
                for event, ref, prior_ok in itertools.product(
                    ("schedule", "workflow_dispatch", "pull_request", "push",
                     "pull_request_target", "workflow_call", "unknown"),
                    ("refs/heads/main", "refs/heads/topic", "refs/tags/v1",
                     "refs/pull/42/merge", ""),
                    (True, False),
                ):
                    with self.subTest(file=file, step=name, event=event,
                                      ref=ref, prior_ok=prior_ok):
                        # Restricted evaluation of the exact asserted guard, not an
                        # arbitrary GitHub expression interpreter.
                        decision = (ref == required_ref and event in allowed_events
                                    and (prior_ok or runs_on_failure))
                        expected = ((event, ref) in {
                            ("schedule", "refs/heads/main"),
                            ("workflow_dispatch", "refs/heads/main"),
                        } and (prior_ok or name in report))
                        self.assertEqual(decision, expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
