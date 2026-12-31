"""Offline gate ordering, exact fingerprint and workflow denial tests."""
import copy
import json
import os
import subprocess
import unittest
from unittest.mock import patch, Mock

from scripts import samrad_combined_audit_cli as cli
from scripts.samrad_archive_receipt import sha
from scripts.samrad_combined_replay import _report
from scripts.samrad_combined_transport import SYNTHETIC_TOKEN


def env():
    out = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
           "GITHUB_REPOSITORY": cli.REPOSITORY, "GITHUB_REF": "refs/heads/main",
           "GITHUB_WORKFLOW_REF": cli.WORKFLOW_REF, "GITHUB_RUN_ATTEMPT": "1",
           "GITHUB_ACTOR": cli.OWNER, "GITHUB_TRIGGERING_ACTOR": cli.OWNER,
           "CONFIRM_COMBINED_AUDIT": "true", "EXPECTED_EXECUTION_SHA": "a"*40,
           "APPROVED_EXECUTION_SHA": "a"*40, "GITHUB_WORKFLOW_SHA": "b"*40,
           "APPROVED_WORKFLOW_SHA": "b"*40, "APPROVED_RUNTIME_SHA256": cli.RUNTIME_SHA256,
           "GITHUB_TOKEN": "synthetic_mock_not_valid_token_123"}
    for key, (_, digest) in zip(("PINS", "COHORT", "BUNDLE", "CONTEXT"), cli.ALL_METADATA, strict=True):
        out["APPROVED_" + key + "_SHA256"] = digest
    return out


class CombinedCLITests(unittest.TestCase):
    def setUp(self):
        self.pin = (cli.ROOT / "docs/snapshot-rehearsals" / cli.RUNTIME_FILE).read_bytes()
        self.obs = json.loads(self.pin)
        self.stack = {}
        for name in ("verified_checkout", "apply_host_limits", "observe_runtime", "load_replay",
                     "_compose", "_Transport"):
            self.stack[name] = self.enterContext(patch.object(cli, name))
        self.conn = self.enterContext(patch.object(cli.http.client, "HTTPSConnection"))
        self.stack["verified_checkout"].return_value = True
        self.stack["observe_runtime"].return_value = self.obs
        self.stack["load_replay"].return_value = {}
        self.stack["_compose"].return_value = _report()

    def test_exact_record_pin(self):
        self.assertEqual(sha(self.pin), cli.RUNTIME_SHA256)
        self.assertTrue(cli.runtime_matches(self.pin, self.obs))
        for key in ("python_version", "verified_files", "geos", "proj_db_sha256", "status", "proj_network"):
            obs = copy.deepcopy(self.obs)
            obs[key] = "changed"
            self.assertFalse(cli.runtime_matches(self.pin, obs))
        obs = copy.deepcopy(self.obs)
        obs["packages"]["shapely"]["installed_files_sha256"] = "a"*64
        self.assertFalse(cli.runtime_matches(self.pin, obs))
        self.assertFalse(cli.runtime_matches(self.pin + b" ", self.obs))
        obs = copy.deepcopy(self.obs)
        obs["proj_network"] = 0  # bool and int must not be equal
        self.assertFalse(cli.runtime_matches(self.pin, obs))

    def test_every_gate_mismatch_denies_before_checkout(self):
        good = env()
        self.assertTrue(cli.approval_matches(good))
        for key in good.keys() - {"GITHUB_TOKEN"}:
            with self.subTest(key=key):
                bad = dict(good, **{key: "UNBOUND"})
                self.assertFalse(cli.approval_matches(bad))
                self.assertEqual(cli.run(bad)["status"], "HOLD")
        self.stack["verified_checkout"].assert_not_called()
        self.stack["_compose"].assert_not_called()
        self.conn.assert_not_called()

    def test_dirty_or_wrong_checkout_stops(self):
        self.stack["verified_checkout"].return_value = False
        self.assertEqual(cli.run(env())["status"], "HOLD")
        self.stack["apply_host_limits"].assert_not_called()

    def test_host_failure_stops(self):
        self.stack["apply_host_limits"].side_effect = ValueError("private")
        report = cli.run(env())
        self.assertEqual(report["status"], "HOLD")
        self.assertNotIn("private", json.dumps(report))
        self.stack["observe_runtime"].assert_not_called()

    def test_metadata_mismatch_stops(self):
        with patch.object(cli, "_read_metadata", return_value=b"changed"):
            self.assertEqual(cli.run(env())["reason"], "metadata_hold")
        self.stack["observe_runtime"].assert_not_called()
        self.stack["_compose"].assert_not_called()

    def test_runtime_mismatch_stops_before_builder_or_transport(self):
        self.stack["observe_runtime"].return_value = {"status": "HOLD"}
        self.assertEqual(cli.run(env())["reason"], "runtime_hold")
        self.stack["load_replay"].assert_not_called()
        self.stack["_compose"].assert_not_called()

    def test_invalid_token_stops_before_transport(self):
        for token in ("", SYNTHETIC_TOKEN, "a"*20+"\n", "a"*257):
            self.assertEqual(cli.run(dict(env(), GITHUB_TOKEN=token))["reason"], "builder_or_token_hold")
        self.stack["_compose"].assert_not_called()
        self.conn.assert_not_called()

    def test_shared_composition_receives_exact_raws_and_factory_only_after_gates(self):
        def fake(*raw, transport_factory, **kw):
            self.assertEqual(tuple(sha(v) for v in raw), tuple(d for _, d in cli.ALL_METADATA))
            transport_factory(("mock roster",))
            report = _report()
            report["status"] = "PASS_STAGED_EXACT_COMPOSITION_ONLY"
            return report
        self.stack["_compose"].side_effect = fake
        result = cli.run(env())
        self.assertEqual(result["status"], "PASS_SCOPED_REAL_DIAGNOSTIC_ONLY")
        self.assertTrue(result["installed_record_pin_match"])
        self.assertTrue(result["approved_attempt"])
        for flag in ("data_read_authorized", "publication_authorized", "absence_authorized",
                     "baseline_authorized", "event_authorized", "runner_attested", "runtime_identity_qualified"):
            self.assertIs(result[flag], False)
        self.stack["_Transport"].assert_called_once_with(("mock roster",),
            connection_factory=self.conn, token=env()["GITHUB_TOKEN"])
        self.conn.assert_not_called()

    def test_workflow_unbound_gate_rejects_even_complete_inputs(self):
        workflow = (cli.ROOT / ".github/workflows/samrad-combined-replay-audit.yml").read_text()
        self.assertIn("EXPECTED_EXECUTION_SHA: UNBOUND", workflow)
        self.assertIn("if: ${{ false }}", workflow)
        self.assertIn("ref: UNBOUND", workflow)
        self.assertNotIn("pull_request:", workflow)
        self.assertNotIn("schedule:", workflow)
        self.assertNotIn("upload-artifact", workflow)
        self.assertNotIn("contents: write", workflow)
        gate = workflow.split("        run: |\n", 1)[1].split("  audit:", 1)[0]
        script = "\n".join(line[10:] for line in gate.splitlines())
        good = env()
        mapping = {"REQUEST_REF": "GITHUB_REF", "EVENT_NAME": "GITHUB_EVENT_NAME",
                   "REQUEST_REPO": "GITHUB_REPOSITORY", "WORKFLOW_REF": "GITHUB_WORKFLOW_REF",
                   "WORKFLOW_SHA": "GITHUB_WORKFLOW_SHA", "ACTOR": "GITHUB_ACTOR",
                   "TRIGGERING_ACTOR": "GITHUB_TRIGGERING_ACTOR", "RUN_ATTEMPT": "GITHUB_RUN_ATTEMPT",
                   "CONFIRM": "CONFIRM_COMBINED_AUDIT", "APPROVED_EXECUTION": "APPROVED_EXECUTION_SHA",
                   "APPROVED_WORKFLOW": "APPROVED_WORKFLOW_SHA"}
        mapping.update({f"APPROVED_{k}": f"APPROVED_{k}_SHA256"
                        for k in ("PINS", "COHORT", "BUNDLE", "CONTEXT", "RUNTIME")})
        shell_env = {**os.environ, **{k: good[v] for k, v in mapping.items()},
                     "EXPECTED_EXECUTION_SHA": "UNBOUND"}
        def gate_result(e):
            return subprocess.run(["bash", "-c", script], env=e, capture_output=True, timeout=5)
        self.assertNotEqual(gate_result(shell_env).returncode, 0)
        # Rehearse future bound logic solely in bash; never run workflow steps.
        shell_env["EXPECTED_EXECUTION_SHA"] = good["EXPECTED_EXECUTION_SHA"]
        self.assertEqual(gate_result(shell_env).returncode, 0)
        for key in list(mapping) + ["EXPECTED_EXECUTION_SHA"]:
            self.assertNotEqual(gate_result(dict(shell_env, **{key: "wrong"})).returncode, 0)


if __name__ == "__main__":
    unittest.main()
