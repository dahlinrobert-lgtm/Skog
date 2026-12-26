"""Offline scope routing checks. The provider transport is always mocked."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "access_probe", Path(__file__).resolve().parents[1] / "scripts" /
    "skogsstyrelsen_local_access_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

class ScopeTests(unittest.TestCase):
    def observe(self, scope, fail=None):
        def fake(target):
            if fail and target[0] == fail[0]:
                return dict(route=target[0], status="HOLD", stage=fail[1],
                            http_status=fail[2])
            return dict(route=target[0], status="PASS", stage="metadata_body",
                        http_status=200)
        with patch.object(probe, "probe", side_effect=fake) as mock:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = probe.run(scope)
        return code, json.loads(out.getvalue()), [c.args[0][0] for c in mock.call_args_list]

    def test_priority_exact_five(self):
        code, result, calls = self.observe("priority")
        self.assertEqual(calls, ["samrad_atom", "planned_atom", "samrad_rest",
                                 "planned_rest", "planned_zip"])
        self.assertEqual(result["excluded_routes"], ["completed_atom", "completed_rest", "completed_zip"])
        self.assertEqual(result["stream_status"], {"samrad": "PASS_METADATA_ONLY",
                         "planned": "PASS_METADATA_ONLY", "completed": "NOT_SELECTED"})
        self.assertEqual(code, 0)
        self.assertFalse(result["source_query_or_collection"])
        self.assertFalse(result["zip_body_read"])

    def test_independent_scopes(self):
        expected = {"samrad": ["samrad_atom", "samrad_rest"],
                    "planned": ["planned_atom", "planned_rest", "planned_zip"],
                    "completed": ["completed_atom", "completed_rest", "completed_zip"]}
        for name, routes in expected.items():
            with self.subTest(name=name):
                code, result, calls = self.observe(name)
                self.assertEqual(calls, routes)
                self.assertEqual(code, 0)
                self.assertEqual(result["stream_status"][name], "PASS_METADATA_ONLY")
                self.assertEqual(list(result["stream_status"].values()).count("NOT_SELECTED"), 2)

    def test_all_preserves_previous_order(self):
        code, result, calls = self.observe("all")
        self.assertEqual(calls, ["samrad_atom", "planned_atom", "completed_atom",
                                "samrad_rest", "planned_rest", "completed_rest",
                                "planned_zip", "completed_zip"])
        self.assertEqual(result["excluded_routes"], [])
        self.assertEqual(code, 0)

    def test_shared_host_denial_never_continues(self):
        for stage, status in [("connect", None), ("headers", 401), ("headers", 403), ("headers", 429)]:
            with self.subTest(stage=stage, status=status):
                code, result, calls = self.observe("priority", ("samrad_atom", stage, status))
                self.assertEqual(calls, ["samrad_atom"])
                self.assertEqual(code, 2)
                self.assertEqual([x["status"] for x in result["routes"]][1:], ["NOT_ATTEMPTED"] * 4)
                self.assertEqual(result["stream_status"]["planned"], "HOLD")
                self.assertEqual(result["stream_status"]["completed"], "NOT_SELECTED")

    def test_source_specific_metadata_hold_is_not_global_pass(self):
        code, result, calls = self.observe("priority", ("samrad_rest", "metadata_body", 200))
        self.assertEqual(len(calls), 5)
        self.assertEqual(code, 2)
        self.assertEqual(result["stream_status"]["samrad"], "HOLD")
        self.assertEqual(result["stream_status"]["planned"], "PASS_METADATA_ONLY")

    def test_scope_and_confirmation_forwarded_to_supervisor(self):
        with patch.object(probe.sys, "argv", ["probe", "--confirm-metadata-only", "--scope", "priority"]), \
                patch.object(probe.subprocess, "run") as mock:
            mock.return_value.returncode = 0
            self.assertEqual(probe.main(), 0)
        args, kwargs = mock.call_args
        self.assertEqual(args[0][-4:], ["--confirm-metadata-only", "--scope", "priority", "--_worker"])
        self.assertEqual(kwargs["timeout"], 100)

    def test_no_confirmation_or_bad_scope_refused(self):
        for argv in [["probe", "--scope", "priority"], ["probe", "--confirm-metadata-only", "--scope", "unknown"]]:
            with patch.object(probe.sys, "argv", argv), patch.object(probe, "run") as mock, \
                    patch.object(probe.subprocess, "run") as spawn, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    probe.main()
                self.assertEqual(exc.exception.code, 2)
                mock.assert_not_called()
                spawn.assert_not_called()

if __name__ == "__main__":
    unittest.main()
