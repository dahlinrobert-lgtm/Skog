"""Offline tests of the categorical account view, with no live credentials."""
import itertools
import unittest
from unittest.mock import patch

from account_view_rehearsal import FIELDS, rehearse_account_view


class AccountView(unittest.TestCase):
    def sample(self):
        return {"account": "expected", "roles": "member_only",
                "workload_identity": "empty", "api_keys": "empty",
                "shared_resources": "none_visible"}

    def assert_hold(self, result):
        inv = result["inventory"]
        self.assertEqual(inv["status"], "HOLD")
        for key in ("activation_authorized", "registration_authorized",
                    "token_mint_authorized", "api_authorized"):
            self.assertIs(inv[key], False)
        self.assertEqual(inv["provider_calls"], 0)
        self.assertIs(result["effective_access_verified"], False)
        self.assertIs(result["pending_registration_verified"], False)
        self.assertIn("workspace_connector_scope", inv["unknown"])

    def test_synthetic_complete_view(self):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            result = rehearse_account_view(self.sample())
        self.assert_hold(result)
        self.assertTrue(result["valid_view"])
        self.assertEqual(result["inventory"]["documentary_matching"], 3)
        self.assertEqual(len(result["inventory"]["unknown"]), 13)

    def test_unknown_account_never_credits_child_fields(self):
        for state in ("other", "not_visible"):
            result = rehearse_account_view(self.sample() | {"account": state})
            self.assert_hold(result)
            self.assertEqual(result["inventory"]["documentary_matching"], 0)
            self.assertIn("member_role", result["inventory"]["unknown"])
            self.assertIn("no_active_credentials", result["inventory"]["unknown"])

    def test_other_account_mismatch(self):
        result = rehearse_account_view(self.sample() | {"account": "other"})
        self.assertEqual(result["inventory"]["mismatch"], ["workspace_service_account"])

    def test_role_mismatch(self):
        result = rehearse_account_view(self.sample() | {"roles": "other"})
        self.assert_hold(result)
        self.assertEqual(result["inventory"]["mismatch"], ["member_role"])

    def test_each_credential_list_present(self):
        for field in ("workload_identity", "api_keys"):
            result = rehearse_account_view(self.sample() | {field: "present"})
            self.assert_hold(result)
            self.assertEqual(result["inventory"]["mismatch"], ["no_active_credentials"])

    def test_one_unseen_list_is_not_empty(self):
        for field in ("workload_identity", "api_keys"):
            result = rehearse_account_view(self.sample() | {field: "not_visible"})
            self.assert_hold(result)
            self.assertIn("no_active_credentials", result["inventory"]["unknown"])

    def test_present_beats_unknown(self):
        result = rehearse_account_view(self.sample() | {
            "workload_identity": "not_visible", "api_keys": "present"})
        self.assertEqual(result["inventory"]["mismatch"], ["no_active_credentials"])

    def test_all_243_categorical_combinations_hold(self):
        for values in itertools.product(*FIELDS.values()):
            view = dict(zip(FIELDS, values))
            with self.subTest(view=view):
                result = rehearse_account_view(view)
                self.assertTrue(result["valid_view"])
                self.assert_hold(result)
                self.assertEqual(result["shared_resource_view"], view["shared_resources"])
                obs = result["observations"]
                expected = view["account"] == "expected"
                role = ("match" if view["roles"] == "member_only" else "mismatch"
                        if view["roles"] == "other" else "unknown") if expected else "unknown"
                creds = (view["workload_identity"], view["api_keys"])
                credential = ("mismatch" if "present" in creds else "match"
                              if creds == ("empty", "empty") else "unknown") if expected else "unknown"
                self.assertEqual(obs["member_role"]["status"], role)
                self.assertEqual(obs["no_active_credentials"]["status"], credential)

    def test_invalid_missing_fields(self):
        for field in FIELDS:
            view = self.sample()
            del view[field]
            result = rehearse_account_view(view)
            self.assertFalse(result["valid_view"])
            self.assert_hold(result)
            self.assertEqual(result["inventory"]["documentary_matching"], 0)

    def test_invalid_values_and_no_echo(self):
        for field in FIELDS:
            for replacement in (None, True, 0, [], {}, "synthetic-unexpected-payload"):
                result = rehearse_account_view(self.sample() | {field: replacement})
                self.assertFalse(result["valid_view"])
                self.assert_hold(result)
                self.assertNotIn("synthetic-unexpected-payload", str(result))
        for view in (None, [], self.sample() | {"token": "synthetic-unexpected-payload"}):
            result = rehearse_account_view(view)
            self.assertFalse(result["valid_view"])
            self.assert_hold(result)
            self.assertNotIn("synthetic-unexpected-payload", str(result))

    def test_repeatable_no_mutation(self):
        sample = self.sample()
        self.assertEqual(rehearse_account_view(sample), rehearse_account_view(sample))
        self.assertEqual(sample, self.sample())


if __name__ == "__main__":
    unittest.main()
