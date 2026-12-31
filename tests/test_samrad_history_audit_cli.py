"""No live reader; all CLI entrypoint tests use fake reader/host guards."""
import json
from unittest import TestCase
from unittest.mock import patch, Mock

from scripts import samrad_history_audit_cli as cli


def valid_env():
    return {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REPOSITORY": cli.REPOSITORY, "GITHUB_REF": "refs/heads/main",
            "GITHUB_WORKFLOW_REF": cli.WORKFLOW_REF, "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_ACTOR": cli.OWNER, "GITHUB_TRIGGERING_ACTOR": cli.OWNER,
            "CONFIRM_HISTORY_AUDIT": "true", "APPROVED_PINS_SHA256": cli.PINS_SHA256,
            "APPROVED_COHORT_SHA256": cli.COHORT_SHA256,
            "APPROVED_BUNDLE_SHA256": cli.BUNDLE_PIN_SHA256,
            "EXPECTED_EXECUTION_SHA": "a"*40, "APPROVED_EXECUTION_SHA": "a"*40,
            "GITHUB_WORKFLOW_SHA": "b"*40, "APPROVED_WORKFLOW_SHA": "b"*40,
            "GITHUB_TOKEN": "synthetic-token"}


class HistoryCLITests(TestCase):
    def test_exact_environment_and_every_missing_or_wrong_field(self):
        env = valid_env()
        self.assertTrue(cli.approval_matches(env))
        for key in env.keys() - {"GITHUB_TOKEN"}:
            for value in (None, "invalid"):
                with self.subTest(key=key, value=value):
                    other = dict(env)
                    if value is None:
                        other.pop(key)
                    else:
                        other[key] = value
                    with patch.object(cli, "checkout_head") as head, patch.object(cli, "github_reader") as factory:
                        self.assertEqual(cli.run(other)["status"], "HOLD")
                        head.assert_not_called()
                        factory.assert_not_called()

    def test_wrong_checkout_before_host_or_reader(self):
        with patch.object(cli, "checkout_head", return_value="c"*40), \
             patch.object(cli, "apply_host_limits") as host, patch.object(cli, "github_reader") as factory:
            self.assertEqual(cli.run(valid_env())["status"], "HOLD")
            host.assert_not_called()
            factory.assert_not_called()

    def test_host_or_helper_failure_before_reader_no_exception(self):
        for name in ("apply_host_limits", "load_identity_helpers"):
            with self.subTest(name=name), patch.object(cli, "checkout_head", return_value="a"*40), \
                 patch.object(cli, "apply_host_limits"), \
                 patch.object(cli, name, side_effect=ValueError("private-sentinel")), \
                 patch.object(cli, "github_reader") as factory:
                report = cli.run(valid_env())
                self.assertEqual(report["status"], "HOLD")
                self.assertNotIn("private-sentinel", json.dumps(report))
                factory.assert_not_called()

    def test_each_metadata_tamper_no_reader(self):
        original = cli._read_metadata
        for filename, _ in cli.METADATA:
            def read(path):
                return b"tampered" if path.name == filename else original(path)
            with self.subTest(filename=filename), patch.object(cli, "checkout_head", return_value="a"*40), \
                 patch.object(cli, "apply_host_limits"), patch.object(cli, "_read_metadata", side_effect=read), \
                 patch.object(cli, "github_reader") as factory:
                self.assertEqual(cli.run(valid_env())["status"], "HOLD")
                factory.assert_not_called()

    def test_exact_metadata_fake_reader_single_failure(self):
        reader = Mock(side_effect=RuntimeError("private-sentinel"))
        with patch.object(cli, "checkout_head", return_value="a"*40), \
             patch.object(cli, "apply_host_limits") as host, \
             patch.object(cli, "github_reader", return_value=reader) as factory:
            factory.side_effect = lambda token: (host.assert_called_once(), reader)[1]
            report = cli.run(valid_env())
            self.assertEqual(report["status"], "HOLD")
            self.assertEqual(report["attempted_reads"], 1)
            factory.assert_called_once_with("synthetic-token")
            reader.assert_called_once()
            self.assertNotIn("private-sentinel", json.dumps(report))
            self.assertFalse(report["publication_authorized"])

    def test_no_token_reader_factory_fails_closed(self):
        env = valid_env()
        env.pop("GITHUB_TOKEN")
        with patch.object(cli, "checkout_head", return_value="a"*40), patch.object(cli, "apply_host_limits"):
            report = cli.run(env)
            self.assertEqual(report["status"], "HOLD")
            self.assertEqual(report["attempted_reads"], 0)
