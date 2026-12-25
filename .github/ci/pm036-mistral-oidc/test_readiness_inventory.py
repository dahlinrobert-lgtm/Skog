"""Offline-only verification; no provider data, network, or authorization."""
import unittest
from unittest.mock import patch

from readiness_inventory import GATES, GATE_NAMES, UNKNOWN, inventory


class ReadinessInventory(unittest.TestCase):
    def blank(self):
        return {name: dict(UNKNOWN) for name in GATE_NAMES}

    def declared_complete(self):
        return {name: {"status": "match", "source": sources[0]}
                for name, sources in GATES}

    def assert_hold(self, result):
        self.assertEqual(result["status"], "HOLD")
        for key in ("activation_authorized", "registration_authorized",
                    "token_mint_authorized", "api_authorized"):
            self.assertIs(result[key], False)
        self.assertEqual(result["provider_calls"], 0)

    def test_blank_inventory(self):
        result = inventory(self.blank())
        self.assert_hold(result)
        self.assertTrue(result["valid_input"])
        self.assertEqual(result["unknown"], list(GATE_NAMES))
        self.assertEqual(result["documentary_matching"], 0)

    def test_complete_declarations_never_authorize(self):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            result = inventory(self.declared_complete())
        self.assert_hold(result)
        self.assertTrue(result["documentary_complete"])
        self.assertEqual(result["documentary_matching"], 16)

    def test_owner_ui_cannot_replace_independent_review(self):
        for name, sources in GATES:
            if "owner_ui" not in sources:
                with self.subTest(name=name):
                    obs = self.declared_complete()
                    obs[name] = {"status": "match", "source": "owner_ui"}
                    result = inventory(obs)
                    self.assert_hold(result)
                    self.assertFalse(result["documentary_complete"])
                    self.assertEqual(result["insufficient_source"], [name])

    def test_owner_report_and_provider_docs_are_not_current_observation(self):
        for source in ("owner_report", "provider_documentation"):
            obs = {name: {"status": "match", "source": source} for name in GATE_NAMES}
            result = inventory(obs)
            self.assert_hold(result)
            self.assertEqual(result["insufficient_source"], list(GATE_NAMES))

    def test_one_missing_observation_holds(self):
        for name in GATE_NAMES:
            with self.subTest(name=name):
                obs = self.declared_complete()
                obs[name] = dict(UNKNOWN)
                result = inventory(obs)
                self.assert_hold(result)
                self.assertFalse(result["documentary_complete"])
                self.assertEqual(result["unknown"], [name])

    def test_mismatch_remains_visible_even_from_weaker_source(self):
        for name in GATE_NAMES:
            with self.subTest(name=name):
                obs = self.declared_complete()
                obs[name] = {"status": "mismatch", "source": "owner_report"}
                result = inventory(obs)
                self.assert_hold(result)
                self.assertEqual(result["mismatch"], [name])
                self.assertFalse(result["documentary_complete"])

    def test_closed_inventory_schema(self):
        for name in GATE_NAMES:
            with self.subTest(name=name):
                obs = self.declared_complete()
                del obs[name]
                self.assertFalse(inventory(obs)["valid_input"])
        for obs in (None, [], self.blank() | {"unexpected": dict(UNKNOWN)}):
            result = inventory(obs)
            self.assert_hold(result)
            self.assertFalse(result["valid_input"])

    def test_no_extra_payload_or_secret_fields(self):
        for key in ("token", "jwt", "account_id", "proof", "raw_response"):
            obs = self.blank()
            obs[GATE_NAMES[0]][key] = "synthetic-placeholder"
            result = inventory(obs)
            self.assert_hold(result)
            self.assertFalse(result["valid_input"])
            self.assertNotIn("synthetic-placeholder", str(result))

    def test_enum_and_source_consistency(self):
        for status, source in (
            ("match", "none"), ("unknown", "owner_ui"), ("mismatch", "none"),
            ("verified", "owner_ui"), ("match", "other"), (True, "owner_ui"),
            ("match", ["owner_ui"]), ("unknown", None),
        ):
            with self.subTest(status=status, source=source):
                obs = self.blank()
                obs[GATE_NAMES[0]] = {"status": status, "source": source}
                result = inventory(obs)
                self.assert_hold(result)
                self.assertFalse(result["valid_input"])

    def test_no_state_or_consumption_claim(self):
        before = self.declared_complete()
        self.assertEqual(inventory(before), inventory(before))
        self.assertEqual(before, self.declared_complete())

    def test_scope_and_budget_separate(self):
        obs = self.declared_complete()
        obs["workspace_api_monthly_cap"] = {"status": "match", "source": "owner_ui"}
        obs["effective_budget_enforcement"] = dict(UNKNOWN)
        obs["repository_subject_template"] = {"status": "match", "source": "github_readonly"}
        obs["provider_subject_enforcement"] = dict(UNKNOWN)
        result = inventory(obs)
        self.assert_hold(result)
        self.assertEqual(result["unknown"], ["effective_budget_enforcement",
                                             "provider_subject_enforcement"])
        self.assertFalse(result["documentary_complete"])


if __name__ == "__main__":
    unittest.main()
