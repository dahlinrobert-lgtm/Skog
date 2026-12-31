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
            self.assertEqual(cli.run(dict(env(), GITHUB_TOKEN=token))["reason"], "token_shape_hold")
        self.stack["_compose"].assert_not_called()
        self.conn.assert_not_called()

    def test_builder_exception_distinct_and_sanitized(self):
        for exc in (ValueError("private builder detail"), SystemExit("private exit")):
            self.stack["load_replay"].side_effect = exc
            result = cli.run(env())
            self.assertEqual(result["reason"], "builder_load_hold")
            self.assertEqual(result["attempted_reads"], 0)
            self.assertNotIn("private", json.dumps(result))
        self.stack["_compose"].assert_not_called()
        self.conn.assert_not_called()

    def test_unexpected_composition_exception_does_not_claim_zero_reads(self):
        self.stack["_compose"].side_effect = SystemExit("private composition detail")
        result = cli.run(env())
        self.assertEqual(result["reason"], "composition_exception_hold")
        self.assertIsNone(result["attempted_reads"])
        self.assertFalse(result["publication_authorized"])
        self.assertNotIn("private", json.dumps(result))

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

    def test_workflow_bound_gate_requires_exact_owner_inputs(self):
        workflow = (cli.ROOT / ".github/workflows/samrad-combined-replay-audit.yml").read_text()
        revision = "8aa48f2a8b92b9600eb2d428d647fd37e4eb79b2"
        self.assertIn("EXPECTED_EXECUTION_SHA: " + revision, workflow)
        self.assertIn("ref: " + revision, workflow)
        self.assertIn("needs: gate", workflow)
        self.assertIn("needs.gate.result == 'success'", workflow)
        self.assertIn("inputs.confirm_combined_audit == true", workflow)
        self.assertIn("default: false", workflow)
        self.assertIn("permissions: {}", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("actions/checkout@11d5960a326750d5838078e36cf38b85af677262", workflow)
        self.assertIn("actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065", workflow)
        self.assertNotIn("pull_request:", workflow)
        self.assertNotIn("schedule:", workflow)
        self.assertNotIn("upload-artifact", workflow)
        self.assertNotIn("contents: write", workflow)
        gate = workflow.split("        run: |\n", 1)[1].split("  audit:", 1)[0]
        script = "\n".join(line[10:] for line in gate.splitlines())
        good = dict(env(), EXPECTED_EXECUTION_SHA=revision, APPROVED_EXECUTION_SHA=revision)
        mapping = {"REQUEST_REF": "GITHUB_REF", "EVENT_NAME": "GITHUB_EVENT_NAME",
                   "REQUEST_REPO": "GITHUB_REPOSITORY", "WORKFLOW_REF": "GITHUB_WORKFLOW_REF",
                   "WORKFLOW_SHA": "GITHUB_WORKFLOW_SHA", "ACTOR": "GITHUB_ACTOR",
                   "TRIGGERING_ACTOR": "GITHUB_TRIGGERING_ACTOR", "RUN_ATTEMPT": "GITHUB_RUN_ATTEMPT",
                   "CONFIRM": "CONFIRM_COMBINED_AUDIT", "APPROVED_EXECUTION": "APPROVED_EXECUTION_SHA",
                   "APPROVED_WORKFLOW": "APPROVED_WORKFLOW_SHA"}
        mapping.update({f"APPROVED_{k}": f"APPROVED_{k}_SHA256"
                        for k in ("PINS", "COHORT", "BUNDLE", "CONTEXT", "RUNTIME")})
        shell_env = {**os.environ, **{k: good[v] for k, v in mapping.items()},
                     "EXPECTED_EXECUTION_SHA": revision}
        def gate_result(e):
            return subprocess.run(["bash", "-c", script], env=e, capture_output=True, timeout=5)
        # Shell gate only; no checkout, bootstrap, token or payload.
        self.assertNotEqual(gate_result(dict(shell_env, CONFIRM="false")).returncode, 0)
        self.assertEqual(gate_result(shell_env).returncode, 0)
        for key in list(mapping) + ["EXPECTED_EXECUTION_SHA"]:
            self.assertNotEqual(gate_result(dict(shell_env, **{key: "wrong"})).returncode, 0)
        # A mutually matching but non-nominated SHA must still be denied.
        self.assertNotEqual(gate_result(dict(shell_env, EXPECTED_EXECUTION_SHA="a"*40,
                                            APPROVED_EXECUTION="a"*40)).returncode, 0)
        self.assertNotEqual(gate_result(dict(shell_env, RUN_ATTEMPT="2")).returncode, 0)
        self.assertNotEqual(gate_result(dict(shell_env, APPROVED_WORKFLOW="c"*40)).returncode, 0)

    def test_isolated_token_shape_probe_gate_and_predicate(self):
        workflow = (cli.ROOT / ".github/workflows/samrad-token-shape-probe.yml").read_text()
        self.assertIn("needs: gate", workflow)
        self.assertIn("needs.gate.result == 'success'", workflow)
        self.assertIn("permissions: {}", workflow)
        self.assertIn("contents: read", workflow)
        for prohibited in ("pull_request:", "schedule:", "uses:", "contents: write",
                           "upload-artifact", "curl ", "requests.", "http.client"):
            self.assertNotIn(prohibited, workflow)
        gate, probe = workflow.split("  probe:\n", 1)
        def script(section):
            return "\n".join(line[10:] for line in section.split("        run: |\n", 1)[1].splitlines())
        good = dict(REQUEST_REF="refs/heads/main", EVENT_NAME="workflow_dispatch",
                    REQUEST_REPO=cli.REPOSITORY,
                    WORKFLOW_REF=cli.REPOSITORY+"/.github/workflows/samrad-token-shape-probe.yml@refs/heads/main",
                    WORKFLOW_SHA="a"*40, ACTOR=cli.OWNER, TRIGGERING_ACTOR=cli.OWNER,
                    RUN_ATTEMPT="1", CONFIRM="true", APPROVED_WORKFLOW="a"*40)
        base = {"PATH": os.environ["PATH"], "LC_ALL": "C"}
        def invoke(section, values):
            return subprocess.run(["bash", "-c", script(section)], env={**base, **values},
                                  capture_output=True, text=True, timeout=5)
        self.assertEqual(invoke(gate, good).returncode, 0)
        for key in good:
            self.assertNotEqual(invoke(gate, dict(good, **{key: "wrong"})).returncode, 0)
        self.assertNotEqual(invoke(gate, dict(good, RUN_ATTEMPT="2")).returncode, 0)
        self.assertNotEqual(invoke(gate, dict(good, WORKFLOW_SHA="x"*40,
                                               APPROVED_WORKFLOW="x"*40)).returncode, 0)
        for token in ("", cli.SYNTHETIC_TOKEN, "a"*19, "a"*20, "a"*256, "a"*257,
                      "a"*20+".", "a"*20+"\n", "a"*20+"å", "a_-"*10):
            with self.subTest(token_length=len(token)):
                accepted = (token != cli.SYNTHETIC_TOKEN and
                            __import__("re").fullmatch(r"[A-Za-z0-9_-]{20,256}", token) is not None)
                result = invoke(probe, {"GITHUB_TOKEN": token})
                self.assertEqual(result.returncode, 0 if accepted else 1)
                self.assertEqual(result.stdout.strip(),
                                 "PASS_TOKEN_SHAPE_ONLY" if accepted else "HOLD_TOKEN_SHAPE_ONLY")
                self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
