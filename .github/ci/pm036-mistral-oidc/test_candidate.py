"""Explicit offline-only checks; not discovered by regular project suites."""
import pathlib
import subprocess
import unittest
from unittest.mock import patch

import yaml
from claim_rehearsal import EXPECTED, TIMES, rehearse

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
YAML = HERE / "registration-candidate.yml"
FUTURE = REPO / ".github/workflows/pm036-mistral-oidc-registration.yml"


class Candidate(unittest.TestCase):
    def fixture(self):
        return dict(EXPECTED) | TIMES

    def assert_hold(self, result, match=False):
        self.assertEqual(result, {
            "status": "HOLD", "synthetic_claim_match": match,
            "authentication_verified": False, "token_mint_authorized": False,
            "registration_authorized": False, "api_authorized": False,
            "provider_calls": 0,
        })

    def test_exact_workflow_structure(self):
        self.assertEqual(yaml.load(YAML.read_text(), Loader=yaml.BaseLoader), {
            "name": "PM036 Mistral OIDC registration candidate (inert)",
            "on": {"workflow_dispatch": ""}, "permissions": {},
            "jobs": {"registration": {
                "if": "${{ false }}", "runs-on": "ubuntu-latest",
                "timeout-minutes": "2", "permissions": {},
                "steps": [{"name": "Explicit HOLD", "shell": "bash",
                           "run": "printf '%s\\n' 'HOLD: no identity token, credential or provider request'\nexit 1\n"}]
            }}
        })

    def test_not_discoverable(self):
        self.assertNotIn(".github/workflows", YAML.relative_to(REPO).as_posix())
        self.assertFalse(FUTURE.exists())

    def test_hold_step_if_accidentally_invoked(self):
        data = yaml.load(YAML.read_text(), Loader=yaml.BaseLoader)
        script = data["jobs"]["registration"]["steps"][0]["run"]
        result = subprocess.run(["bash", "--noprofile", "--norc", "-c", script],
                                capture_output=True, timeout=2, check=False,
                                env={"PATH": "/usr/bin:/bin"})
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"HOLD: no identity token, credential or provider request\n")
        self.assertEqual(result.stderr, b"")

    def test_positive_mock_is_never_authority(self):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            self.assert_hold(rehearse(self.fixture()), True)

    def test_each_identity_or_context_mismatch(self):
        for key, value in EXPECTED:
            with self.subTest(key=key):
                self.assert_hold(rehearse(self.fixture() | {key: value + "-wrong"}))

    def test_missing_each_field(self):
        for key in self.fixture():
            with self.subTest(key=key):
                claims = self.fixture()
                del claims[key]
                self.assert_hold(rehearse(claims))

    def test_no_extra_or_token_fields(self):
        for key in ("token", "authorization", "credential", "signature"):
            with self.subTest(key=key):
                self.assert_hold(rehearse(self.fixture() | {key: "synthetic"}))

    def test_time_and_type_drift(self):
        for key in TIMES:
            for value in (0, 9999, True, str(TIMES[key])):
                with self.subTest(key=key, value=value):
                    self.assert_hold(rehearse(self.fixture() | {key: value}))

    def test_event_fork_and_replay_attempt(self):
        for key, value in (("event_name", "pull_request_target"), ("event_name", "push"),
                           ("ref", "refs/pull/1/merge"), ("run_attempt", "2"),
                           ("environment", "production"), ("aud", "api-gateway")):
            with self.subTest(key=key, value=value):
                self.assert_hold(rehearse(self.fixture() | {key: value}))

    def test_stop_and_bad_input(self):
        for stop in (True, 1, None):
            self.assert_hold(rehearse(self.fixture(), stop=stop))
        for claims in (None, [], "synthetic-token"):
            self.assert_hold(rehearse(claims))

    def test_repeat_is_not_one_shot_custody(self):
        self.assert_hold(rehearse(self.fixture()), True)
        self.assert_hold(rehearse(self.fixture()), True)


if __name__ == "__main__":
    unittest.main()
