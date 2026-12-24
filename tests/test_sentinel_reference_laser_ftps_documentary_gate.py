"""Pure synthetic evidence and fail-closed profile binding tests."""
import copy
import hashlib
import pathlib
import subprocess
import sys
import unittest
from contextlib import ExitStack
from unittest.mock import patch

from scripts import sentinel_reference_laser_ftps_documentary_gate as gate


def _stall_fixed_windows_wire_fixture(marker):
    """Fixed child target: stall after a fake context has been allocated."""
    import time
    original = gate._FixtureWindowsCensusAPI.enumerate

    def stalled(api, handle, previous):
        result = original(api, handle, previous)
        if result[0] is not None:
            marker.value = 1
            time.sleep(60)
        return result

    with patch.object(gate._FixtureWindowsCensusAPI, "enumerate", stalled):
        gate.rehearse_windows_census_wire(dict(gate.FIXTURE_WINDOWS_CENSUS_PLAN))


def _hosted_appcontainer_parent_env(base, runner):
    """Fixed one-variable extension of the existing hosted-only parent allowlist.

    The native fixture constructs its separate profile-only child block.
    Do not inspect profile files or forward arbitrary runner environment variables.
    """
    gate_values = {"GITHUB_ACTIONS": "true", "RUNNER_OS": "Windows",
                   "RUNNER_ENVIRONMENT": "github-hosted"}
    if any(runner.get(key) != value for key, value in gate_values.items()):
        return None
    if set(base) != {"PATH", "SystemRoot", "WINDIR", "TEMP", "TMP", "LC_ALL"}:
        return None
    value = runner.get("LOCALAPPDATA")
    if type(value) is not str or not 4 <= len(value) <= 512:
        return None
    # Reject UNC/device, relative, expanded, malformed or ambiguous path forms.
    if (value[0] not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz" or
            value[1:3] != ":\\" or
            any(ord(c) < 32 or ord(c) == 127 or c in '/<>:"|?*%=' for c in value[3:])):
        return None
    parts = value[3:].split("\\")
    if any(not part or part in (".", "..") or part[-1] in ". " for part in parts):
        return None
    return {**base, **gate_values, "LOCALAPPDATA": value}


class DocumentaryGateTests(unittest.TestCase):
    def setUp(self):
        self.evidence = (
            b"Artificial fixture: host ftps.example.invalid; explicit TLS; port 23456; "
            b"fixture newer tree height only; one initial-directory MLSD, no CWD, RETR "
            b"or retry; fixture terms reviewed. Not provider evidence."
        )
        self.review = {
            "synthetic_only": True,
            "evidence_sha256": hashlib.sha256(self.evidence).hexdigest(),
            "provenance": dict.fromkeys(gate.EVIDENCE_FIELDS, "direct_fixture_statement"),
            "host": gate.FIXTURE_HOST,
            "mode": "explicit_tls", "port": 23456,
            "account_scope": "fixture_newer_tree_height_only",
            "scope": dict(gate.SCOPE), "terms_reviewed": True,
        }
        self.candidate = {"synthetic_only": True, "host": gate.FIXTURE_HOST,
                          "mode": "explicit_tls", "port": 23456}

    def connection_fixture(self):
        def peer(port, elapsed, resumed):
            return {"address": "192.0.2.41", "port": port, "elapsed_ms": elapsed,
                    "hostname": gate.FIXTURE_HOST, "certificate_verified": True,
                    "hostname_verified": True, "context_id": gate.FIXTURE_CONTEXT_ID,
                    "tls_version": "TLSv1.3", "session_reused": resumed}
        return {"resolution": {"host": gate.FIXTURE_HOST, "record_type": "A",
                               "answers": ["192.0.2.41"], "attempts": 1, "elapsed_ms": 50},
                "control": peer(23456, 100, False), "epsv_port": 23457,
                "data": peer(23457, 150, True)}

    def connection_check(self, reason, *, policy=None, observation=None, consistent=False,
                         documentary=True, review=None, evidence=None, candidate=None):
        result = gate.rehearse_connection_policy(
            self.review if review is None else review,
            self.evidence if evidence is None else evidence,
            self.candidate if candidate is None else candidate,
            dict(gate.FIXTURE_TRUST_POLICY) if policy is None else policy,
            self.connection_fixture() if observation is None else observation)
        self.assertEqual(result["reason"], reason)
        self.assertIs(result["synthetic_connection_policy_consistent"], consistent)
        self.assertIs(result["synthetic_documentary_binding_consistent"], documentary)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["network_requests"], 0)
        for key in ("actual_resolution_verified", "actual_peer_verified",
                    "actual_trust_store_verified", "actual_tls_verified",
                    "actual_connection_authorized", "actual_provider_mode_verified",
                    "actual_provider_port_verified", "actual_account_scope_verified",
                    "actual_package_rights_verified", "credentials_accessed",
                    "listing_authorized", "download_authorized"):
            self.assertIs(result[key], False)
        self.assertNotIn("address", result)
        self.assertNotIn("port", result)

    def windows_fixture(self):
        return {
            "synthetic_only": True, "platform": "fixture_win32",
            "environment_keys": list(gate.FIXTURE_WINDOWS_ENV_KEYS),
            "context": dict(gate.FIXTURE_WINDOWS_CONTEXT),
            "process": dict(gate.FIXTURE_WINDOWS_PROCESS),
            "system_chain_policy": dict(gate.FIXTURE_WINDOWS_TRUST),
            "stages": list(gate.FIXTURE_WINDOWS_STAGES),
        }

    def windows_check(self, reason, observation=None, *, consistent=False,
                      review=None, policy=None, documentary=True):
        result = gate.rehearse_windows_bootstrap(
            self.review if review is None else review, self.evidence, self.candidate,
            dict(gate.FIXTURE_TRUST_POLICY) if policy is None else policy,
            self.windows_fixture() if observation is None else observation)
        self.assertEqual(result["reason"], reason)
        self.assertIs(result["synthetic_windows_bootstrap_consistent"], consistent)
        self.assertIs(result["synthetic_documentary_binding_consistent"], documentary)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["network_requests"], 0)
        for key in ("actual_windows_environment_verified", "actual_windows_chain_policy_verified",
                    "actual_windows_trust_loaded", "actual_tls_context_created",
                    "trust_store_modified", "bootstrap_authorized", "actual_trust_store_verified",
                    "actual_connection_authorized", "actual_tls_verified", "actual_peer_verified",
                    "actual_resolution_verified", "synthetic_connection_policy_consistent",
                    "actual_provider_mode_verified", "actual_provider_port_verified",
                    "actual_account_scope_verified", "actual_package_rights_verified",
                    "credentials_accessed", "listing_authorized", "download_authorized"):
            self.assertIs(result[key], False)
        for key in ("environment_keys", "context", "process", "system_chain_policy", "stages",
                    "address", "port", "host"):
            self.assertNotIn(key, result)

    def exercise_windows_bootstrap(self):
        from unittest.mock import patch
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context")]
            self.windows_check("synthetic_windows_bootstrap_complete", consistent=True)
            o = self.windows_fixture()
            o["environment_keys"] = ["SystemRoot", "windir", "Temp", "tmp"]
            self.windows_check("synthetic_windows_bootstrap_complete", o, consistent=True)
            for name in ("SSL_CERT_FILE", "ssl_cert_dir", "SSLKEYLOGFILE", "OPENSSL_CONF",
                         "OPENSSL_MODULES", "HTTPS_PROXY", "PYTHONPATH", "REQUESTS_CA_BUNDLE",
                         "SystemRoot", "TMP=fixture", "", "ＴＭＰ"):
                with self.subTest(environment=name):
                    o = self.windows_fixture()
                    o["environment_keys"][-1] = name
                    self.windows_check("synthetic_windows_environment_rejected", o)
            for malformed in (None, {}, ["SYSTEMROOT"], ["SYSTEMROOT"] * 5,
                              ["SYSTEMROOT", "WINDIR", "TEMP", True]):
                o = self.windows_fixture()
                o["environment_keys"] = malformed
                self.windows_check("synthetic_windows_environment_rejected", o)
            for section, expected, reason in (
                ("process", gate.FIXTURE_WINDOWS_PROCESS, "synthetic_windows_process_rejected"),
                ("context", gate.FIXTURE_WINDOWS_CONTEXT, "synthetic_windows_context_rejected"),
                ("system_chain_policy", gate.FIXTURE_WINDOWS_TRUST, "synthetic_windows_chain_policy_rejected")):
                for key, value in expected.items():
                    with self.subTest(section=section, field=key):
                        o = self.windows_fixture()
                        o[section][key] = not value if type(value) is bool else (True if type(value) is int else "wrong")
                        self.windows_check(reason, o)
                        o = self.windows_fixture()
                        del o[section][key]
                        self.windows_check(reason, o)
                o = self.windows_fixture()
                o[section]["owner_approved"] = True
                self.windows_check(reason, o)
            # A native constructor can be pre-seeded even without an explicit
            # load call. Nonzero counts must not pass the empty-context gate.
            for field in ("initial_x509_count", "initial_ca_count", "initial_crl_count"):
                o = self.windows_fixture()
                o["context"][field] = 1
                self.windows_check("synthetic_windows_context_rejected", o)
            for stages in (list(reversed(gate.FIXTURE_WINDOWS_STAGES)),
                           list(gate.FIXTURE_WINDOWS_STAGES[:-1]), None,
                           ["environment_checked"] * 4):
                o = self.windows_fixture()
                o["stages"] = stages
                self.windows_check("synthetic_windows_stage_order_rejected", o)
            for key, value in (("platform", "win32"), ("synthetic_only", False),
                               ("credentials", "fixture"), ("trust_path", "fixture")):
                o = self.windows_fixture()
                o[key] = value
                self.windows_check("synthetic_windows_shape_rejected", o)
            r = dict(self.review, terms_reviewed=False)
            self.windows_check("scope_or_terms_mismatch", review=r, documentary=False)
            self.windows_check("synthetic_trust_policy_mismatch",
                               policy=dict(gate.FIXTURE_TRUST_POLICY, custom_ca=True))
            for guard in guards:
                guard.assert_not_called()
        for policy in (gate.FIXTURE_WINDOWS_PROCESS, gate.FIXTURE_WINDOWS_CONTEXT, gate.FIXTURE_WINDOWS_TRUST):
            with self.assertRaises(TypeError):
                policy["new"] = True

    def census_fixture(self):
        rows = []
        for i, (location, store) in enumerate(gate.FIXTURE_WINDOWS_CENSUS_STORES):
            rows.append({"location": location, "store": store, "opened_existing_read_only": True,
                         "open_calls": 1, "certificates_seen": i, "enumeration_calls": i + 1,
                         "contexts_consumed": i, "terminal": "CRYPT_E_NOT_FOUND",
                         "close_calls": 1, "close_check_passed": True,
                         "start_ms": i * 100, "end_ms": (i + 1) * 100})
        return {"synthetic_only": True, "rows": rows,
                "supervisor": {"external_deadline_armed": True, "worker_exit_confirmed": True,
                               "worker_handle_released": True, "network_isolation_confirmed": True,
                               "elapsed_ms": 600, "network_requests": 0, "store_writes": 0,
                               "certificate_exports": 0, "chain_calls": 0}}

    def census_check(self, reason, observation=None, plan=None, consistent=False):
        result = gate.rehearse_windows_census(
            dict(gate.FIXTURE_WINDOWS_CENSUS_PLAN) if plan is None else plan,
            self.census_fixture() if observation is None else observation)
        self.assertEqual(result["reason"], reason)
        self.assertIs(result["synthetic_windows_census_consistent"], consistent)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["network_requests"], 0)
        for key in ("actual_census_executed", "actual_physical_store_provenance_verified",
                    "actual_chain_distrust_verified", "actual_revocation_verified",
                    "actual_network_isolation_verified", "actual_store_handles_verified",
                    "census_authorized", "bootstrap_authorized", "actual_windows_trust_loaded",
                    "actual_trust_store_verified", "actual_connection_authorized",
                    "actual_tls_context_created", "listing_authorized", "download_authorized",
                    "credentials_accessed", "trust_store_modified"):
            self.assertIs(result[key], False)
        for key in ("rows", "certificates_seen", "supervisor", "store", "location"):
            self.assertNotIn(key, result)

    def exercise_windows_census(self):
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "subprocess.Popen")]
            self.census_check("synthetic_windows_census_complete", consistent=True)
            o = self.census_fixture()
            n = gate.FIXTURE_WINDOWS_CENSUS_MAX_CERTS
            o["rows"][0].update(certificates_seen=n, contexts_consumed=n, enumeration_calls=n + 1)
            self.census_check("synthetic_windows_census_complete", o, consistent=True)
            for field, value in gate.FIXTURE_WINDOWS_CENSUS_PLAN.items():
                with self.subTest(plan_field=field):
                    plan = dict(gate.FIXTURE_WINDOWS_CENSUS_PLAN)
                    plan[field] = not value if type(value) is bool else (True if type(value) is int else "wrong")
                    self.census_check("synthetic_census_plan_rejected", plan=plan)
            for rows in ([], self.census_fixture()["rows"][:-1], [self.census_fixture()["rows"][0]] * 7):
                o = self.census_fixture(); o["rows"] = rows
                self.census_check("synthetic_census_scope_rejected", o)
            for field, value in (("location", "LOCAL_MACHINE"), ("store", "MY"),
                                 ("open_calls", 2), ("opened_existing_read_only", False),
                                 ("enumeration_calls", 0), ("contexts_consumed", 1),
                                 ("terminal", "ERROR_ACCESS_DENIED"), ("close_calls", 0),
                                 ("close_check_passed", False), ("open_calls", True)):
                o = self.census_fixture(); o["rows"][0][field] = value
                self.census_check("synthetic_census_row_rejected", o)
            for field, value in (("certificates_seen", -1), ("certificates_seen", True),
                                 ("certificates_seen", n + 1), ("start_ms", -1),
                                 ("end_ms", 1001), ("end_ms", True)):
                o = self.census_fixture(); o["rows"][0][field] = value
                self.census_check("synthetic_census_budget_rejected", o)
            o = self.census_fixture(); o["rows"][1]["start_ms"] = 99
            self.census_check("synthetic_census_budget_rejected", o)
            for key, value in (("external_deadline_armed", False), ("worker_exit_confirmed", False),
                               ("worker_handle_released", False), ("network_isolation_confirmed", False),
                               ("network_requests", 1), ("store_writes", 1), ("certificate_exports", 1),
                               ("chain_calls", 1), ("network_requests", False)):
                o = self.census_fixture(); o["supervisor"][key] = value
                self.census_check("synthetic_census_supervisor_rejected", o)
            for elapsed in (599, 6001, True, None):
                o = self.census_fixture(); o["supervisor"]["elapsed_ms"] = elapsed
                self.census_check("synthetic_census_budget_rejected", o)
            o = self.census_fixture(); o["rows"][0]["certificate_der"] = b"fixture"
            self.census_check("synthetic_census_row_shape_rejected", o)
            o = self.census_fixture(); o["owner_approved"] = True
            self.census_check("synthetic_census_shape_rejected", o)
            for guard in guards:
                guard.assert_not_called()
        with self.assertRaises(TypeError):
            gate.FIXTURE_WINDOWS_CENSUS_PLAN["read_only"] = False

    def exercise_windows_wire(self):
        plan = dict(gate.FIXTURE_WINDOWS_CENSUS_PLAN)
        # Expected counters are independently specified, not a second run.
        # They prove previous contexts consumed on a null/error return and
        # explicit release only when an allocated context is still owned.
        cases = {
            "complete": ("synthetic_windows_wire_complete", True, True, (6, 27, 21, 0, 6)),
            "empty": ("synthetic_windows_wire_complete", True, True, (6, 6, 0, 0, 6)),
            "stale_success_error": ("synthetic_windows_wire_complete", True, True, (6, 27, 21, 0, 6)),
            "exact_cap": ("synthetic_windows_wire_complete", True, True, (6, 4120, 4114, 0, 6)),
            "open_denied": ("synthetic_census_open_failed", False, True, (3, 5, 3, 0, 2)),
            "enum_denied": ("synthetic_census_enum_failed", False, True, (3, 7, 4, 0, 3)),
            "unexpected_end": ("synthetic_census_enum_failed", False, True, (3, 7, 4, 0, 3)),
            "over_cap": ("synthetic_census_cap_exceeded", False, True, (3, 4102, 4099, 1, 3)),
            "deadline": ("synthetic_census_deadline", False, True, (3, 6, 3, 1, 3)),
            "free_failed": ("synthetic_census_cleanup_unverified", False, False, (3, 4102, 4099, 1, 3)),
            "close_failed": ("synthetic_census_cleanup_unverified", False, False, (3, 9, 6, 0, 3)),
        }
        self.assertEqual(set(cases), gate.FIXTURE_WINDOWS_WIRE_SCENARIOS)
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "subprocess.Popen")]
            for scenario, (reason, complete, cleanup, counters) in cases.items():
                with self.subTest(wire=scenario):
                    result = gate.rehearse_windows_census_wire(plan, scenario)
                    self.assertEqual(result["reason"], reason)
                    self.assertIs(result["synthetic_windows_wire_complete"], complete)
                    self.assertIs(result["synthetic_windows_census_consistent"], complete)
                    self.assertIs(result["synthetic_context_cleanup_verified"], cleanup)
                    self.assertEqual(tuple(result["synthetic_" + k] for k in (
                        "open_calls", "enum_calls", "consumed_contexts", "explicit_free_calls",
                        "close_calls")), counters)
                    self.assertEqual(result["status"], "blocked")
                    self.assertEqual(result["network_requests"], 0)
                    for key in ("actual_windows_api_called", "actual_external_deadline_verified",
                                "actual_census_executed", "actual_network_isolation_verified",
                                "actual_store_handles_verified", "actual_trust_store_verified",
                                "actual_physical_store_provenance_verified", "census_authorized",
                                "bootstrap_authorized", "actual_connection_authorized",
                                "listing_authorized", "download_authorized", "credentials_accessed",
                                "trust_store_modified"):
                        self.assertIs(result[key], False)
                    for key in ("rows", "store", "location", "context", "handle"):
                        self.assertNotIn(key, result)
            for scenario in ("real", None, True, [], "stall"):
                result = gate.rehearse_windows_census_wire(plan, scenario)
                self.assertEqual(result["reason"], "synthetic_census_wire_scenario_rejected")
                self.assertEqual(result["synthetic_open_calls"], 0)
            result = gate.rehearse_windows_census_wire(dict(plan, read_only=False))
            self.assertEqual(result["reason"], "synthetic_census_plan_rejected")
            self.assertEqual(result["synthetic_open_calls"], 0)
            for guard in guards:
                guard.assert_not_called()

    def exercise_windows_native_abi(self):
        import ctypes as c
        plan = dict(gate.WINDOWS_CENSUS_ABI_PLAN)
        census = dict(gate.FIXTURE_WINDOWS_CENSUS_PLAN)
        # Exact Windows SDK values, independent of fake callback constants.
        self.assertEqual((plan["provider"], plan["current_user_flags"],
                          plan["local_machine_flags"], plan["checked_close_flag"],
                          plan["normal_terminal"]), (10, 0x1C000, 0x2C000, 2, 0x80092004))
        self.assertEqual(c.sizeof(c.c_void_p), 8)
        self.assertEqual(tuple(c.sizeof(t) for t in (c.c_uint32, c.c_int32, c.c_uint16)), (4, 4, 2))
        with ExitStack() as stack:
            targets = ("ctypes.CDLL", "ctypes.PyDLL", "socket.socket", "socket.create_connection",
                       "socket.getaddrinfo", "ssl.SSLContext", "subprocess.Popen")
            if hasattr(c, "WinDLL"):
                targets += ("ctypes.WinDLL",)
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("no native loads")))
                      for target in targets]
            for scenario in sorted(gate.FIXTURE_WINDOWS_WIRE_SCENARIOS):
                with self.subTest(abi=scenario):
                    expected = gate.rehearse_windows_census_wire(census, scenario)
                    actual = gate.rehearse_windows_native_abi(plan, census, scenario)
                    # Compare all existing results against the separately
                    # verified fixed fake counts and fail-closed verdicts.
                    for key, value in expected.items():
                        self.assertEqual(actual[key], value, key)
                    self.assertIs(actual["synthetic_abi_marshalling_verified"],
                                  expected["synthetic_windows_wire_complete"])
                    for key in ("actual_dll_loaded", "actual_abi_verified",
                                "actual_runtime_pin_verified", "actual_last_error_verified",
                                "native_execution_authorized", "actual_windows_api_called",
                                "actual_census_executed", "actual_trust_store_verified",
                                "census_authorized", "listing_authorized", "download_authorized"):
                        self.assertIs(actual[key], False)
            for key, value in plan.items():
                with self.subTest(abi_field=key):
                    changed = dict(plan)
                    changed[key] = not value if type(value) is bool else (True if type(value) is int else "wrong")
                    result = gate.rehearse_windows_native_abi(changed, census)
                    self.assertEqual(result["reason"], "synthetic_abi_plan_rejected")
                    self.assertEqual(result["synthetic_open_calls"], 0)
            for guard in guards:
                guard.assert_not_called()
        result = gate.windows_native_candidate_status()
        self.assertFalse(result["native_execution_authorized"])
        self.assertFalse(result["actual_dll_loaded"])
        with self.assertRaises(TypeError):
            gate.WINDOWS_CENSUS_ABI_PLAN["pointer_bits"] = 32

    def exercise_windows_owner_preflight(self):
        import json
        import os
        root = pathlib.Path(__file__).resolve().parents[1]
        script = root / "scripts/sentinel_reference_laser_windows_owner_preflight.ps1"
        source = script.read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(),
                         "69878cee90a4a90035a325a206e70e5e64177981b53ed0041b8e6f83589c2bc1")
        self.assertNotIn(b"Get-AuthenticodeSignature", source)
        self.assertNotIn(b"CertOpenStore", source)
        self.assertNotIn(b"Invoke-WebRequest", source)
        # Linux validates the source pin only. Windows hosted CI executes
        # Plan, synthetic in-memory Fixture, and denied owner entry.
        if sys.platform != "win32":
            return
        powershell = (pathlib.Path(os.environ["SystemRoot"]) /
                      "System32/WindowsPowerShell/v1.0/powershell.exe")
        cases = [
            (["-Mode", "Plan"], 0, "preflight_plan_only"),
            (["-Mode", "Fixture"], 0, "synthetic_pe_fixture_complete"),
            (["-Mode", "OwnerPreflight", "-PythonRoot", r"C:\fixture"], 2,
             "owner_preflight_not_authorized"),
            (["-Mode", "OwnerPreflight", "-ConfirmOwnerPreflight"], 2,
             "owner_preflight_not_authorized"),
        ]
        for args, code, reason in cases:
            with self.subTest(owner_preflight=reason, args=args):
                result = subprocess.run(
                    [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive",
                     "-File", str(script), *args],
                    capture_output=True, timeout=15, encoding="utf-8")
                self.assertEqual(result.returncode, code, result.stderr)
                receipt = json.loads(result.stdout)
                self.assertEqual(receipt["reason"], reason)
                self.assertEqual(receipt["decision"], "HOLD")
                self.assertEqual(receipt["files_observed"], 0)
                for key in ("file_observation_complete", "python_executed", "runtime_version_verified",
                            "file_provenance_verified", "native_binding_authorized",
                            "certificate_store_accessed", "census_authorized", "isolation_verified",
                            "external_deadline_verified", "listing_authorized", "download_authorized"):
                    self.assertIs(receipt[key], False)
                for key in ("explicit_dll_loads", "explicit_network_requests"):
                    self.assertEqual(receipt[key], 0)
                self.assertNotIn("observations", receipt)
                if reason == "preflight_plan_only":
                    self.assertEqual(receipt["max_files"], 7)
                    self.assertEqual(receipt["max_file_bytes"], 32 * 1024 * 1024)
                    self.assertEqual(receipt["max_total_bytes"], 96 * 1024 * 1024)
                if reason == "synthetic_pe_fixture_complete":
                    self.assertEqual(receipt["synthetic_positive_cases"], 2)
                    self.assertEqual(receipt["synthetic_negative_cases"], 7)
                    self.assertEqual(receipt["synthetic_path_rejections"], 7)

    def exercise_windows_owner_preflight_supervisor(self):
        import json
        import os
        root = pathlib.Path(__file__).resolve().parents[1]
        script = root / "scripts/sentinel_reference_laser_windows_owner_preflight_supervisor.ps1"
        source = script.read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(),
                         "43605b12b5e49beb629ec487dd32845ec3ac5455b62064ac7c2931d2d8c78647")
        for forbidden in (b"Get-AuthenticodeSignature", b"CertOpenStore", b"Invoke-WebRequest",
                          b"Test-NetConnection", b"Set-NetAdapter", b"Disable-NetAdapter",
                          b"-ExecutionPolicy"):
            self.assertNotIn(forbidden, source)
        # Hosted CI must not perform an actual owner or network census.
        if sys.platform != "win32":
            return
        powershell = (pathlib.Path(os.environ["SystemRoot"]) /
                      "System32/WindowsPowerShell/v1.0/powershell.exe")
        cases = [
            (["-Mode", "Plan"], 0, "supervisor_plan_only"),
            (["-Mode", "Fixture"], 0, "synthetic_supervisor_complete"),
            (["-Mode", "Owner", "-PythonRoot", r"C:\fixture"], 2,
             "owner_preflight_not_authorized"),
            (["-Mode", "Owner", "-ConfirmApprovedOneShot"], 2,
             "owner_preflight_not_authorized"),
        ]
        for args, code, reason in cases:
            with self.subTest(supervisor=reason, args=args):
                result = subprocess.run(
                    [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive",
                     "-File", str(script), *args],
                    capture_output=True, timeout=40, encoding="utf-8")
                self.assertEqual(result.returncode, code, result.stderr)
                receipt = json.loads(result.stdout)
                self.assertEqual(receipt["reason"], reason)
                self.assertEqual(receipt["decision"], "HOLD")
                self.assertNotIn("private_file_report", receipt)
                for key in ("preflight_dispatched", "pre_network_census_passed",
                            "post_network_census_passed", "owner_report_accepted",
                            "actual_network_isolation_verified", "actual_runtime_provenance_verified",
                            "certificate_store_accessed", "native_binding_authorized",
                            "census_authorized", "listing_authorized", "download_authorized",
                            "network_configuration_changed"):
                    self.assertIs(receipt[key], False)
                self.assertEqual(receipt["explicit_network_probes"], 0)
                if reason == "supervisor_plan_only":
                    self.assertEqual(receipt["child_deadline_ms"], 20000)
                    self.assertEqual(receipt["network_census_deadline_ms"], 10000)
                if reason == "synthetic_supervisor_complete":
                    self.assertIs(receipt["child_pin_verified"], True)
                    self.assertIs(receipt["synthetic_timeout_cleanup"], True)
                    self.assertEqual(receipt["synthetic_receipt_rejections"], 4)

    @staticmethod
    def capture_native_fixture(argv, cwd, env, timeout=30):
        """Test-only fixed callers; bounded retained bytes per pipe, no communicate.

        Not a hard OS deadline: creation, individual OS calls and inherited pipe
        handles can outlive the observation. Failure never yields a receipt.
        """
        import threading
        import time
        from scripts import sentinel_reference_laser_windows_evidence_contract as evidence
        start = time.monotonic_ns()
        stop = start + int(timeout * 1_000_000_000)
        child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        streams = (child.stdout, child.stderr)
        buffers = [bytearray(), bytearray()]
        bad = threading.Event()
        limits = (evidence.MAX_STDOUT, 0)

        def drain(index):
            try:
                while len(buffers[index]) <= limits[index]:
                    chunk = streams[index].read(limits[index] + 1 - len(buffers[index]))
                    if not chunk:
                        return
                    buffers[index].extend(chunk)
                bad.set()
            except (OSError, ValueError):
                bad.set()

        workers = [threading.Thread(target=drain, args=(i,), daemon=True) for i in range(2)]
        for worker in workers:
            worker.start()
        reason = "deadline"
        try:
            while time.monotonic_ns() < stop:
                if bad.is_set():
                    reason = "capture_rejected"
                    break
                if child.poll() is not None and not any(w.is_alive() for w in workers):
                    reason = "capture_rejected" if bad.is_set() else "complete"
                    break
                bad.wait(0.005)
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=2)
            for worker in workers:
                worker.join(timeout=1)
            # Never close a pipe from another thread while its read is blocked.
            if any(w.is_alive() for w in workers):
                raise AssertionError("fixture pipe cleanup not confirmed")
            for stream in streams:
                stream.close()
        return reason, bytes(buffers[0]), bytes(buffers[1]), child.returncode, time.monotonic_ns() - start

    def exercise_pe_dependency_contract(self):
        import struct
        from scripts import sentinel_reference_laser_windows_pe_dependency_contract as dep
        root = pathlib.Path(__file__).resolve().parents[1]
        source = root / "scripts/sentinel_reference_laser_windows_pe_dependency_contract.py"
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         "84220d3200f346a3e085a3f3f7213eaf661529a7d1b8d8f50cac7db21e8eeafc")
        # Artificial PE layout with two normal imports, named and ordinal.
        image = bytearray(1024)
        pe, opt, section = 64, 88, 328
        image[:2] = b"MZ"
        struct.pack_into("<I", image, 60, pe)
        image[pe:pe + 4] = b"PE\0\0"
        struct.pack_into("<HH", image, pe + 4, 0x8664, 1)
        struct.pack_into("<HH", image, pe + 20, 240, 2)
        struct.pack_into("<H", image, opt, 0x20B)
        struct.pack_into("<II", image, opt + 56, 0x2000, 0x200)
        struct.pack_into("<I", image, opt + 108, 16)
        struct.pack_into("<II", image, opt + 120, 0x1000, 60)
        image[section:section + 8] = b".idata\0\0"
        struct.pack_into("<IIII", image, section + 8, 0x200, 0x1000, 0x200, 0x200)
        struct.pack_into("<IIIII", image, 0x200, 0x1060, 0, 0, 0x1040, 0x1080)
        struct.pack_into("<IIIII", image, 0x214, 0x10C0, 0, 0, 0x1050, 0x10E0)
        image[0x240:0x24D] = b"KERNEL32.dll\0"
        image[0x250:0x25C] = b"fixture.dll\0"
        for p in (0x260, 0x280):
            struct.pack_into("<QQ", image, p, 0x10A0, 0)
        image[0x2A2:0x2AE] = b"FixtureName\0"
        for p in (0x2C0, 0x2E0):
            struct.pack_into("<QQ", image, p, (1 << 63) | 7, 0)
        self.assertEqual(len(image), 1024)

        def check(data, reason, imports=()):
            result = dep.inspect_fixture(data)
            self.assertEqual(result["decision"], "HOLD")
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["ordinary_imports"], imports)
            self.assertEqual(result["ordinary_import_count"], sum(n for _, n in imports))
            self.assertIs(result["static_indicators_prove_no_egress"], False)
            self.assertIs(result["static_indicators_complete_for_layout"], bool(imports))
            if not imports:
                self.assertIsNone(result["static_indicators"])
            for k in ("actual_dependency_provenance_verified", "actual_runtime_provenance_verified",
                      "actual_network_isolation_verified", "hard_os_deadline_verified", "native_binding_authorized",
                      "census_authorized", "listing_authorized", "download_authorized"):
                self.assertIs(result[k], False)
            return result
        result = check(bytes(image), "ordinary_imports_observed", (("fixture.dll", 1), ("kernel32.dll", 1)))
        self.assertEqual(result["binary_sha256"], hashlib.sha256(image).hexdigest())
        expected = dict(network_module_count=0, network_named_thunk_count=0,
                        dynamic_loader_thunk_count=0, ordinal_thunk_count=1,
                        api_set_module_count=0)
        self.assertEqual(result["static_indicators"], expected)
        for module, symbol, changes in (
                (b"WS2_32.dll", b"connect", {"network_module_count": 1, "network_named_thunk_count": 1}),
                (b"KERNEL32.dll", b"GetProcAddress", {"dynamic_loader_thunk_count": 1}),
                (b"api-ms-test.dll", b"FixtureName", {"api_set_module_count": 1}),
                (b"fixture2.dll", b"connect", {"network_named_thunk_count": 1}),
                (b"KERNEL32.dll", b"getprocaddress", {})):
            variant = bytearray(image)
            variant[0x240:0x250] = (module + b"\0").ljust(16, b"\0")
            variant[0x2A2:0x2C0] = (symbol + b"\0").ljust(30, b"\0")
            with self.subTest(static_module=module, static_symbol=symbol):
                observed = check(bytes(variant), "ordinary_imports_observed",
                                 tuple(sorted((("fixture.dll", 1), (module.decode().lower(), 1)))))
                self.assertEqual(observed["static_indicators"], {**expected, **changes})
                self.assertNotIn(symbol.decode(), repr(observed["static_indicators"]))
        # An apparent zero in all categories still cannot prove no egress.
        no_hits = bytearray(image)
        for p in (0x2C0, 0x2E0):
            struct.pack_into("<QQ", no_hits, p, 0x10A0, 0)
        observed = check(bytes(no_hits), "ordinary_imports_observed",
                         (("fixture.dll", 1), ("kernel32.dll", 1)))
        self.assertEqual(observed["static_indicators"], dict.fromkeys(expected, 0))
        # Late parse failure must discard partial positive observations.
        late_failure = bytearray(image)
        late_failure[0x240:0x250] = b"WS2_32.dll\0".ljust(16, b"\0")
        struct.pack_into("<Q", late_failure, 0x2E0, 0)
        check(bytes(late_failure), "unsupported_pe_layout")
        for offset, fmt, value in (
                (60, "I", 0xFFFFFFFF), (pe + 4, "H", 0x14C), (pe + 6, "H", 97),
                (opt, "H", 0x10B), (opt + 108, "I", 15), (opt + 120, "I", 0xFFFFFFF0),
                (opt + 124, "I", 40), (opt + 112 + 11 * 8, "I", 0x1000),
                (opt + 112 + 13 * 8, "I", 0x1000), (opt + 112 + 14 * 8, "I", 0x1000),
                (section + 20, "I", 0x100), (section + 16, "I", 0x1000),
                (0x204, "I", 1), (0x220, "I", 0x1040), (0x228, "I", 1),
                (0x260, "Q", 0xFFFFFFFF), (0x280, "Q", 0x10B0),
                (0x2C0, "Q", (1 << 63) | (1 << 16)), (0x2E0, "Q", (1 << 63) | (1 << 16))):
            with self.subTest(pe_offset=offset):
                mutated = bytearray(image)
                struct.pack_into("<" + fmt, mutated, offset, value)
                check(bytes(mutated), "unsupported_pe_layout")
        mutated = bytearray(image)
        mutated[0x240:0x24D] = b"a/invalid.dll"
        check(bytes(mutated), "unsupported_pe_layout")
        check(bytes(image[:700]), "unsupported_pe_layout")
        check(bytes(image[:255]), "image_size_rejected")
        check(b"x" * (dep.MAX_BYTES + 1), "image_size_rejected")
        check(bytearray(image), "image_size_rejected")
        return bytes(image)

    def exercise_native_file_contract(self):
        import atexit
        import json
        import os
        import re
        import struct
        import tempfile
        artificial_pe = self.exercise_pe_dependency_contract()
        from scripts import sentinel_reference_laser_windows_pe_dependency_contract as dependency
        from scripts import sentinel_reference_laser_windows_build_origin_contract as origin
        root = pathlib.Path(__file__).resolve().parents[1]
        source = root / "scripts/sentinel_reference_laser_windows_file_contract.c"
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         "85b3babed7e28fb2caa53a50cc24618c7f3477e315967ef5736183d833af586d")
        reader_source = root / "scripts/sentinel_reference_laser_windows_reader_fixture.c"
        self.assertEqual(hashlib.sha256(reader_source.read_bytes()).hexdigest(),
                         "ffd19bbc87701bd41fec25e2e50b1ec35128f9bd0415de7b9fba4c2d726e2c45")
        job_source = root / "scripts/sentinel_reference_laser_windows_job_fixture.c"
        self.assertEqual(hashlib.sha256(job_source.read_bytes()).hexdigest(),
                         "278b32ff5e855020e30fef7846294268e01dcb03b9d27d8c0e7eecee801a0f83")
        composition_source = root / "scripts/sentinel_reference_laser_windows_reader_job_composition.c"
        self.assertEqual(hashlib.sha256(composition_source.read_bytes()).hexdigest(),
                         "775fbf8b9a5192d97456ea8d0f59dcdbe4919cf0848f4a3c8ea5295a4d6669b5")
        path_source = root / "scripts/sentinel_reference_laser_windows_path_fixture.c"
        self.assertEqual(hashlib.sha256(path_source.read_bytes()).hexdigest(),
                         "514887165775766035a3ab5410688aeae6196ba92194bc0e583ae93df3c1098c")
        guarded_source = root / "scripts/sentinel_reference_laser_windows_guarded_reader_job_composition.c"
        self.assertEqual(hashlib.sha256(guarded_source.read_bytes()).hexdigest(),
                         "86c69314afc934a3734ba538124bc6df741d6284821afb43c00ba4659aad4e0b")
        from scripts import sentinel_reference_laser_windows_evidence_contract as evidence
        evidence_source = root / "scripts/sentinel_reference_laser_windows_evidence_contract.py"
        self.assertEqual(hashlib.sha256(evidence_source.read_bytes()).hexdigest(),
                         "aeef55b842211779284f50ca1a2267b5a9e246658595112111055b92d7b5bdb8")
        origin_source = root / "scripts/sentinel_reference_laser_windows_build_origin_contract.py"
        self.assertEqual(hashlib.sha256(origin_source.read_bytes()).hexdigest(),
                         "7f01dbe294bf24a3f896e314545bc69813fc5b250acf6381841a3617d1372680")
        artificial_witness = {"platform": "win32", "recipe": origin.WINDOWS_FLAGS,
                              "source_before": dict(origin.SOURCE_PINS), "source_after": dict(origin.SOURCE_PINS),
                              "compiler_before": origin.REFERENCE_COMPILER, "compiler_after": origin.REFERENCE_COMPILER,
                              "target": origin.REFERENCE_TARGET, "version": origin.REFERENCE_VERSION,
                              "distinct_output_slots": True}

        def check_origin(first, second, witness, reason):
            result = origin.compare_build_pair(first, second, witness)
            self.assertEqual(result["decision"], "HOLD")
            self.assertEqual(result["reason"], reason)
            self.assertIs(result["same_toolchain_repeat_match"], reason == "same_toolchain_repeat_observed")
            for key in ("actual_build_provenance_verified", "actual_dependency_provenance_verified",
                        "actual_runtime_provenance_verified", "actual_network_isolation_verified",
                        "hard_os_deadline_verified", "native_binding_authorized", "census_authorized",
                        "listing_authorized", "download_authorized"):
                self.assertIs(result[key], False)
            return result
        artificial_result = check_origin(artificial_pe, artificial_pe, artificial_witness, "same_toolchain_repeat_observed")
        self.assertIs(artificial_result["historical_compiler_match"], True)
        self.assertIs(artificial_result["historical_import_match"], False)
        drift = {**artificial_witness, "compiler_before": "0" * 64, "compiler_after": "0" * 64}
        self.assertIs(check_origin(artificial_pe, artificial_pe, drift, "same_toolchain_repeat_observed")
                      ["historical_compiler_match"], False)
        stamped = bytearray(artificial_pe)
        struct.pack_into("<I", stamped, 72, 1)
        check_origin(bytes(stamped), bytes(stamped), artificial_witness, "timestamp_not_zero")
        check_origin(b"not-pe", b"not-pe", artificial_witness, "pe_binding_rejected")
        check_origin(artificial_pe, artificial_pe + b"x", artificial_witness, "repeat_bytes_differ")
        check_origin(artificial_pe, b"", artificial_witness, "binary_size_rejected")
        for key, value, reason in (
                ("source_after", {**origin.SOURCE_PINS, "job_fixture": "0" * 64}, "source_recipe_rejected"),
                ("recipe", origin.WINDOWS_FLAGS[:-1], "source_recipe_rejected"),
                ("distinct_output_slots", False, "source_recipe_rejected"),
                ("compiler_after", "0" * 64, "compiler_observation_rejected"),
                ("platform", "owner", "witness_rejected")):
            check_origin(artificial_pe, artificial_pe, {**artificial_witness, key: value}, reason)
        # Independent conservative prefix check on the transient compiler output,
        # not a loader, signature verifier, or imported dependency census.
        def pe_x64_executable(prefix):
            if not 256 <= len(prefix) <= 4096 or prefix[:2] != b"MZ":
                return False
            offset = struct.unpack_from("<I", prefix, 60)[0]
            if not 64 <= offset <= len(prefix) - 26:
                return False
            machine = struct.unpack_from("<H", prefix, offset + 4)[0]
            size, flags, magic = struct.unpack_from("<HHH", prefix, offset + 20)
            return (prefix[offset:offset + 4] == b"PE\0\0" and machine == 0x8664
                    and 112 <= size <= len(prefix) - offset - 24
                    and bool(flags & 2) and not flags & 0x2000 and magic == 0x20B)

        header = bytearray(4096)
        header[:2] = b"MZ"
        struct.pack_into("<I", header, 60, 64)
        header[64:68] = b"PE\0\0"
        struct.pack_into("<H", header, 68, 0x8664)
        struct.pack_into("<HHH", header, 84, 240, 2, 0x20B)
        self.assertTrue(pe_x64_executable(header))
        for offset, value in ((0, 0), (60, 255), (64, 0), (68, 0),
                              (84, 0), (86, 0), (87, 0x20), (88, 0)):
            mutated = bytearray(header)
            mutated[offset] = value
            self.assertFalse(pe_x64_executable(mutated), offset)
        self.assertFalse(pe_x64_executable(header[:255]))

        windows = sys.platform == "win32"
        if not windows and sys.platform != "linux":
            return
        if windows:
            # Only the existing hosted CI fixture, never an owner launch path.
            if os.environ.get("GITHUB_ACTIONS") != "true":
                self.assertFalse(os.environ.get("ImageVersion"), "ambiguous hosted runner")
                return
            self.assertEqual(os.environ.get("RUNNER_OS"), "Windows")
            compiler = pathlib.Path(r"C:\mingw64\bin\gcc.exe")
            system = pathlib.Path(os.environ["SystemRoot"])
            self.assertTrue(system.is_absolute())
        else:
            compiler = pathlib.Path("/usr/bin/gcc")
        self.assertTrue(compiler.is_file(), "reviewed hosted GCC path required")
        with tempfile.TemporaryDirectory() as directory:
            binary = pathlib.Path(directory) / ("native-file-contract.exe" if windows
                                                  else "native-file-contract")
            env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
            flags = []
            if windows:
                env = {"PATH": str(compiler.parent) + ";" + str(system / "System32"),
                       "SystemRoot": str(system), "WINDIR": str(system),
                       "TEMP": directory, "TMP": directory, "LC_ALL": "C"}
                flags = ["-static"]
                target = subprocess.run([str(compiler), "-dumpmachine"], cwd=directory,
                                        env=env, capture_output=True, timeout=5)
                self.assertEqual(target.returncode, 0)
                self.assertEqual(target.stdout.strip(), b"x86_64-w64-mingw32")
                self.assertEqual(target.stderr, b"")
                version = subprocess.run([str(compiler), "-dumpfullversion"], cwd=directory,
                                         env=env, capture_output=True, timeout=5)
                self.assertEqual(version.returncode, 0)
                self.assertEqual(version.stderr, b"")
                self.assertIsNotNone(re.fullmatch(rb"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",
                                                  version.stdout.strip()))
                # These are observed image-tool facts, not independent pins.
                self.assertLessEqual(compiler.stat().st_size, 32 * 1024 * 1024)
                compiler_digest = hashlib.sha256(compiler.read_bytes()).hexdigest()
            build = subprocess.run(
                [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", "-O2", *flags, str(source), "-o", str(binary)],
                cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(build.returncode, 0, build.stderr)
            if windows:
                self.assertEqual(build.stderr, b"")
                self.assertLessEqual(binary.stat().st_size, 4 * 1024 * 1024)
                with binary.open("rb") as stream:
                    self.assertTrue(pe_x64_executable(stream.read(4096)))
                binary_digest = hashlib.sha256(binary.read_bytes()).hexdigest()
                build_receipt = ("Native Windows fixture: target=x86_64-w64-mingw32 "
                                 "gcc=" + version.stdout.strip().decode("ascii") +
                                 " compiler_sha256=" + compiler_digest +
                                 " fixture_sha256=" + binary_digest +
                                 " provenance=held")
            for args, code, reason, fixture in (
                    (["--plan"], 0, "native_file_contract_plan_only", False),
                    (["--fixture"], 0, "native_file_contract_fixture_complete", True),
                    ([], 2, "native_file_contract_owner_held", False),
                    (["--owner"], 2, "native_file_contract_owner_held", False),
                    (["--fixture", "unexpected"], 2, "native_file_contract_owner_held", False),
                    (["--plan", "private-path-fixture"], 2, "native_file_contract_owner_held", False)):
                with self.subTest(native_file_contract=args):
                    result = subprocess.run(
                        [str(binary), *args], cwd=directory, env=env if windows else {"LC_ALL": "C"},
                        capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, code)
                    self.assertEqual(result.stderr, b"")
                    self.assertLessEqual(len(result.stdout), 1024)
                    self.assertEqual(json.loads(result.stdout), {
                        "decision": "HOLD", "reason": reason,
                        "synthetic_fixture_passed": fixture, "owner_entrypoint": False,
                        "private_files_read": 0, "network_requests": 0,
                        "certificate_store_accessed": False, "python_executed": False,
                        "actual_runtime_provenance_verified": False,
                        "actual_network_isolation_verified": False,
                        "native_binding_authorized": False, "census_authorized": False,
                        "listing_authorized": False, "download_authorized": False,
                    })
                    self.assertNotIn(b"private-path-fixture", result.stdout)
            if windows:
                self.assertEqual(hashlib.sha256(binary.read_bytes()).hexdigest(), binary_digest)
            reader_binary = pathlib.Path(directory) / ("native-reader.exe" if windows else "native-reader")
            compiled = subprocess.run(
                [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", "-O2", *flags, str(reader_source), "-o", str(reader_binary)],
                cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            if windows:
                self.assertEqual(compiled.stderr, b"")
                self.assertLessEqual(reader_binary.stat().st_size, 4 * 1024 * 1024)
                with reader_binary.open("rb") as stream:
                    self.assertTrue(pe_x64_executable(stream.read(4096)))
                reader_digest = hashlib.sha256(reader_binary.read_bytes()).hexdigest()
            fixture_file = pathlib.Path(directory) / "native-reader-fixture.bin"
            expected = bytes((i ^ 0x5A) & 0xFF for i in range(4096))
            def check_reader(args, code, reason, metadata=False, handle=False):
                result = subprocess.run([str(reader_binary), *args], cwd=directory,
                                        env=env if windows else {"LC_ALL": "C"},
                                        capture_output=True, timeout=5)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertLessEqual(len(result.stdout), 1024)
                self.assertEqual(json.loads(result.stdout), {
                    "decision": "HOLD", "reason": reason,
                    "metadata_fixture_passed": metadata, "windows_handle_fixture_passed": handle,
                    "owner_entrypoint": False, "private_files_read": 0, "network_requests": 0,
                    "native_binding_authorized": False, "actual_runtime_provenance_verified": False,
                    "actual_network_isolation_verified": False, "certificate_store_accessed": False,
                    "census_authorized": False, "listing_authorized": False, "download_authorized": False,
                })
                self.assertNotIn(b"private-path-fixture", result.stdout)

            check_reader(["--plan"], 0, "reader_plan_only")
            for args in ([], ["--owner"], ["--fixture", "private-path-fixture"]):
                check_reader(args, 2, "reader_owner_held")
                self.assertFalse(fixture_file.exists())
            check_reader(["--fixture"], 0, "reader_windows_fixture_complete" if windows
                         else "reader_metadata_fixture_complete", True, windows)
            if windows:
                self.assertEqual(fixture_file.stat().st_size, 4096)
                self.assertEqual(fixture_file.read_bytes(), expected)
                # CREATE_NEW collision rejects without overwriting the first fixture.
                check_reader(["--fixture"], 2, "reader_handle_failed", True)
                self.assertEqual(fixture_file.stat().st_size, 4096)
                self.assertEqual(fixture_file.read_bytes(), expected)
                self.assertEqual(hashlib.sha256(reader_binary.read_bytes()).hexdigest(), reader_digest)
            else:
                self.assertFalse(fixture_file.exists())
            job_binary = pathlib.Path(directory) / ("native-job.exe" if windows else "native-job")
            compiled = subprocess.run(
                [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", "-O2", *flags, str(job_source), "-o", str(job_binary)],
                cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            if windows:
                self.assertEqual(compiled.stderr, b"")
                self.assertLessEqual(job_binary.stat().st_size, 4 * 1024 * 1024)
                with job_binary.open("rb") as stream:
                    self.assertTrue(pe_x64_executable(stream.read(4096)))
                job_digest = hashlib.sha256(job_binary.read_bytes()).hexdigest()

            def check_job(args, code, reason, metadata=False, job=False,
                          executable=job_binary, cwd=directory):
                result = subprocess.run([str(executable), *args], cwd=cwd,
                                        env=env if windows else {"LC_ALL": "C"},
                                        capture_output=True, timeout=30)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertLessEqual(len(result.stdout), 1024)
                self.assertEqual(json.loads(result.stdout), {
                    "decision": "HOLD", "reason": reason,
                    "metadata_fixture_passed": metadata, "windows_job_fixture_passed": job,
                    "owner_entrypoint": False, "private_files_read": 0, "network_requests": 0,
                    "actual_runtime_provenance_verified": False, "actual_network_isolation_verified": False,
                    "hard_os_deadline_verified": False, "certificate_store_accessed": False,
                    "native_binding_authorized": False, "census_authorized": False,
                    "listing_authorized": False, "download_authorized": False,
                })
                self.assertNotIn(b"private-path-fixture", result.stdout)

            check_job(["--plan"], 0, "job_plan_only")
            for args in ([], ["--owner"], ["--fixture", "private-path-fixture"], ["--child-stall"],
                         ["--composition-fixture"]):
                check_job(args, 2, "job_owner_held")
            check_job(["--fixture"], 0, "job_windows_fixture_complete" if windows
                      else "job_metadata_fixture_complete", True, windows)
            if windows:
                self.assertEqual(hashlib.sha256(job_binary.read_bytes()).hexdigest(), job_digest)
            composition_binary = pathlib.Path(directory) / ("native-composition.exe" if windows
                                                               else "native-composition")
            compiled = subprocess.run(
                [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", "-O2", *flags, str(composition_source), "-o", str(composition_binary)],
                cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            if windows:
                self.assertEqual(compiled.stderr, b"")
                self.assertLessEqual(composition_binary.stat().st_size, 4 * 1024 * 1024)
                with composition_binary.open("rb") as stream:
                    self.assertTrue(pe_x64_executable(stream.read(4096)))
                composition_digest = hashlib.sha256(composition_binary.read_bytes()).hexdigest()
            composition_cwd = pathlib.Path(directory) / "composition-fixture"
            composition_cwd.mkdir()
            composed_file = composition_cwd / "native-reader-fixture.bin"
            for args, code, reason in ((["--plan"], 0, "job_plan_only"),
                                       (["--owner"], 2, "job_owner_held"),
                                       (["--composition-fixture", "private-path-fixture"], 2, "job_owner_held")):
                check_job(args, code, reason, executable=composition_binary, cwd=composition_cwd)
                self.assertFalse(composed_file.exists())
            check_job(["--composition-fixture"], 0,
                      "composition_windows_complete" if windows else "composition_metadata_complete",
                      True, windows, executable=composition_binary, cwd=composition_cwd)
            if windows:
                self.assertEqual(composed_file.stat().st_size, 4096)
                self.assertEqual(composed_file.read_bytes(), expected)
                self.assertEqual(hashlib.sha256(composition_binary.read_bytes()).hexdigest(), composition_digest)
                self.assertEqual(list(composition_cwd.iterdir()), [composed_file])
            else:
                self.assertFalse(composed_file.exists())
                self.assertEqual(list(composition_cwd.iterdir()), [])
            path_binary = pathlib.Path(directory) / ("native-path.exe" if windows else "native-path")
            compiled = subprocess.run(
                [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", "-O2", *flags, str(path_source), "-o", str(path_binary)],
                cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            self.assertEqual(compiled.stderr, b"")
            if windows:
                self.assertLessEqual(path_binary.stat().st_size, 4 * 1024 * 1024)
                with path_binary.open("rb") as stream:
                    self.assertTrue(pe_x64_executable(stream.read(4096)))
                path_digest = hashlib.sha256(path_binary.read_bytes()).hexdigest()
            path_cwd = pathlib.Path(directory) / "path-fixture"
            path_cwd.mkdir()

            def check_path(args, code, reason, metadata=False, handles=False):
                result = subprocess.run([str(path_binary), *args], cwd=path_cwd,
                                        env=env if windows else {"LC_ALL": "C"},
                                        capture_output=True, timeout=15)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertLessEqual(len(result.stdout), 1024)
                self.assertEqual(json.loads(result.stdout), {
                    "decision": "HOLD", "reason": reason,
                    "metadata_fixture_passed": metadata, "windows_path_fixture_passed": handles,
                    "owner_entrypoint": False, "private_files_read": 0, "fixture_bytes_read": 0,
                    "network_requests": 0, "physical_residency_verified": False,
                    "actual_network_isolation_verified": False, "actual_runtime_provenance_verified": False,
                    "native_binding_authorized": False, "census_authorized": False,
                    "listing_authorized": False, "download_authorized": False,
                })
                self.assertNotIn(b"private-path-fixture", result.stdout)

            for args, code, reason in ((["--plan"], 0, "path_plan_only"), ([], 2, "path_owner_held"),
                                       (["--owner"], 2, "path_owner_held"),
                                       (["--fixture", "private-path-fixture"], 2, "path_owner_held")):
                check_path(args, code, reason)
                self.assertEqual(list(path_cwd.iterdir()), [])
            check_path(["--fixture"], 0, "path_windows_complete" if windows
                       else "path_metadata_complete", True, windows)
            if windows:
                names = {"path-fixture-a.bin", "path-fixture-b.bin", "path-fixture-alias.bin"}
                self.assertEqual({p.name for p in path_cwd.iterdir()}, names)
                a = (path_cwd / "path-fixture-a.bin").stat()
                b = (path_cwd / "path-fixture-b.bin").stat()
                alias = (path_cwd / "path-fixture-alias.bin").stat()
                self.assertEqual((a.st_size, b.st_size, alias.st_size), (0, 0, 0))
                self.assertEqual((a.st_nlink, b.st_nlink, alias.st_nlink), (2, 1, 2))
                self.assertTrue(os.path.samefile(path_cwd / "path-fixture-a.bin",
                                                path_cwd / "path-fixture-alias.bin"))
                self.assertFalse(os.path.samefile(path_cwd / "path-fixture-a.bin",
                                                 path_cwd / "path-fixture-b.bin"))
                check_path(["--fixture"], 2, "path_windows_failed", True)
                self.assertEqual({p.name for p in path_cwd.iterdir()}, names)
                self.assertEqual(hashlib.sha256(path_binary.read_bytes()).hexdigest(), path_digest)
            else:
                self.assertEqual(list(path_cwd.iterdir()), [])
            # Separate, never-executed repeat-build outputs. Same reviewed local
            # compiler, two fresh directories; not independent builders.
            origin_paths = {"guarded_reader_job_composition": guarded_source, "path_fixture": path_source,
                            "reader_fixture": reader_source, "job_fixture": job_source}
            def source_observation():
                return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in origin_paths.items()}
            def compiler_observation():
                with compiler.open("rb") as stream:
                    data = stream.read(32 * 1024 * 1024 + 1)
                self.assertTrue(0 < len(data) <= 32 * 1024 * 1024)
                return hashlib.sha256(data).hexdigest()
            source_before = source_observation()
            compiler_before = compiler_observation()
            if windows:
                self.assertEqual(compiler_before, compiler_digest)
                repeat_target = target.stdout.strip().decode("ascii")
                repeat_version = version.stdout.strip().decode("ascii")
            else:
                repeat_target = subprocess.run([str(compiler), "-dumpmachine"], env=env, capture_output=True,
                                                check=True, timeout=5).stdout.strip().decode("ascii")
                repeat_version = subprocess.run([str(compiler), "-dumpfullversion"], env=env, capture_output=True,
                                                 check=True, timeout=5).stdout.strip().decode("ascii")
            recipe = origin.WINDOWS_FLAGS if windows else origin.COMMON_FLAGS
            repeat_outputs = []
            for slot in ("repeat-a", "repeat-b"):
                build_dir = pathlib.Path(directory) / slot
                build_dir.mkdir()
                output_name = "repeat.exe" if windows else "repeat"
                rebuilt = subprocess.run([str(compiler), *recipe, str(guarded_source), "-o", output_name],
                                         cwd=build_dir, env=env, capture_output=True, timeout=30)
                self.assertEqual(rebuilt.returncode, 0, rebuilt.stderr)
                self.assertEqual(rebuilt.stderr, b"")
                self.assertEqual([x.name for x in build_dir.iterdir()], [output_name])
                with (build_dir / output_name).open("rb") as stream:
                    repeat_outputs.append(stream.read(origin.MAX_BYTES + 1))
            repeat_witness = {"platform": sys.platform, "recipe": recipe, "source_before": source_before,
                              "source_after": source_observation(), "compiler_before": compiler_before,
                              "compiler_after": compiler_observation(), "target": repeat_target, "version": repeat_version,
                              "distinct_output_slots": True}
            repeat_result = check_origin(*repeat_outputs, repeat_witness, "same_toolchain_repeat_observed")
            self.assertEqual(repeat_result["binary_sha256"], hashlib.sha256(repeat_outputs[0]).hexdigest())
            if windows:
                self.assertIs(type(repeat_result["historical_compiler_match"]), bool)
                self.assertIs(type(repeat_result["historical_import_match"]), bool)
            else:
                self.assertIsNone(repeat_result["historical_compiler_match"])
                self.assertIsNone(repeat_result["historical_import_match"])
            check_origin(repeat_outputs[0], repeat_outputs[1] + b"x", repeat_witness, "repeat_bytes_differ")
            guarded_binary = pathlib.Path(directory) / ("native-guarded.exe" if windows else "native-guarded")
            compiled = subprocess.run(
                [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                 "-pedantic", "-O2", *flags, str(guarded_source), "-o", str(guarded_binary)],
                cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            self.assertEqual(compiled.stderr, b"")
            if windows:
                self.assertLessEqual(guarded_binary.stat().st_size, 4 * 1024 * 1024)
                with guarded_binary.open("rb") as stream:
                    self.assertTrue(pe_x64_executable(stream.read(4096)))
                # Census the fixed transient executable before invoking it.
                with guarded_binary.open("rb") as stream:
                    guarded_image = stream.read(dependency.MAX_BYTES + 1)
                imports = dependency.inspect_fixture(guarded_image)
                self.assertIs(imports["static_indicators_complete_for_layout"], True)
                self.assertIs(imports["static_indicators_prove_no_egress"], False)
                indicator_receipts = [(0, imports["static_indicators"])]
                self.assertEqual(imports["decision"], "HOLD")
                self.assertEqual(imports["reason"], "ordinary_imports_observed")
                self.assertFalse(imports["actual_dependency_provenance_verified"])
                self.assertFalse(imports["actual_runtime_provenance_verified"])
                self.assertFalse(imports["native_binding_authorized"])
                self.assertIn("kernel32.dll", dict(imports["ordinary_imports"]))
                guarded_digest = hashlib.sha256(guarded_image).hexdigest()
                self.assertEqual(imports["binary_sha256"], guarded_digest)
                import_summary = ",".join(f"{name}:{count}" for name, count in imports["ordinary_imports"])
            guarded_cwd = pathlib.Path(directory) / "guarded-fixture"
            guarded_cwd.mkdir()
            guarded_file = guarded_cwd / "native-reader-fixture.bin"
            for args, code, reason in ((["--plan"], 0, "job_plan_only"), ([], 2, "job_owner_held"),
                                       (["--owner"], 2, "job_owner_held"),
                                       (["--composition-fixture", "private-path-fixture"], 2, "job_owner_held")):
                check_job(args, code, reason, executable=guarded_binary, cwd=guarded_cwd)
                self.assertEqual(list(guarded_cwd.iterdir()), [])
            # Separate bounded parent capture, independent fixed receipt parser
            # and parent-observed artifact/fixture facts. No owner execution.
            observed_sources = {name: hashlib.sha256(path.read_bytes()).hexdigest()
                                for name, path in (("guarded_reader_job_composition", guarded_source),
                                                   ("path_fixture", path_source), ("reader_fixture", reader_source),
                                                   ("job_fixture", job_source))}
            binary_bytes = guarded_binary.stat().st_size
            self.assertLessEqual(binary_bytes, evidence.MAX_BINARY_BYTES)
            pre_digest = hashlib.sha256(guarded_binary.read_bytes()).hexdigest()
            reason, stdout, stderr, exit_code, elapsed = self.capture_native_fixture(
                [str(guarded_binary), "--composition-fixture"], guarded_cwd,
                env if windows else {"LC_ALL": "C"})
            self.assertEqual(reason, "complete")
            observed = {"platform": sys.platform, "capture_complete": True, "direct_exit_code": exit_code,
                        "elapsed_ns": elapsed, "stdout_bytes": len(stdout), "stderr_bytes": len(stderr),
                        "source_sha256": observed_sources, "binary_before_sha256": pre_digest,
                        "binary_after_sha256": hashlib.sha256(guarded_binary.read_bytes()).hexdigest(),
                        "binary_bytes": binary_bytes, "fixture_count": len(list(guarded_cwd.iterdir())),
                        "fixture_bytes": 0, "fixture_links": 0, "fixture_sha256": None}
            if windows:
                self.assertEqual(list(guarded_cwd.iterdir()), [guarded_file])
                self.assertEqual(guarded_file.stat().st_nlink, 1)
                self.assertEqual(guarded_file.stat().st_size, 4096)
                with guarded_file.open("rb") as stream:
                    payload = stream.read(4097)
                self.assertEqual(payload, expected)
                self.assertEqual(observed["binary_after_sha256"], guarded_digest)
                observed.update(fixture_bytes=len(payload), fixture_links=guarded_file.stat().st_nlink,
                                fixture_sha256=hashlib.sha256(payload).hexdigest())
                # Preserve #2103's independent collision refusal and exact retained file.
                check_job(["--composition-fixture"], 2, "composition_windows_failed",
                          True, executable=guarded_binary, cwd=guarded_cwd)
                self.assertEqual(list(guarded_cwd.iterdir()), [guarded_file])
                self.assertEqual(guarded_file.stat().st_nlink, 1)
                with guarded_file.open("rb") as stream:
                    self.assertEqual(stream.read(4097), expected)
            else:
                self.assertEqual(list(guarded_cwd.iterdir()), [])

            def verdict(out=stdout, err=stderr, witness=observed, expected_reason="synthetic_observation_consistent"):
                result = evidence.verify_guarded_fixture(out, err, witness)
                self.assertEqual(result["decision"], "HOLD")
                self.assertEqual(result["reason"], expected_reason)
                self.assertIs(result["synthetic_receipt_consistent"], expected_reason == "synthetic_observation_consistent")
                for key in ("actual_runtime_provenance_verified", "actual_network_isolation_verified",
                            "physical_residency_verified", "hard_os_deadline_verified", "native_binding_authorized",
                            "census_authorized", "listing_authorized", "download_authorized"):
                    self.assertIs(result[key], False)
            verdict()
            for key, value, failure in (
                ("elapsed_ns", evidence.MAX_ELAPSED_NS + 1, "parent_capture_rejected"),
                ("capture_complete", False, "parent_capture_rejected"),
                ("direct_exit_code", False, "parent_capture_rejected"),
                ("stdout_bytes", len(stdout) + 1, "parent_capture_rejected"),
                ("source_sha256", {**observed_sources, "job_fixture": "0" * 64}, "artifact_binding_rejected"),
                ("binary_after_sha256", "0" * 64, "artifact_binding_rejected"),
                ("binary_bytes", evidence.MAX_BINARY_BYTES + 1, "artifact_binding_rejected"),
                ("fixture_count", observed["fixture_count"] + 1, "fixture_binding_rejected"),
                ("fixture_links", 2, "fixture_binding_rejected"),
                ("fixture_sha256", "0" * 64, "fixture_binding_rejected")):
                with self.subTest(witness=key):
                    verdict(witness={**observed, key: value}, expected_reason=failure)
            for mutated in (b"", b"x" * (evidence.MAX_STDOUT + 1), stdout + b"\n"):
                verdict(out=mutated, expected_reason="capture_rejected")
            verdict(err=b"x", expected_reason="capture_rejected")
            for mutated in (stdout.replace(b'"decision":"HOLD"', b'"decision":"HOLD","decision":"HOLD"'),
                            stdout.replace(b'"private_files_read":0', b'"private_files_read":false'),
                            stdout.replace(b'"listing_authorized":false', b'"listing_authorized":true'),
                            b'{"decision":"HOLD"}\n', b'{"decision":NaN}\n'):
                self.assertNotEqual(mutated, stdout)
                verdict(out=mutated, witness={**observed, "stdout_bytes": len(mutated)}, expected_reason="receipt_rejected")
            # Fixed artificial direct children demonstrate actual bounded pipe
            # retention and deadline rejection, not merely mutated metadata.
            for snippet, expected_reason, limit_out, limit_err, timeout in (
                ("import sys; sys.stdout.buffer.write(b'x'*2048); sys.stdout.flush()", "capture_rejected", 1025, 0, 5),
                ("import sys; sys.stderr.buffer.write(b'x'*2048); sys.stderr.flush()", "capture_rejected", 0, 1, 5),
                ("import time; time.sleep(30)", "deadline", 0, 0, 0.3)):
                seen, out, err, code, _ = self.capture_native_fixture(
                    [sys.executable, "-I", "-S", "-c", snippet], guarded_cwd,
                    env if windows else {"LC_ALL": "C"}, timeout=timeout)
                self.assertEqual(seen, expected_reason)
                self.assertEqual((len(out), len(err)), (limit_out, limit_err))
                self.assertIsNotNone(code)
            self.assertEqual(len(list(guarded_cwd.iterdir())), observed["fixture_count"])
            # Independently construct a mixed (observed, missing, uncovered)
            # raw scanner report, not a pre-projected status or native receipt.
            import base64
            from test_inventory_status_handoff import HandoffTest, NOW
            from scripts.inventory_status_handoff import consume_status
            report = dict(schema_version="2.1", scan_mode="read-only",
                          generated_at_utc="2026-12-21T07:00:00.1234567Z",
                          inventory_status="complete", discovery_complete=True,
                          hash_enabled=False, error_count=0, root_count=3, file_count=1,
                          roots=[dict(root_id=letter * 64, status="complete", error_count=0,
                                      file_count=count) for letter, count in (("d", 0), ("a", 1), ("b", 0))],
                          files=[dict(root_id="a" * 64, relative_path=r"synthetic-fixture\item-0.zip",
                                      size_bytes=10)])
            report_bytes = json.dumps(report, separators=(",", ":"), ensure_ascii=True).encode("ascii")
            oracle = HandoffTest()
            receipts = []
            variant_imports = []
            for variant, prefix, digest in (
                (1, b"", "e02a8396e4053adfc8e8b7651f673f411696e65113f808bb24cce07a66d85fdc"),
                (2, bytes((239, 187, 191)), "1f417cea554762ecda4917c1381fb6dc94bc853b87e64f3f6e8ee34fb4c085c6"),
            ):
                expected_report = (prefix + report_bytes).ljust(4096, b" ")
                self.assertEqual(len(expected_report), 4096)
                self.assertEqual(hashlib.sha256(expected_report).hexdigest(), digest)
                # Same source, same guarded reader and Job, fixed build-time
                # fixture selection. No report path or argument is added.
                fixture_binary = pathlib.Path(directory) / (
                    f"native-inventory-{variant}.exe" if windows else f"native-inventory-{variant}")
                built = subprocess.run(
                    [str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
                     *flags, f"-DSKOGSSIKT_INVENTORY_JSON_FIXTURE={variant}",
                     str(guarded_source), "-o", str(fixture_binary)],
                    cwd=directory, env=env, capture_output=True, timeout=30)
                self.assertEqual(built.returncode, 0, built.stderr)
                if windows:
                    with fixture_binary.open("rb") as stream:
                        variant_image = stream.read(dependency.MAX_BYTES + 1)
                    variant_census = dependency.inspect_fixture(variant_image)
                    self.assertIs(variant_census["static_indicators_complete_for_layout"], True)
                    self.assertIs(variant_census["static_indicators_prove_no_egress"], False)
                    indicator_receipts.append((variant, variant_census["static_indicators"]))
                    self.assertEqual(variant_census["decision"], "HOLD")
                    self.assertEqual(variant_census["reason"], "ordinary_imports_observed")
                    self.assertFalse(variant_census["actual_dependency_provenance_verified"])
                    self.assertFalse(variant_census["actual_runtime_provenance_verified"])
                    self.assertFalse(variant_census["native_binding_authorized"])
                    self.assertIn("kernel32.dll", dict(variant_census["ordinary_imports"]))
                    summary = ",".join(f"{name}:{count}" for name, count in variant_census["ordinary_imports"])
                    variant_imports.append((variant, variant_census["binary_sha256"], summary))
                variant_cwd = pathlib.Path(directory) / f"inventory-fixture-{variant}"
                variant_cwd.mkdir()
                owned_report = variant_cwd / "native-reader-fixture.bin"
                for arguments, code, reason in ((["--plan"], 0, "job_plan_only"),
                    (["--owner"], 2, "job_owner_held"),
                    (["--composition-fixture", "external-report"], 2, "job_owner_held")):
                    check_job(arguments, code, reason, executable=fixture_binary, cwd=variant_cwd)
                    self.assertEqual(list(variant_cwd.iterdir()), [])
                self.assertEqual(built.stderr, b"")
                self.assertLessEqual(fixture_binary.stat().st_size, evidence.MAX_BINARY_BYTES)
                if windows:
                    with fixture_binary.open("rb") as stream:
                        self.assertTrue(pe_x64_executable(stream.read(4096)))
                binary_pin = hashlib.sha256(fixture_binary.read_bytes()).hexdigest()
                if windows:
                    self.assertEqual(variant_census["binary_sha256"], binary_pin)
                binary_size = fixture_binary.stat().st_size
                capture, native_out, native_err, native_exit, native_elapsed = self.capture_native_fixture(
                    [str(fixture_binary), "--composition-fixture"], variant_cwd,
                    env if windows else {"LC_ALL": "C"})
                self.assertEqual(capture, "complete")
                witness = {"platform": sys.platform, "capture_complete": True,
                           "direct_exit_code": native_exit, "elapsed_ns": native_elapsed,
                           "stdout_bytes": len(native_out), "stderr_bytes": len(native_err),
                           "source_sha256": observed_sources, "binary_before_sha256": binary_pin,
                           "binary_after_sha256": hashlib.sha256(fixture_binary.read_bytes()).hexdigest(),
                           "binary_bytes": binary_size, "fixture_count": len(list(variant_cwd.iterdir())),
                           "fixture_bytes": 0, "fixture_links": 0, "fixture_sha256": None}
                kind = "inventory_utf8" if variant == 1 else "inventory_bom"
                if windows:
                    self.assertEqual(list(variant_cwd.iterdir()), [owned_report])
                    self.assertEqual(owned_report.stat().st_nlink, 1)
                    self.assertEqual(owned_report.stat().st_size, 4096)
                    # Native ReadFile has checked the exact fixed bytes. The
                    # independent parent witnesses the same owned fixture after
                    # Job cleanup; no raw buffer or arbitrary input is exported.
                    with owned_report.open("rb") as stream:
                        actual = stream.read(4097)
                    self.assertEqual(actual, expected_report)
                    self.assertEqual(hashlib.sha256(actual).hexdigest(), digest)
                    witness.update(fixture_bytes=len(actual), fixture_links=owned_report.stat().st_nlink,
                                   fixture_sha256=hashlib.sha256(actual).hexdigest())
                else:
                    self.assertEqual(list(variant_cwd.iterdir()), [])
                bound = evidence.verify_guarded_fixture(native_out, native_err, witness, fixture_kind=kind)
                self.assertEqual(bound["decision"], "HOLD")
                self.assertEqual(bound["reason"], "synthetic_observation_consistent")
                self.assertIs(bound["synthetic_receipt_consistent"], True)
                for key in ("actual_runtime_provenance_verified", "actual_network_isolation_verified",
                            "physical_residency_verified", "hard_os_deadline_verified", "native_binding_authorized",
                            "census_authorized", "listing_authorized", "download_authorized"):
                    self.assertIs(bound[key], False)
                for bad_kind in ("external-report", None):
                    denied = evidence.verify_guarded_fixture(native_out, native_err, witness, fixture_kind=bad_kind)
                    self.assertEqual(denied["reason"], "fixture_binding_rejected")
                    self.assertIs(denied["synthetic_receipt_consistent"], False)
                if not windows:
                    continue
                for other in ("pattern", "inventory_bom" if variant == 1 else "inventory_utf8"):
                    denied = evidence.verify_guarded_fixture(native_out, native_err, witness, fixture_kind=other)
                    self.assertEqual(denied["reason"], "fixture_binding_rejected")
                    self.assertIs(denied["synthetic_receipt_consistent"], False)
                check_job(["--composition-fixture"], 2, "composition_windows_failed",
                          True, executable=fixture_binary, cwd=variant_cwd)
                self.assertEqual(list(variant_cwd.iterdir()), [owned_report])
                self.assertEqual(owned_report.stat().st_nlink, 1)
                with owned_report.open("rb") as stream:
                    self.assertEqual(stream.read(4097), actual)
                self.assertEqual(hashlib.sha256(fixture_binary.read_bytes()).hexdigest(), binary_pin)
                shell = system / "System32/WindowsPowerShell/v1.0/powershell.exe"
                script = root / "scripts/test_inventory_owner_status_fixture.ps1"
                replay = subprocess.run([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive",
                                         "-File", str(script), "-EmitNativeSyntheticReceipt"],
                                        input=base64.b64encode(actual), capture_output=True,
                                        timeout=45, check=True)
                self.assertEqual(replay.stderr, b"")
                self.assertLessEqual(len(replay.stdout), 12288)
                receipt = json.loads(replay.stdout)
                self.assertEqual(set(receipt), {"decision", "byte_count", "sha256", "base64"})
                self.assertEqual(receipt["decision"], "candidate")
                raw = base64.b64decode(receipt["base64"], validate=True)
                self.assertTrue(0 < len(raw) <= 8192)
                self.assertEqual(receipt["byte_count"], len(raw))
                self.assertEqual(receipt["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(receipt["base64"], base64.b64encode(raw).decode("ascii"))
                for marker in (b"synthetic-fixture", b".zip", b"root_id", b"relative_path"):
                    self.assertNotIn(marker, raw)
                expected_status = oracle.matrix_document((2, 1, 0))
                self.assertEqual(json.loads(raw), expected_status)
                self.assertEqual(consume_status(raw, NOW)["datasets"], expected_status["datasets"])
                oracle.assert_boden_triage_matrix(raw, (2, 1, 0))
                oracle.hold(consume_status(raw, "2026-12-22T19:00:00.1234568Z"),
                            "handoff_stale_report")
                receipts.append(receipt)
                owned_report.unlink()
                self.assertEqual(list(variant_cwd.iterdir()), [])
            if windows:
                self.assertEqual(len(receipts), 2)
                self.assertEqual(receipts[0], receipts[1])
                self.assertEqual([row[0] for row in variant_imports], [1, 2])
            else:
                self.assertEqual(receipts, [])
        # Emit after unittest's identity lines and only after temporary cleanup.
        if windows:
            atexit.register(print, build_receipt)
            self.assertEqual([variant for variant, _ in indicator_receipts], [0, 1, 2])
            for variant, counts in indicator_receipts:
                self.assertEqual(set(counts), {"network_module_count", "network_named_thunk_count",
                                              "dynamic_loader_thunk_count", "ordinal_thunk_count",
                                              "api_set_module_count"})
                self.assertTrue(all(type(n) is int and 0 <= n <= dependency.MAX_THUNKS
                                    for n in counts.values()))
                atexit.register(print, "Native Windows static egress indicators: variant=" + str(variant) +
                                " " + " ".join(f"{key}={value}" for key, value in sorted(counts.items())) +
                                " no_egress_proof=false isolation=held")
            atexit.register(print, "Native Windows repeat-build witness: same_toolchain_bytes_equal=true "
                            "timestamp_zero=true compiler_reference_match=" + str(repeat_result["historical_compiler_match"]).lower() +
                            " import_reference_match=" + str(repeat_result["historical_import_match"]).lower() +
                            " repeat_sha256=" + repeat_result["binary_sha256"] +
                            " actual_provenance=held isolation=held")
            atexit.register(print, "Native Windows static dependency census: ordinary_imports=" + import_summary +
                            " fixture_sha256=" + guarded_digest +
                            " dependency_provenance=held runtime_provenance=held isolation=held")
            for variant, digest, summary in variant_imports:
                atexit.register(print, f"Native Windows static dependency census: inventory_variant={variant} "
                                "ordinary_imports=" + summary + " fixture_sha256=" + digest +
                                " dependency_provenance=held runtime_provenance=held isolation=held")
            atexit.register(print, "Native inventory JSON seam: two_4096_byte_reports=true "
                            "plain_bom_receipt_parity=true strict_scanner_refusal=true "
                            "independent_digest_and_boden_oracle=true bounded_native_evidence=true "
                            "cleanup=true owner_binding=held")
            atexit.register(print, "Native Windows independent parent receipt: strict_binding=true "
                            "bounded_retained_stdout=1025 bounded_retained_stderr=1 overflow_refused=true "
                            "direct_deadline_refused=true fixture_binding=true cleanup=true "
                            "hard_os_deadline=held provenance=held isolation=held")
            atexit.register(print, "Native Windows guarded reader/job composition: ancestor_handles_held=true "
                            "same_handle_metadata=true metadata_before_content=true wrong_id_refused=true "
                            "hardlink_both_names_refused=true short_size_refused=true collision_refused=true "
                            "bounded_read=4096 second_job_refused=true jobs_empty=true handles_closed=true "
                            "cleanup=true fixture_sha256=" + guarded_digest +
                            " hard_os_deadline=held physical_residency=held provenance=held")
            atexit.register(print, "Native Windows path fixture: ancestor_metadata=true "
                            "identity_reopen=true hardlink_rejected=true fixed_empty_files=true "
                            "fixture_bytes_read=0 cleanup=true fixture_sha256=" + path_digest +
                            " physical_residency=held provenance=held")
            atexit.register(print, "Native Windows reader fixture: identity_reject_before_read=true "
                            "bounded_read=4096 create_new_collision_rejected=true cleanup=true "
                            "fixture_sha256=" + reader_digest + " provenance=held")
            atexit.register(print, "Native Windows job fixture: ready_success=true ready_nonzero=true "
                            "ready_stall_killed=true confirmed_empty_jobs=true handles_closed=true "
                            "fixture_sha256=" + job_digest + " hard_os_deadline=held provenance=held")
            atexit.register(print, "Native Windows reader/job composition: read_job_exit_zero=true "
                            "second_job_refused=true fixed_fixture_bytes=4096 jobs_empty=true "
                            "handles_closed=true cleanup=true fixture_sha256=" + composition_digest +
                            " hard_os_deadline=held provenance=held")

    def exercise_windows_wire_external_deadline(self):
        import multiprocessing as mp
        import time
        from scripts import sentinel_reference_laser_ftps_supervisor_rehearsal as supervisor
        ctx = mp.get_context("spawn")
        marker = ctx.RawValue("I", 0)
        child = ctx.Process(target=_stall_fixed_windows_wire_fixture, args=(marker,), daemon=True)
        started = False
        startup_deadline = time.monotonic() + 8.0
        try:
            child.start()
            started = True
            while marker.value != 1 and child.exitcode is None and time.monotonic() < startup_deadline:
                child.join(min(0.01, max(0, startup_deadline - time.monotonic())))
            self.assertEqual(marker.value, 1, "must stall after synthetic context allocation")
            # Independently bounded phase deadline, not tied to child clock.
            child.join(0.1)
            self.assertIsNone(child.exitcode, "worker should still be stalled at deadline")
        finally:
            if started or child.pid is not None:
                self.assertTrue(supervisor._stop(child), "bounded terminate/kill must confirm exit")
                self.assertIsNotNone(child.exitcode)
            child.close()
        # A terminated process is not proof of graceful native context release.
        with self.assertRaises(ValueError):
            child.is_alive()

    def check(self, reason, review=None, evidence=None, candidate=None, consistent=False):
        result = gate.rehearse_documentary_binding(
            self.review if review is None else review,
            self.evidence if evidence is None else evidence,
            self.candidate if candidate is None else candidate)
        self.assertEqual(result["reason"], reason)
        self.assertIs(result["synthetic_documentary_binding_consistent"], consistent)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["network_requests"], 0)
        for key in ("actual_provider_mode_verified", "actual_provider_port_verified",
                    "actual_account_scope_verified", "actual_package_rights_verified",
                    "credentials_accessed", "listing_authorized", "download_authorized"):
            self.assertIs(result[key], False)

    def test_documentary_status_keeps_unknowns(self):
        result = gate.documentary_status()
        self.assertEqual(result["documented_host"], "ftpsks.skogsstyrelsen.se")
        self.assertIs(result["newer_tree_height_documented_as_open"], True)
        self.assertIs(result["legacy_nh_separate_access"], True)
        for key in ("documented_mode", "documented_port", "exact_initial_directory_scope", "exact_package_terms"):
            self.assertIsNone(result[key])
        self.assertFalse(result["listing_authorized"])
        held = gate.connection_policy_status()
        self.assertEqual(held["reason"], "provider_connection_policy_held")
        self.assertFalse(held["actual_connection_authorized"])
        self.assertFalse(held["actual_trust_store_verified"])
        census = gate.windows_census_status()
        self.assertEqual(census["reason"], "provider_windows_census_held")
        self.assertIs(census["census_authorized"], False)
        bootstrap = gate.windows_bootstrap_status()
        self.assertEqual(bootstrap["reason"], "provider_windows_bootstrap_held")
        self.assertIs(bootstrap["bootstrap_authorized"], False)
        self.assertIs(bootstrap["synthetic_windows_bootstrap_consistent"], False)

    def exercise_linux_namespace_fixture(self):
        import atexit
        from scripts import sentinel_reference_laser_linux_namespace_fixture as ns
        path = pathlib.Path(ns.__file__)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "c609e1f3e77dff03912d2ed39e0aeff48ad5aa23354df4e3408067647ccceb19")
        def check(receipt, reason, observed):
            self.assertEqual(receipt["decision"], "HOLD")
            self.assertEqual(receipt["reason"], reason)
            self.assertIs(receipt["synthetic_linux_namespace_observed"], observed)
            self.assertIs(receipt["synthetic_two_process_deadline_cleanup_observed"], observed)
            for key in ("actual_network_isolation_verified", "hard_os_deadline_verified",
                        "actual_runtime_provenance_verified", "native_binding_authorized",
                        "census_authorized", "listing_authorized", "download_authorized"):
                self.assertIs(receipt[key], False)
        # Exact denial, unknown ordinary launcher refusal and actual errors
        # are distinct. A refusal must never dispatch the real fixture.
        with patch.object(ns.sys, "platform", "win32"), patch.object(ns.subprocess, "Popen") as launch:
            check(ns.rehearse(), "namespace_facility_unavailable", False)
            launch.assert_not_called()
        if sys.platform == "linux" and hasattr(ns.os, "pidfd_open"):
            for code, stdout, stderr, reason in (
                    (1, b"", b"unshare: unshare failed: Operation not permitted\n", "namespace_facility_denied"),
                    (1, b"", b"unshare: write failed /proc/self/uid_map: Operation not permitted\n",
                     "namespace_facility_probe_unconfirmed"),
                    (1, b"", b"unknown launcher diagnostic\n", "namespace_facility_probe_unconfirmed"),
                    (1, b"", b"", "namespace_facility_probe_unconfirmed"),
                    (1, b"unexpected", b"failure", None),
                    (1, b"", b"x" * 4097, None),
                    (2, b"", b"failure", None),
                    (-9, b"", b"", None),
                    (0, b"", b"unexpected output", None)):
                with self.subTest(namespace_probe_code=code, reason=reason), \
                        patch.object(ns.pathlib.Path, "is_file", return_value=True), \
                        patch.object(ns.subprocess, "run", return_value=subprocess.CompletedProcess(
                            [], code, stdout, stderr)) as probe, \
                        patch.object(ns.subprocess, "Popen") as launch:
                    if reason is None:
                        with self.assertRaises(AssertionError):
                            ns.rehearse()
                    else:
                        check(ns.rehearse(), reason, False)
                    probe.assert_called_once()
                    launch.assert_not_called()
        if sys.platform == "linux":
            # Real fixed fixture with no socket, provider, or owner operations.
            receipt = ns.rehearse()
            observed = receipt["reason"] == "namespace_deadline_cleanup_observed"
            self.assertIn(receipt["reason"], ("namespace_deadline_cleanup_observed",
                                               "namespace_facility_denied", "namespace_facility_unavailable",
                                               "namespace_facility_probe_unconfirmed"))
            check(receipt, receipt["reason"], observed)
            atexit.register(print, "Linux synthetic namespace witness: " + receipt["reason"] +
                            " actual_windows_isolation=held hard_os_deadline=held")

    def exercise_windows_appcontainer_fixture(self):
        import atexit
        import json
        import os
        import tempfile
        root = pathlib.Path(__file__).resolve().parents[1]
        source = root / "scripts/sentinel_reference_laser_windows_appcontainer_fixture.c"
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         "6ec057f8794fde1f6972da14f0bfa74c1e745f1b11a4ffc987a2cd0527275f84")
        # Pure environment-contract tests on Linux and Windows, with no profile
        # reads and no real runner environment access in the artificial cases.
        fake_base = {"PATH": r"C:\fixture", "SystemRoot": r"C:\Windows",
                     "WINDIR": r"C:\Windows", "TEMP": r"C:\fixture",
                     "TMP": r"C:\fixture", "LC_ALL": "C"}
        fake_runner = {"GITHUB_ACTIONS": "true", "RUNNER_OS": "Windows",
                       "RUNNER_ENVIRONMENT": "github-hosted",
                       "LOCALAPPDATA": r"C:\Users\Fixture\AppData\Local",
                       "GITHUB_TOKEN": "synthetic_do_not_forward",
                       "USERPROFILE": r"C:\Users\Fixture", "APPDATA": r"C:\fixture",
                       "PATH": r"C:\untrusted", "TEMP": r"C:\untrusted"}
        before = dict(fake_base)
        self.assertEqual(_hosted_appcontainer_parent_env(fake_base, fake_runner),
                         {**fake_base, "GITHUB_ACTIONS": "true", "RUNNER_OS": "Windows",
                          "RUNNER_ENVIRONMENT": "github-hosted",
                          "LOCALAPPDATA": fake_runner["LOCALAPPDATA"]})
        self.assertEqual(fake_base, before)
        for value in (None, "", "relative", r"C:relative", r"\\host\share",
                      r"\\?\C:\fixture", r"C:\fixture\..\Local",
                      r"C:\fixture\.\Local", "C:/fixture", r"C:\fixture" + chr(92),
                      r"C:\%USERPROFILE%", "C:\\bad\x00name", "C:\\bad\nname",
                      "C:\\" + "x" * 510, r"C:\fixture.\Local"):
            with self.subTest(localappdata_rejection=repr(value)[:48]):
                self.assertIsNone(_hosted_appcontainer_parent_env(
                    fake_base, {**fake_runner, "LOCALAPPDATA": value}))
        for key in ("GITHUB_ACTIONS", "RUNNER_OS", "RUNNER_ENVIRONMENT"):
            self.assertIsNone(_hosted_appcontainer_parent_env(fake_base, {**fake_runner, key: "unknown"}))
        self.assertIsNone(_hosted_appcontainer_parent_env({**fake_base, "SECRET": "synthetic"}, fake_runner))
        windows = sys.platform == "win32"
        if not windows and sys.platform != "linux":
            return
        if windows and (os.environ.get("GITHUB_ACTIONS"), os.environ.get("RUNNER_OS"),
                        os.environ.get("RUNNER_ENVIRONMENT")) != ("true", "Windows", "github-hosted"):
            return  # never dispatch on an owner or unconfirmed runner
        compiler = pathlib.Path(r"C:\mingw64\bin\gcc.exe" if windows else "/usr/bin/gcc")
        self.assertTrue(compiler.is_file())
        with tempfile.TemporaryDirectory() as directory:
            binary = pathlib.Path(directory) / ("appcontainer-fixture.exe" if windows else "appcontainer-fixture")
            env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
            libs = []
            if windows:
                system = pathlib.Path(os.environ["SystemRoot"])
                env = {"PATH": str(compiler.parent) + ";" + str(system / "System32"),
                       "SystemRoot": str(system), "WINDIR": str(system),
                       "TEMP": directory, "TMP": directory, "LC_ALL": "C"}
                libs = ["-static", "-luserenv", "-ladvapi32", "-lole32", "-lws2_32"]
            built = subprocess.run([str(compiler), "-std=c17", "-Wall", "-Wextra", "-Werror",
                                    "-pedantic", "-O2", str(source), "-o", str(binary), *libs],
                                   cwd=directory, env=env, capture_output=True, timeout=30)
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertLessEqual(binary.stat().st_size, 4 * 1024 * 1024)
            def receipt(args, child_env, expected_code):
                status, out, err, code, _ = self.capture_native_fixture(
                    [str(binary), *args], directory, child_env, timeout=30)
                self.assertEqual((status, err, code), ("complete", b"", expected_code), out)
                data = json.loads(out)
                self.assertEqual(data["decision"], "HOLD")
                self.assertIs(type(data["status"]), int)
                self.assertTrue(0 <= data["status"] <= 0xFFFFFFFF)
                stages = {"plan_only": ("none",), "owner_held": ("none",),
                          "environment_fixture_verified": ("environment_layout",),
                          "port_fixture_verified": ("port_layout",),
                          "loopback_result_fixture_verified": ("loopback_result_layout",),
                          "profile_unconfirmed": ("profile_create",),
                          "profile_environment_unconfirmed": ("profile_sid_text", "profile_folder"),
                          "profile_environment_rejected": ("profile_environment_layout",),
                          "attribute_unconfirmed": ("attribute_update",),
                          "launch_unconfirmed": ("process_create",),
                          "job_unconfirmed": ("job_assign", "job_membership"),
                          "token_query_unconfirmed": ("token_open", "token_container",
                                                      "token_identity", "token_capabilities"),
                          "token_contract_rejected": ("token_container", "token_identity",
                                                      "token_capabilities"),
                          "suspended_zero_capability_token_observed": ("observed",),
                          "execution_resume_unconfirmed": ("execution_resume",),
                          "execution_deadline_unconfirmed": ("execution_wait",),
                          "execution_contract_rejected": ("execution_exit_code",),
                          "bounded_zero_capability_child_exit_observed": ("execution_observed",),
                          "loopback_permission_denied_observed": ("loopback_result",),
                          "loopback_connection_observed": ("loopback_result",),
                          "loopback_probe_unconfirmed": ("connect_immediate", "winsock_startup",
                              "winsock_version", "socket_create", "socket_nonblocking",
                              "connect_wait_timeout", "connect_wait_error", "connect_error_query",
                              "connect_readiness", "connect_refused", "connect_timed_out", "connect_deferred",
                              "socket_access_denied", "socket_network_down", "socket_protocol_unsupported",
                              "socket_resource_unavailable", "socket_not_initialized",
                              "socket_operation_in_progress", "socket_invalid_argument",
                              "socket_provider_unavailable")}
                self.assertIn(data["reason"], stages)
                self.assertIn(data["stage"], stages[data["reason"]])
                self.assertEqual(data["status"] != 0, data["reason"].endswith("_unconfirmed"))
                if data["reason"] == "loopback_probe_unconfirmed":
                    expected_codes = {"connect_immediate": 66, "winsock_startup": 68,
                        "winsock_version": 69, "socket_create": 70, "socket_nonblocking": 71,
                        "connect_wait_timeout": 72, "connect_wait_error": 73,
                        "connect_error_query": 74, "connect_readiness": 75, "connect_refused": 76,
                        "connect_timed_out": 77, "connect_deferred": 78, "socket_access_denied": 79,
                        "socket_network_down": 80, "socket_protocol_unsupported": 81,
                        "socket_resource_unavailable": 82, "socket_not_initialized": 83,
                        "socket_operation_in_progress": 84, "socket_invalid_argument": 85,
                        "socket_provider_unavailable": 86}
                    self.assertEqual(data["status"], expected_codes[data["stage"]])
                executed = data["reason"] == "bounded_zero_capability_child_exit_observed"
                self.assertIs(data["synthetic_suspended_zero_capability_token_observed"],
                              executed or data["reason"] == "suspended_zero_capability_token_observed")
                self.assertIs(data["synthetic_bounded_child_exit_observed"], executed)
                denied = data["reason"] == "loopback_permission_denied_observed"
                self.assertIs(data["synthetic_loopback_permission_denied_observed"], denied)
                loopback_result = data["reason"] in ("loopback_permission_denied_observed",
                                                     "loopback_connection_observed", "loopback_probe_unconfirmed")
                resumed = executed or loopback_result or data["reason"] in (
                    "execution_deadline_unconfirmed", "execution_contract_rejected")
                self.assertIs(data["child_resumed"], resumed)
                if resumed:
                    self.assertIn(args[0], ("--execute-fixture", "--loopback-fixture"))
                if loopback_result:
                    self.assertEqual(args[0], "--loopback-fixture")
                for key in ("actual_network_isolation_verified", "hard_os_deadline_verified",
                            "native_binding_authorized", "census_authorized", "listing_authorized",
                            "download_authorized"):
                    self.assertIs(data[key], False)
                return data
            self.assertEqual(receipt(["--plan"], env, 0)["reason"], "plan_only")
            self.assertEqual(receipt(["--environment-fixture"], env, 0)["reason"],
                             "environment_fixture_verified")
            self.assertEqual(receipt(["--port-fixture"], env, 0)["reason"], "port_fixture_verified")
            self.assertEqual(receipt(["--loopback-result-fixture"], env, 0)["reason"],
                             "loopback_result_fixture_verified")
            inert = self.capture_native_fixture([str(binary), "--contained-child"], directory, env, timeout=5)
            self.assertEqual(inert[:4], ("complete", b"", b"", 61))
            for args in ([], ["--owner"], ["--fixture"], ["--fixture", "unexpected"],
                         ["--environment-fixture", "unexpected"], ["--loopback-result-fixture", "unexpected"], ["--execute-fixture"],
                         ["--execute-fixture", "unexpected"], ["--contained-child", "unexpected"],
                         ["--loopback-fixture", "12345"], ["--loopback-fixture", "65536"],
                         ["--loopback-fixture", "127.0.0.1"], ["--loopback-fixture"],
                         ["--loopback-child", "0"], ["--loopback-child", "not-a-port"]):
                self.assertEqual(receipt(args, env, 2)["reason"], "owner_held")
            if windows:
                hosted_env = _hosted_appcontainer_parent_env(env, os.environ)
                if hosted_env is None:
                    atexit.register(print, "Native Windows AppContainer parent environment: "
                                    "localappdata_unconfirmed fixture_dispatched=false actual_isolation=held")
                    return
                self.assertEqual(set(hosted_env) - set(env),
                                 {"GITHUB_ACTIONS", "RUNNER_OS", "RUNNER_ENVIRONMENT", "LOCALAPPDATA"})
                self.assertTrue(all(hosted_env[k] == v for k, v in env.items()))
                atexit.register(print, "Native Windows AppContainer parent environment: "
                                "localappdata_only_extension=true child_environment=owned_profile_localappdata_only")
                result = receipt(["--fixture"], hosted_env, 0)
                self.assertIn(result["reason"], ("suspended_zero_capability_token_observed",
                    "profile_unconfirmed", "profile_environment_unconfirmed", "profile_environment_rejected",
                    "attribute_unconfirmed", "launch_unconfirmed", "job_unconfirmed",
                    "token_query_unconfirmed", "token_contract_rejected"))
                atexit.register(print, "Native Windows AppContainer suspended witness: " + result["reason"] +
                                " stage=" + result["stage"] + " status=" + str(result["status"]) +
                                " child_resumed=false actual_isolation=held hard_os_deadline=held")
                if result["reason"] == "suspended_zero_capability_token_observed":
                    # Separate invocation and new profile; the executable's
                    # own fixed exit child gets a fresh token check before resume.
                    digest = hashlib.sha256(binary.read_bytes()).digest()
                    executed = receipt(["--execute-fixture"], hosted_env, 0)
                    self.assertIn(executed["reason"], ("bounded_zero_capability_child_exit_observed",
                        "profile_unconfirmed", "profile_environment_unconfirmed", "profile_environment_rejected",
                        "attribute_unconfirmed", "launch_unconfirmed", "job_unconfirmed",
                        "token_query_unconfirmed", "token_contract_rejected", "execution_resume_unconfirmed",
                        "execution_deadline_unconfirmed", "execution_contract_rejected"))
                    self.assertEqual(hashlib.sha256(binary.read_bytes()).digest(), digest)
                    atexit.register(print, "Native Windows AppContainer bounded exit witness: " +
                                    executed["reason"] + " stage=" + executed["stage"] +
                                    " status=" + str(executed["status"]) +
                                    " child_resumed=" + str(executed["child_resumed"]).lower() +
                                    " actual_isolation=held hard_os_deadline=held")
                    if executed["reason"] == "bounded_zero_capability_child_exit_observed":
                        # Independent Python listener, literal IPv4 loopback, no
                        # application bytes. Verify reachability before AND after.
                        import socket
                        with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as listener:
                            listener.settimeout(1.0)
                            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                            listener.bind(("127.0.0.1", 0))
                            listener.listen(2)
                            address, port = listener.getsockname()
                            self.assertEqual(address, "127.0.0.1")
                            self.assertTrue(1 <= port <= 65535)
                            def control():
                                with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as peer:
                                    peer.settimeout(1.0)
                                    peer.connect(("127.0.0.1", port))
                                    incoming, origin = listener.accept()
                                    with incoming:
                                        self.assertEqual(origin, peer.getsockname())
                            control()
                            probe = receipt(["--loopback-fixture", str(port)], hosted_env, 0)
                            self.assertIn(probe["reason"], ("loopback_permission_denied_observed",
                                "loopback_connection_observed", "loopback_probe_unconfirmed",
                                "profile_unconfirmed", "profile_environment_unconfirmed", "profile_environment_rejected",
                                "attribute_unconfirmed", "launch_unconfirmed", "job_unconfirmed",
                                "token_query_unconfirmed", "token_contract_rejected", "execution_resume_unconfirmed",
                                "execution_deadline_unconfirmed"))
                            try:
                                incoming, origin = listener.accept()
                            except TimeoutError:
                                accepted = False
                            else:
                                with incoming:
                                    self.assertEqual(origin[0], "127.0.0.1")
                                    accepted = True
                            if probe["reason"] == "loopback_permission_denied_observed":
                                self.assertFalse(accepted, "contradictory independent listener observation")
                            if probe["reason"] == "loopback_connection_observed":
                                self.assertTrue(accepted, "child connection not independently confirmed")
                            if probe["reason"] == "loopback_probe_unconfirmed" and (
                                    probe["stage"].startswith("socket_") or
                                    probe["stage"] in ("winsock_startup", "winsock_version")):
                                self.assertFalse(accepted, "connection observed before connect stage")
                            control()
                        self.assertEqual(hashlib.sha256(binary.read_bytes()).digest(), digest)
                        atexit.register(print, "Native Windows AppContainer IPv4 loopback witness: " +
                                        probe["reason"] + " stage=" + probe["stage"] +
                                        " status=" + str(probe["status"]) +
                                        " listener_prepost_verified=true accepted=" + str(accepted).lower() +
                                        " actual_isolation=held hard_os_deadline=held")
                    else:
                        atexit.register(print, "Native Windows AppContainer IPv4 loopback witness: "
                                        "prerequisite_unconfirmed actual_isolation=held")
                else:
                    atexit.register(print, "Native Windows AppContainer bounded exit witness: "
                                    "prerequisite_unconfirmed child_resumed=false actual_isolation=held")

    def exercise_disposable_review_contract(self):
        from scripts import sentinel_reference_laser_disposable_review_contract as review
        script = pathlib.Path(__file__).resolve().parents[1] / "scripts/sentinel_reference_laser_disposable_review_contract.py"
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "c30c2acc8a1efc3fcc7f0a43fd311021c7de333597cf66745268416d1cb3b94c")
        good = [dict(review.PLAN), review.FIXTURE_MANIFEST, review.FIXTURE_PACKAGE,
                review.FIXTURE_ARTIFACT, dict(review.REFERENCE), dict(review.EXECUTION),
                {**review.OBSERVER, "ready_ms": 100, "deadline_action_ms": 200,
                 "tree_empty_ms": 300, "disposed_ms": 400}]
        def check(args, reason, consistent=False):
            result = review.rehearse_review(*args)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["decision"], "HOLD")
            self.assertIs(result["synthetic_review_packet_consistent"], consistent)
            self.assertEqual(set(result), {"decision", "reason", "synthetic_review_packet_consistent",
                "actual_independent_reference_verified", "actual_runtime_provenance_verified",
                "actual_network_isolation_verified", "hard_os_deadline_verified",
                "disposable_execution_authorized", "private_windows_check_authorized",
                "native_binding_authorized", "certificate_check_authorized",
                "listing_authorized", "download_authorized"})
            for key in set(result) - {"decision", "reason", "synthetic_review_packet_consistent"}:
                self.assertIs(result[key], False)
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "subprocess.Popen", "builtins.open")]
            check(good, "synthetic_review_packet_complete", True)
            for index, reason in ((0, "fixture_plan_rejected"), (4, "fixture_reference_rejected"),
                                  (5, "fixture_execution_rejected"), (6, "fixture_observer_rejected")):
                for key in good[index]:
                    changed = copy.deepcopy(good)
                    del changed[index][key]
                    check(changed, reason)
                    if key.endswith("_ms"):
                        continue
                    changed = copy.deepcopy(good)
                    v = good[index][key]
                    changed[index][key] = not v if type(v) is bool else (True if type(v) is int else "unknown")
                    check(changed, reason)
                changed = copy.deepcopy(good)
                changed[index]["extra_authority"] = True
                check(changed, reason)
            for index in (1, 2, 3):
                for invalid in (b"", b"x" * 4097, b"wrong", bytearray(good[index])):
                    changed = copy.deepcopy(good)
                    changed[index] = invalid
                    check(changed, "fixture_bytes_rejected")
            for key, value in (("ready_ms", True), ("ready_ms", -1), ("deadline_action_ms", 100),
                               ("deadline_action_ms", 1101), ("tree_empty_ms", 200),
                               ("disposed_ms", 299), ("disposed_ms", 10001)):
                changed = copy.deepcopy(good)
                changed[6][key] = value
                check(changed, "fixture_observer_time_rejected")
            # Executor self-attestation cannot substitute for the observer role,
            # and a complete but mismatched run cannot be composed.
            for key, value in (("role", good[5]["role"]), ("run_id", "fixture_other_run")):
                changed = copy.deepcopy(good)
                changed[6][key] = value
                check(changed, "fixture_observer_rejected")
            for guard in guards:
                guard.assert_not_called()
        run = subprocess.run([sys.executable, "-I", "-S", str(script), "--owner"], capture_output=True, timeout=5)
        self.assertEqual((run.returncode, run.stdout.strip(), run.stderr),
                         (2, b'{"decision":"HOLD","reason":"inert_disposable_review_contract"}', b""))

    def exercise_windows_chain_policy_contract(self):
        from scripts import sentinel_reference_laser_windows_chain_policy_contract as chain
        script = pathlib.Path(__file__).resolve().parents[1] / "scripts/sentinel_reference_laser_windows_chain_policy_contract.py"
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "afe64f574705b49ffbbd367f78867a62de66c5cb9b2c161ff5a6173c1b8a726b")
        plan, leaf, observation = dict(chain.PLAN), chain.LEAF, dict(chain.OBSERVATION)
        def check(p, data, o, reason, consistent=False):
            result = chain.rehearse_chain_policy(p, data, o)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["decision"], "HOLD")
            self.assertIs(result["synthetic_chain_policy_consistent"], consistent)
            self.assertEqual(set(result), {"decision", "reason", "synthetic_chain_policy_consistent",
                "actual_chain_verified", "actual_revocation_verified", "actual_hostname_verified",
                "actual_trust_store_verified", "actual_network_isolation_verified",
                "certificate_check_authorized", "connection_authorized", "listing_authorized",
                "download_authorized"})
            for key in set(result) - {"decision", "reason", "synthetic_chain_policy_consistent"}:
                self.assertIs(result[key], False)
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "subprocess.Popen", "builtins.open", "ctypes.WinDLL")
                      if target != "ctypes.WinDLL" or sys.platform == "win32"]
            check(plan, leaf, observation, "synthetic_chain_policy_complete", True)
            self.assertEqual(chain.CHAIN_FLAGS, 0xC0000104)
            for flag in (chain.CACHE_ONLY_URL, chain.DISABLE_AUTH_ROOT_AUTO_UPDATE,
                         chain.REVOCATION_CHAIN_EXCLUDE_ROOT, chain.REVOCATION_CACHE_ONLY):
                check({**plan, "chain_flags": chain.CHAIN_FLAGS ^ flag}, leaf, observation,
                      "fixture_chain_plan_rejected")
            for key, value in (("hostname", "wrong.example.invalid"), ("policy_flags", 1),
                               ("ssl_ignore_flags", 1), ("common_name_fallback", True),
                               ("custom_trust", True), ("expected_usage", "client_auth")):
                check({**plan, key: value}, leaf, observation, "fixture_chain_plan_rejected")
            for data in (b"", bytearray(leaf), b"other"):
                check(plan, data, observation, "fixture_leaf_rejected")
            for key in observation:
                changed = dict(observation)
                del changed[key]
                check(plan, leaf, changed, "fixture_observation_shape_rejected")
            check(plan, leaf, {**observation, "extra_authority": True}, "fixture_observation_shape_rejected")
            for key in ("chain_error_status", "leaf_error_status", "intermediate_error_status",
                        "root_error_status"):
                for value in (False, -1, 1, 4, 0x40, 0x01000000, 0x04000000, 0x80000000):
                    check(plan, leaf, {**observation, key: value}, "fixture_chain_status_rejected")
            for key in ("leaf_cached_revocation", "intermediate_cached_revocation"):
                for value in ("unknown", "stale", "revoked", "offline", None, True):
                    check(plan, leaf, {**observation, key: value}, "fixture_cached_revocation_unconfirmed")
            check(plan, leaf, {**observation, "chain_returned": False}, "fixture_chain_call_rejected")
            check(plan, leaf, {**observation, "ssl_policy_checked": False}, "fixture_ssl_policy_call_rejected")
            for value in (False, 1, 0x800B010F):
                check(plan, leaf, {**observation, "ssl_policy_error": value}, "fixture_ssl_policy_status_rejected")
            for key, value in (("san_dns_name_matched", ""), ("common_name_used", True),
                               ("explicit_distrust_checked", False), ("server_auth_usage_checked", False),
                               ("peer_leaf_binding_equal", False), ("cleanup_observed", False),
                               ("network_requests", 1), ("store_modified", True),
                               ("leaf_sha256", "0" * 64)):
                check(plan, leaf, {**observation, key: value}, "fixture_chain_binding_rejected")
            for guard in guards:
                guard.assert_not_called()
        run = subprocess.run([sys.executable, "-I", "-S", str(script), "--owner"], capture_output=True, timeout=5)
        self.assertEqual((run.returncode, run.stdout.strip(), run.stderr),
                         (2, b'{"decision":"HOLD","reason":"inert_windows_chain_policy_contract"}', b""))

    def exercise_archive_target_contract(self):
        from scripts import sentinel_reference_laser_archive_target_contract as archive
        script = pathlib.Path(__file__).resolve().parents[1] / "scripts/sentinel_reference_laser_archive_target_contract.py"
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "f8d1fbb25746c6a80a5eb1df64a84528fc02bf423853bbdb991eff6b998fc34f")
        plan, manifest, sizes = dict(archive.PLAN), archive.MANIFEST, [9, 11]
        local = {"free_bytes": 61, "reserve_bytes": 1, "transfer_budget_bytes": 20}
        def target(kind):
            base = {"kind": kind, "fixture_target": archive.TARGETS[kind], "private": True,
                    "separate_scope": True, "synthetic_only": True}
            if kind == "onedrive":
                base.update(exact_quota_free_bytes=21, cloud_reserve_bytes=1)
            elif kind == "azure_blob":
                base.update(allocation_ceiling_bytes=21, cloud_reserve_bytes=1,
                            estimated_all_in_minor=10, spend_ceiling_minor=10,
                            currency="SEK", cost_scope_complete=True)
            return base
        def check(p, m, f, l, t, reason, cloud=None):
            result = archive.rehearse_target(p, m, f, l, t)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["decision"], "HOLD")
            self.assertEqual(set(result), {"decision", "reason", "synthetic_envelope",
                "actual_target_capacity_verified", "actual_quota_verified", "actual_cost_verified",
                "actual_permissions_verified", "actual_archive_verified", "provider_access_authorized",
                "cloud_write_authorized", "download_authorized", "upload_authorized",
                "overwrite_authorized", "hydration_authorized"})
            for key in set(result) - {"decision", "reason", "synthetic_envelope"}:
                self.assertIs(result[key], False)
            if cloud is None:
                self.assertIsNone(result["synthetic_envelope"])
            else:
                self.assertEqual(result["synthetic_envelope"], {"target_kind": t["kind"],
                    "sample_files": len(f), "source_bytes": sum(f),
                    "local_copy_bytes": 3 * sum(f), "cloud_bytes": cloud})
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(t, side_effect=AssertionError("offline only")))
                      for t in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                "subprocess.Popen", "builtins.open")]
            for kind in ("onedrive", "azure_blob", "local_only"):
                t = target(kind)
                check(plan, manifest, sizes, local, t,
                      "synthetic_local_hold_envelope" if kind == "local_only" else "synthetic_private_archive_envelope",
                      0 if kind == "local_only" else 20)
                for key in t:
                    changed = dict(t)
                    del changed[key]
                    if key == "kind" or key in ("fixture_target", "private", "separate_scope", "synthetic_only") or kind != "local_only":
                        check(plan, manifest, sizes, local, changed, "fixture_target_rejected")
                check(plan, manifest, sizes, local, {**t, "private": False}, "fixture_target_rejected")
                check(plan, manifest, sizes, local, {**t, "extra_authority": True}, "fixture_target_rejected")
                check(plan, manifest, sizes, {**local, "free_bytes": 60}, t, "fixture_local_capacity_rejected")
                check(plan, manifest, sizes, {**local, "transfer_budget_bytes": 19}, t, "fixture_local_capacity_rejected")
            for key in ("fallback", "create_only", "independent_readback_required", "preserve_prior_generations"):
                check({**plan, key: not plan[key]}, manifest, sizes, local, target("onedrive"),
                      "fixture_manifest_or_plan_rejected")
            check(plan, b"wrong", sizes, local, target("onedrive"), "fixture_manifest_or_plan_rejected")
            check(plan, manifest, [8, 12], local, target("onedrive"), "fixture_manifest_or_plan_rejected")
            for invalid in ([], [True], [0], [1 << 41], [1] * 33):
                check(plan, manifest, invalid, local, target("onedrive"), "fixture_file_sizes_rejected")
            check(plan, manifest, sizes, local, {**target("onedrive"), "exact_quota_free_bytes": 20},
                  "fixture_cloud_capacity_rejected")
            check(plan, manifest, sizes, local, {**target("azure_blob"), "allocation_ceiling_bytes": 20},
                  "fixture_cloud_capacity_rejected")
            for key, value in (("cost_scope_complete", False), ("spend_ceiling_minor", 9),
                               ("estimated_all_in_minor", True), ("currency", "USD")):
                check(plan, manifest, sizes, local, {**target("azure_blob"), key: value},
                      "fixture_azure_cost_rejected")
            cap = archive.ONEDRIVE_FILE_CEILING
            for file_bytes in (cap, cap + 1):
                large = {"free_bytes": 3 * file_bytes + 1, "reserve_bytes": 1,
                         "transfer_budget_bytes": file_bytes}
                import json
                raw = json.dumps({"scope": "fixture-small-sample", "generation": "fixture-private-generation",
                                  "declared_sizes": [file_bytes]}, sort_keys=True, separators=(",", ":")).encode("ascii")
                check({**plan, "manifest_sha256": hashlib.sha256(raw).hexdigest()}, raw, [file_bytes], large,
                      {**target("onedrive"), "exact_quota_free_bytes": file_bytes + 1},
                      "synthetic_private_archive_envelope" if file_bytes == cap else "fixture_onedrive_file_ceiling",
                      file_bytes if file_bytes == cap else None)
            for guard in guards:
                guard.assert_not_called()
        run = subprocess.run([sys.executable, "-I", "-S", str(script), "--owner"], capture_output=True, timeout=5)
        self.assertEqual((run.returncode, run.stdout.strip(), run.stderr),
                         (2, b'{"decision":"HOLD","reason":"inert_archive_target_contract"}', b""))

    def exercise_catalog_review_contract(self):
        import json
        from scripts import sentinel_reference_laser_catalog_review_contract as catalog
        from scripts import sentinel_reference_laser_ftps_directory_discovery as discovery
        from scripts import sentinel_reference_laser_ftps_transport_rehearsal as transport
        script = pathlib.Path(__file__).resolve().parents[1] / "scripts/sentinel_reference_laser_catalog_review_contract.py"
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "b1eb86bd08e35800ca5436942ed6f846164f5d310d593f6fd38c725f27863bef")
        policy = dict(gate.FIXTURE_TRUST_POLICY)
        observation = self.connection_fixture()
        observation["control"]["elapsed_ms"] = 100
        observation["data"]["elapsed_ms"] = 550
        scope = dict(discovery.SCOPE)
        raw = b"type=dir; artificial folder\r\ntype=file;size=9; artificial.tif\r\n"
        values = (220, 234, True, 230, 200, 200, 150, True, [raw], 226, 221)
        times = (60, 90, 100, 200, 300, 400, 500, 600, 700, 800, 900)
        transcript = [{"phase": phase, "value": v, "elapsed_ms": elapsed}
                      for (phase, _), v, elapsed in zip(transport.PHASES, values, times)]
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()
        normalized = copy.deepcopy(transcript)
        normalized[8]["value"] = [raw.hex()]
        receipt = {"synthetic_only": True, "intent": catalog.INTENT,
            "review_sha256": digest(self.review), "candidate_sha256": digest(self.candidate),
            "policy_sha256": digest(policy), "peer_observation_sha256": digest(observation),
            "scope_sha256": digest(scope), "transcript_sha256": digest(normalized),
            "listing_sha256": hashlib.sha256(raw).hexdigest()}
        good = [self.review, self.evidence, self.candidate, policy, observation, scope, transcript, receipt]
        def check(args, reason, consistent=False):
            result = catalog.rehearse_catalog(*args)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["decision"], "HOLD")
            self.assertIs(result["synthetic_catalog_binding_consistent"], consistent)
            self.assertEqual(set(result), {"decision", "reason", "synthetic_initial_census",
                "synthetic_catalog_binding_consistent", "actual_provider_profile_verified",
                "actual_tls_verified", "actual_listing_verified", "actual_directory_verified",
                "actual_rights_verified", "owner_approval_verified", "listing_authorized",
                "second_listing_authorized", "download_authorized", "storage_write_authorized",
                "network_requests"})
            if consistent:
                self.assertEqual(result["synthetic_initial_census"]["directories"], 1)
            else:
                self.assertIsNone(result["synthetic_initial_census"])
            for key in set(result) - {"decision", "reason", "synthetic_initial_census",
                                     "synthetic_catalog_binding_consistent", "network_requests"}:
                self.assertIs(result[key], False)
            self.assertEqual(result["network_requests"], 0)
            for private in ("artificial folder", "artificial.tif", gate.FIXTURE_HOST, "192.0.2.41"):
                self.assertNotIn(private, str(result))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(t, side_effect=AssertionError("offline only")))
                      for t in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                "ssl.SSLContext", "subprocess.Popen", "builtins.open")]
            check(good, "synthetic_catalog_binding_complete", True)
            for key in receipt:
                changed = copy.deepcopy(good)
                del changed[7][key]
                check(changed, "fixture_catalog_receipt_rejected")
                changed = copy.deepcopy(good)
                changed[7][key] = not receipt[key] if type(receipt[key]) is bool else "wrong"
                check(changed, "fixture_catalog_receipt_rejected")
            changed = copy.deepcopy(good)
            changed[7]["owner_approval"] = True
            check(changed, "fixture_catalog_receipt_rejected")
            for key, value in (("listing_limit", 2), ("retr_limit", 1),
                               ("change_directory_limit", 1), ("retry_limit", 1)):
                changed = copy.deepcopy(good)
                changed[5][key] = value
                check(changed, "fixture_initial_listing_rejected")
            for role, value in (("control", 89), ("control", 101), ("data", 499), ("data", 601)):
                changed = copy.deepcopy(good)
                changed[4][role]["elapsed_ms"] = value
                check(changed, "fixture_peer_timeline_rejected")
            changed = copy.deepcopy(good)
            changed[4]["resolution"]["elapsed_ms"] = 61
            check(changed, "fixture_peer_timeline_rejected")
            changed = copy.deepcopy(good)
            changed[4]["data"]["certificate_verified"] = False
            check(changed, "fixture_connection_policy_rejected")
            changed = copy.deepcopy(good)
            changed[6][8]["value"] = [raw.replace(b"size=9", b"size=8")]
            check(changed, "fixture_catalog_receipt_rejected")
            changed = copy.deepcopy(good)
            changed[6][8]["value"] = [raw[:10], raw[10:]]
            check(changed, "fixture_catalog_receipt_rejected")
            changed = copy.deepcopy(good)
            changed[6][-1]["value"] = 421
            check(changed, "fixture_initial_listing_rejected")
            changed = copy.deepcopy(good)
            changed[6] += transcript
            check(changed, "fixture_initial_listing_rejected")
            changed = copy.deepcopy(good)
            changed[6][7]["elapsed_ms"] = 700
            check(changed, "fixture_peer_timeline_rejected")
            for guard in guards:
                guard.assert_not_called()
        run = subprocess.run([sys.executable, "-I", "-S", str(script), "--owner"], capture_output=True, timeout=5)
        self.assertEqual((run.returncode, run.stdout.strip(), run.stderr),
                         (2, b'{"decision":"HOLD","reason":"inert_catalog_review_contract"}', b""))

    def exercise_source_scope_contract(self):
        from scripts import sentinel_reference_laser_source_scope_contract as source
        script = pathlib.Path(source.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "abec2631aac4e85094bed0760c380b56edd2d917d4fe16bebd3c3e94458d56f8")
        # Independent literal oracle, not the implementation's constants.
        rows = [
            {"product": "fixture_laser_skog", "role": "fixture_initial_catalog",
             "format_family": "fixture_g2_mrf_g3_cog"},
            {"product": "fixture_laser_nh", "role": "fixture_documentary_context",
             "format_family": "fixture_legacy_unspecified"},
            {"product": "fixture_damage_risk", "role": "fixture_documentary_context",
             "format_family": "fixture_risk_unspecified"},
            {"product": "fixture_slu_forest_map", "role": "fixture_documentary_context",
             "format_family": "fixture_modeled_geotiff"},
        ]
        plan = {"synthetic_only": True, "catalog_product": "fixture_laser_skog",
                "sources": rows, "fallback": False,
                "validation": "fixture_independent_validation_pending"}
        expected = {"decision": "HOLD", "reason": "synthetic_source_scope_complete",
                    "synthetic_source_scope_consistent": True, "network_requests": 0}
        expected.update(dict.fromkeys((
            "actual_product_verified", "actual_account_scope_verified",
            "actual_provider_profile_verified", "actual_dataset_rights_verified",
            "actual_independent_validation_verified", "owner_approval_verified",
            "credentials_accessed", "listing_authorized", "download_authorized",
            "storage_write_authorized", "fallback_authorized"), False))

        def check(value, reason="synthetic_source_scope_complete"):
            self.assertEqual(source.rehearse_source_scope(value),
                             dict(expected, reason=reason,
                                  synthetic_source_scope_consistent=(
                                      reason == "synthetic_source_scope_complete")))

        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            # Every optional subset, reversed order, and target-only case.
            for mask in range(8):
                selected = [rows[0]] + [r for i, r in enumerate(rows[1:]) if mask & (1 << i)]
                check(dict(plan, sources=selected))
                check(dict(plan, sources=list(reversed(selected))))
            for key, wrong in (("synthetic_only", 1), ("fallback", True), ("fallback", 0),
                               ("catalog_product", "fixture_laser_nh"),
                               ("catalog_product", "fixture_damage_risk"),
                               ("catalog_product", "fixture_slu_forest_map"),
                               ("validation", "fixture_independent_validation_complete")):
                check(dict(plan, **{key: wrong}), "fixture_source_plan_rejected")
            for key in ("password", "username", "host", "account_alias", "owner_approval"):
                check(dict(plan, **{key: "synthetic-marker"}), "fixture_source_plan_rejected")
            for key in plan:
                broken = dict(plan)
                del broken[key]
                check(broken, "fixture_source_plan_rejected")
            for wrong in (None, {}, (), [], rows * 2):
                check(dict(plan, sources=wrong), "fixture_source_rows_rejected")
            check(dict(plan, sources=rows[1:]), "fixture_catalog_product_missing")
            check(dict(plan, sources=[rows[0], rows[0]]), "fixture_source_identity_rejected")
            for i, row in enumerate(rows):
                for key, wrong in (("product", "unknown_fixture"), ("role", "unknown_fixture"),
                                   ("format_family", "unknown_fixture")):
                    replaced = copy.deepcopy(rows)
                    replaced[i][key] = wrong
                    reason = ("fixture_source_identity_rejected" if key == "product"
                              else "fixture_source_role_or_format_rejected")
                    check(dict(plan, sources=replaced), reason)
                for key in ("password", "host", "path", "account_alias"):
                    replaced = copy.deepcopy(rows)
                    replaced[i][key] = "synthetic-marker"
                    check(dict(plan, sources=replaced), "fixture_source_row_shape_rejected")
                for key in row:
                    replaced = copy.deepcopy(rows)
                    replaced[i][key] = True
                    check(dict(plan, sources=replaced), "fixture_source_row_shape_rejected")
            for row in rows[1:]:
                check(dict(plan, sources=[rows[0], dict(row, role="fixture_initial_catalog")]),
                      "fixture_source_role_or_format_rejected")
                check(dict(plan, sources=[rows[0], dict(row, role="fixture_independent_reference")]),
                      "fixture_source_role_or_format_rejected")
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_source_scope_contract"}', b""))

    def exercise_raster_qa_contract(self):
        import json
        from scripts import sentinel_reference_laser_raster_qa_contract as raster
        script = pathlib.Path(raster.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "1186516683212604da256559235b681c6b6ecc957b9e27f7c3f11fe48b374d60")
        # Independent literal geometry, bytes and classification oracle.
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 4, "height": 2,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 198, 104, 200]}
        # 0, 1, 4, 5, 256, -32768(masked), 32767, 123(masked).
        data = bytes.fromhex("000001000400050000010080ff7f7b00")
        mask = bytes([1, 1, 1, 1, 1, 0, 1, 0])
        def receipt(h, d, m):
            return {"synthetic_only": True,
                    "header_sha256": hashlib.sha256(json.dumps(h, ensure_ascii=True,
                        sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest(),
                    "samples_sha256": hashlib.sha256(d).hexdigest(),
                    "mask_sha256": hashlib.sha256(m).hexdigest()}
        r = receipt(header, data, mask)
        expected = {"decision": "HOLD", "reason": "synthetic_raster_qa_complete",
                    "synthetic_raster_qa_consistent": True, "network_requests": 0,
                    "synthetic_pixel_census": None}
        expected.update(dict.fromkeys((
            "actual_format_verified", "actual_geometry_verified", "actual_pixel_semantics_verified",
            "actual_scan_dates_verified", "actual_coverage_verified", "actual_independent_validation_verified",
            "actual_provider_rights_verified", "owner_approval_verified", "listing_authorized",
            "download_authorized", "storage_write_authorized"), False))
        def check(reason, *, h=header, d=data, m=mask, rec=r, census=None):
            self.assertEqual(raster.rehearse_raster_qa(h, d, m, rec),
                             dict(expected, reason=reason, synthetic_pixel_census=census,
                                  synthetic_raster_qa_consistent=census is not None))
        census = {"total_pixels": 8, "masked_pixels": 2, "ambiguous_zero_pixels": 1,
                  "low_height_uncertain_pixels": 2, "usable_height_pixels": 3}
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_raster_qa_complete", census=census)
            # Zero and masked remain distinct; no usable pixels is not an acquisition pass.
            zero = bytes(16)
            all_valid = bytes([1] * 8)
            check("synthetic_raster_qa_complete", d=zero, m=all_valid,
                  rec=receipt(header, zero, all_valid),
                  census=dict(census, masked_pixels=0, ambiguous_zero_pixels=8,
                              low_height_uncertain_pixels=0, usable_height_pixels=0))
            all_masked = bytes(8)
            check("synthetic_raster_qa_complete", m=all_masked, rec=receipt(header, data, all_masked),
                  census=dict(census, masked_pixels=8, ambiguous_zero_pixels=0,
                              low_height_uncertain_pixels=0, usable_height_pixels=0))
            for key, wrong in (("synthetic_only", 1), ("product", "fixture_laser_nh"),
                               ("format", "mrf"), ("epsg", "3006"), ("epsg", 4326),
                               ("pixel_type", "unsigned_int16"), ("unit", "m"),
                               ("band_count", True), ("band_count", 2),
                               ("mask_semantics", "provider_assumed")):
                check("fixture_header_rejected", h=dict(header, **{key: wrong}))
            for key in header:
                missing = dict(header)
                del missing[key]
                check("fixture_header_rejected", h=missing)
            for key in ("path", "host", "password", "scan_date", "owner_approved"):
                check("fixture_header_rejected", h=dict(header, **{key: "synthetic-marker"}))
            for key in ("width", "height"):
                for wrong in (0, -1, True, 65, 4.0, "4"):
                    check("fixture_dimensions_rejected", h=dict(header, **{key: wrong}))
            for transform in ([100, 2, 0, 200, 0, -1], [100, 1, 1, 200, 0, -1],
                              [100, 1, 0, 200, 0, 1], [100, 1, 0, 200, 0, -1.0],
                              [100, 1, 0, 200, False, -1], [101, 1, 0, 200, 0, -1],
                              [10001, 1, 0, 200, 0, -1], tuple(header["transform"])):
                check("fixture_grid_rejected", h=dict(header, transform=transform))
            for bounds in ([100, 198, 104, 201], [100, 197, 104, 200],
                           [100, 198, 103, 200], [100, 198, 104, 200.0], []):
                check("fixture_grid_rejected", h=dict(header, bounds=bounds))
            for wrong in (data[:-1], data + b"0", bytearray(data), None):
                check("fixture_sample_bytes_rejected", d=wrong)
            for wrong in (mask[:-1], mask + b"0", bytes([2]) + mask[1:], bytearray(mask), None):
                check("fixture_mask_rejected", m=wrong)
            # Each witness digest is separately required; altered valid input cannot reuse it.
            shifted = dict(header, transform=[101, 1, 0, 200, 0, -1],
                           bounds=[101, 198, 105, 200])
            check("fixture_raster_receipt_rejected", h=shifted)
            changed = b"\x05\x00" + data[2:]
            check("fixture_raster_receipt_rejected", d=changed)
            check("fixture_raster_receipt_rejected", m=all_valid)
            for key in r:
                check("fixture_raster_receipt_rejected", rec=dict(r, **{key: "wrong"}))
                missing = dict(r)
                del missing[key]
                check("fixture_raster_receipt_rejected", rec=missing)
            check("fixture_raster_receipt_rejected", rec=dict(r, owner_approved=True))
            check("fixture_negative_unmasked_height_rejected", m=all_valid,
                  rec=receipt(header, data, all_valid))
            # Independently constructed maximum finite grid, all at the 0.5 m boundary.
            large = dict(header, width=64, height=64, bounds=[100, 136, 164, 200])
            large_data, large_mask = b"\x05\x00" * 4096, bytes([1]) * 4096
            check("synthetic_raster_qa_complete", h=large, d=large_data, m=large_mask,
                  rec=receipt(large, large_data, large_mask),
                  census={"total_pixels": 4096, "masked_pixels": 0, "ambiguous_zero_pixels": 0,
                          "low_height_uncertain_pixels": 0, "usable_height_pixels": 4096})
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_raster_qa_contract"}', b""))

    def exercise_laser_scan_date_contract(self):
        import json
        from scripts import sentinel_reference_laser_scan_date_contract as scan
        script = pathlib.Path(scan.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "a27763823caddfad25caa0d80b92ab829f02d79f40867ffa6e119e26b14a92ab")
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 4, "height": 2,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 198, 104, 200]}
        data = bytes.fromhex("000001000400050000010080ff7f7b00")
        mask = bytes([1, 1, 1, 1, 1, 0, 1, 0])
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def raster_receipt(h, d, m):
            return {"synthetic_only": True, "header_sha256": digest(h),
                    "samples_sha256": hashlib.sha256(d).hexdigest(),
                    "mask_sha256": hashlib.sha256(m).hexdigest()}
        r = raster_receipt(header, data, mask)
        rows = [{"cell": "fixture_index_a", "scan_days": ["2025-06-03", "2025-06-07"]},
                {"cell": "fixture_index_b", "scan_days": ["2026-06-01"]}]
        associations = [None, None, None,
                        {"cell": "fixture_index_a", "acquisition_day": "2025-06-03"},
                        {"cell": "fixture_index_a", "acquisition_day": "2025-06-07"},
                        None, {"cell": "fixture_index_b", "acquisition_day": "2026-06-01"}, None]
        def receipt(raster_r, index, links):
            return {"synthetic_only": True, "raster_receipt_sha256": digest(raster_r),
                    "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
        proof = receipt(r, rows, associations)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys((
            "actual_scan_dates_verified", "actual_pixel_date_link_verified",
            "actual_index_geometry_verified", "actual_delivery_extent_verified",
            "actual_temporal_alignment_verified", "actual_independent_validation_verified",
            "actual_provider_rights_verified", "owner_approval_verified", "listing_authorized",
            "download_authorized", "storage_write_authorized"), False))
        census = {"total_pixels": 8, "linked_pixels": 3, "excluded_pixels": 5,
                  "linked_index_cells": 2, "distinct_linked_days": 3,
                  "linked_pixels_in_multi_date_cells": 2}
        def check(reason, *, h=header, d=data, m=mask, rr=r, index=rows,
                  links=associations, rec=proof, result=None):
            self.assertEqual(scan.rehearse_scan_dates(h, d, m, rr, index, links, rec),
                             dict(expected, reason=reason, synthetic_date_census=result,
                                  synthetic_scan_date_consistent=result is not None))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_scan_date_complete", result=census)
            check("fixture_raster_qa_required", d=data[:-1])
            zero = bytes(16)
            check("fixture_no_usable_height", d=zero, rr=raster_receipt(header, zero, mask))
            for invalid in (None, {}, [], rows * 3):
                check("fixture_index_rows_rejected", index=invalid)
            for invalid in (dict(rows[0], cell="real"), dict(rows[0], cell=True),
                            dict(rows[0], path="fixture"), None):
                check("fixture_index_identity_rejected", index=[invalid, rows[1]])
            check("fixture_index_identity_rejected", index=[rows[0], rows[0]])
            for invalid in ([], None, ["2025-06-03"] * 9, ["2025-06-03"] * 2,
                            ["2025-06-07", "2025-06-03"], ["2025-02-29"],
                            ["2026-12-23"], ["2024-12-31"], ["2025-6-03"],
                            ["20250603"], ["2025-06-03T00:00:00"], [True], ["２０２５-06-03"]):
                check("fixture_index_days_rejected", index=[dict(rows[0], scan_days=invalid), rows[1]])
            for invalid in (None, tuple(associations), associations[:-1], associations + [None]):
                check("fixture_association_count_rejected", links=invalid)
            for position in (0, 1, 2, 5, 7):
                links = copy.deepcopy(associations)
                links[position] = associations[3]
                check("fixture_excluded_pixel_association_rejected", links=links)
            for position in (3, 4, 6):
                links = copy.deepcopy(associations)
                links[position] = None
                check("fixture_pixel_date_link_missing", links=links)
                links[position] = dict(associations[position], acquisition_day=None)
                check("fixture_pixel_date_link_missing" if position == 6 else
                      "fixture_ambiguous_pixel_date", links=links)
            for invalid in ("2025-06-04", "2026-06-01", "2025-02-29", True, "2025-06-03T00:00:00"):
                links = copy.deepcopy(associations)
                links[3]["acquisition_day"] = invalid
                check("fixture_pixel_day_conflict", links=links)
            for invalid in (dict(associations[3], cell="fixture_index_d"),
                            dict(associations[3], cell=True),
                            dict(associations[3], publication_date="2025-06-03")):
                links = copy.deepcopy(associations)
                links[3] = invalid
                check("fixture_pixel_cell_rejected", links=links)
            extra = rows + [{"cell": "fixture_index_c", "scan_days": ["2025-01-01"]}]
            check("fixture_index_or_denominator_mismatch", index=extra, rec=receipt(r, extra, associations))
            # Each independent witness must match exactly, even if changed inputs are internally valid.
            shifted = dict(header, transform=[101, 1, 0, 200, 0, -1], bounds=[101, 198, 105, 200])
            check("fixture_scan_date_receipt_rejected", h=shifted, rr=raster_receipt(shifted, data, mask))
            updated = [dict(rows[0], scan_days=["2025-06-03", "2025-06-07", "2025-06-09"]), rows[1]]
            check("fixture_scan_date_receipt_rejected", index=updated)
            links = copy.deepcopy(associations)
            links[3]["acquisition_day"] = "2025-06-07"
            check("fixture_scan_date_receipt_rejected", links=links)
            check("synthetic_scan_date_complete", links=links, rec=receipt(r, rows, links),
                  result=dict(census, distinct_linked_days=2))
            for key in proof:
                check("fixture_scan_date_receipt_rejected", rec=dict(proof, **{key: "wrong"}))
                missing = dict(proof)
                del missing[key]
                check("fixture_scan_date_receipt_rejected", rec=missing)
            check("fixture_scan_date_receipt_rejected", rec=dict(proof, owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_scan_date_contract"}', b""))

    def exercise_laser_sentinel_overlap_contract(self):
        import json
        from scripts import sentinel_reference_laser_sentinel_overlap_contract as overlap
        script = pathlib.Path(overlap.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "9e2b8306fc0ab83ce127bc33f23c351e65b6f766359a6b141a777e475f3a1946")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 25, "height": 20,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 180, 125, 200]}
        # A 25x20 fine grid covers four full, two half and two empty 10m cells.
        data = bytes.fromhex("0500")*500
        mask = bytes([0 if i == 250 else 1 for i in range(500)])
        rows = [{"cell": "fixture_index_a", "scan_days": ["2025-06-05", "2025-06-10"]}]
        links = [None if i == 250 else {"cell": "fixture_index_a",
                 "acquisition_day": "2025-06-10" if i == 251 else "2025-06-05"} for i in range(500)]
        def prior_r(h, d, m):
            return {"synthetic_only": True, "header_sha256": digest(h),
                    "samples_sha256": hashlib.sha256(d).hexdigest(),
                    "mask_sha256": hashlib.sha256(m).hexdigest()}
        r = prior_r(header, data, mask)
        def prior_s(rr, index, assignments):
            return {"synthetic_only": True, "raster_receipt_sha256": digest(rr),
                    "index_rows_sha256": digest(index), "associations_sha256": digest(assignments)}
        scan = prior_s(r, rows, links)
        coarse = {"synthetic_only": True, "product": "fixture_sentinel_common_grid",
                  "epsg": 3006, "mask_semantics": "fixture_0_invalid_1_valid",
                  "width": 4, "height": 2, "transform": [100, 10, 0, 200, 0, -10],
                  "bounds": [100, 180, 140, 200], "before_day": "2025-06-01", "after_day": "2025-06-10"}
        before, after = bytes([1, 0, 1, 1, 1, 1, 1, 1]), bytes([1, 1, 1, 1, 1, 0, 1, 1])
        def receipt(sr, c, bm, am):
            return {"synthetic_only": True, "scan_receipt_sha256": digest(sr),
                    "coarse_header_sha256": digest(c),
                    "before_mask_sha256": hashlib.sha256(bm).hexdigest(),
                    "after_mask_sha256": hashlib.sha256(am).hexdigest()}
        proof = receipt(scan, coarse, before, after)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_common_grid_verified", "actual_coverage_verified",
            "actual_temporal_alignment_verified", "actual_pixel_values_verified", "actual_change_verified",
            "actual_independent_validation_verified", "actual_provider_rights_verified", "owner_approval_verified",
            "listing_authorized", "download_authorized", "storage_write_authorized"), False))
        census = {"coarse_cells": 8, "full_footprint_cells": 4, "partial_footprint_cells": 2,
                  "no_overlap_cells": 2, "full_support_cells": 1, "overlap_fine_pixels": 500,
                  "uncovered_coarse_area_m2": 300, "laser_pixels_outside_common_grid": 0,
                  "pair_masked_overlap_pixels": 200, "laser_excluded_overlap_pixels": 1,
                  "temporal_excluded_overlap_pixels": 1, "supported_overlap_pixels": 298}
        def check(reason, *, h=header, d=data, m=mask, rr=r, index=rows, a=links,
                  sr=scan, c=coarse, bm=before, am=after, rec=proof, result=None):
            self.assertEqual(overlap.rehearse_overlap(h, d, m, rr, index, a, sr, c, bm, am, rec),
                             dict(expected, reason=reason, synthetic_overlap_census=result,
                                  synthetic_overlap_consistent=result is not None))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_overlap_complete", result=census)
            check("fixture_scan_date_required", d=data[:-1])
            broken = copy.deepcopy(links)
            broken[1] = None
            check("fixture_scan_date_required", a=broken)
            for key, wrong in (("synthetic_only", 1), ("product", "sentinel"),
                               ("epsg", 32633), ("epsg", "3006"), ("mask_semantics", "provider")):
                check("fixture_coarse_header_rejected", c=dict(coarse, **{key: wrong}))
            for key in coarse:
                missing = dict(coarse)
                del missing[key]
                check("fixture_coarse_header_rejected", c=missing)
            check("fixture_coarse_header_rejected", c=dict(coarse, path="fixture"))
            for key in ("width", "height"):
                for wrong in (0, -1, 9, True, 2.0):
                    check("fixture_coarse_dimensions_rejected", c=dict(coarse, **{key: wrong}))
            for t in ([100, 20, 0, 200, 0, -10], [100, 10, 1, 200, 0, -10],
                      [100, 10, 0, 200, 0, 10], [100.5, 10, 0, 200, 0, -10],
                      [100, 10, False, 200, 0, -10], [101, 10, 0, 200, 0, -10]):
                check("fixture_coarse_grid_rejected", c=dict(coarse, transform=t))
            for b in ([100, 180, 141, 200], [100, 180, 140, 201], [], [100, 180, 140.0, 200]):
                check("fixture_coarse_grid_rejected", c=dict(coarse, bounds=b))
            for a, b in (("2025-06-10", "2025-06-01"), ("2025-06-10", "2025-06-10"),
                         ("2025-02-29", "2025-06-10"), ("2025-06-01", "2026-12-23"),
                         ("2025-06-01T00:00:00", "2025-06-10")):
                check("fixture_observation_bracket_rejected", c=dict(coarse, before_day=a, after_day=b))
            for invalid in (before[:-1], before+b"0", bytes([2])*8, bytearray(before), None):
                check("fixture_coarse_masks_rejected", bm=invalid)
                check("fixture_coarse_masks_rejected", am=invalid)
            # A different valid geometry or pair mask cannot reuse the prior receipt.
            far = dict(coarse, transform=[125, 10, 0, 200, 0, -10], bounds=[125, 180, 165, 200])
            check("fixture_overlap_receipt_rejected", c=far)
            check("synthetic_overlap_complete", c=far, rec=receipt(scan, far, before, after),
                  result=dict(census, full_footprint_cells=0, partial_footprint_cells=0,
                              no_overlap_cells=8, full_support_cells=0, overlap_fine_pixels=0,
                              uncovered_coarse_area_m2=800, laser_pixels_outside_common_grid=500,
                              pair_masked_overlap_pixels=0, laser_excluded_overlap_pixels=0,
                              temporal_excluded_overlap_pixels=0, supported_overlap_pixels=0))
            # Shift 5m: left 5 columns outside, two full cells per row, remaining empty.
            shifted = dict(coarse, transform=[105, 10, 0, 200, 0, -10], bounds=[105, 180, 145, 200])
            check("synthetic_overlap_complete", c=shifted, rec=receipt(scan, shifted, before, after),
                  result=dict(census, partial_footprint_cells=0, no_overlap_cells=4,
                              full_support_cells=2, overlap_fine_pixels=400,
                              uncovered_coarse_area_m2=400, laser_pixels_outside_common_grid=100,
                              laser_excluded_overlap_pixels=0, temporal_excluded_overlap_pixels=0,
                              supported_overlap_pixels=200))
            # Shift 5m south: northern five fine rows are outside; south row partial.
            south = dict(coarse, transform=[100, 10, 0, 195, 0, -10], bounds=[100, 175, 140, 195])
            check("synthetic_overlap_complete", c=south, rec=receipt(scan, south, before, after),
                  result=dict(census, full_footprint_cells=2, partial_footprint_cells=4,
                              full_support_cells=0, overlap_fine_pixels=375,
                              uncovered_coarse_area_m2=425, laser_pixels_outside_common_grid=125,
                              pair_masked_overlap_pixels=150, supported_overlap_pixels=223))
            # Date equality on either edge is not strict temporal support.
            late = dict(coarse, before_day="2025-06-05")
            check("synthetic_overlap_complete", c=late, rec=receipt(scan, late, before, after),
                  result=dict(census, full_support_cells=0, temporal_excluded_overlap_pixels=299,
                              supported_overlap_pixels=0))
            check("fixture_overlap_receipt_rejected", bm=bytes([1])*8)
            check("fixture_overlap_receipt_rejected", am=bytes([1])*8)
            for key in proof:
                check("fixture_overlap_receipt_rejected", rec=dict(proof, **{key: "wrong"}))
                missing = dict(proof)
                del missing[key]
                check("fixture_overlap_receipt_rejected", rec=missing)
            check("fixture_overlap_receipt_rejected", rec=dict(proof, owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_laser_sentinel_overlap_contract"}', b""))

    def exercise_laser_reference_support_contract(self):
        import json
        from dataclasses import replace
        from datetime import date
        from scripts import sentinel_reference_laser_reference_support_contract as bridge
        from scripts import sentinel_reference_blind_review as blind
        script = pathlib.Path(bridge.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "ca9ee8ccb5b4cbe9d9ed6704d2edf7e9dad39a86792a34606b07a44fc5d1fd76")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        def day(value):
            return date.fromisoformat(value)
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 10, "height": 10,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 190, 110, 200]}
        data, mask = bytes.fromhex("0500")*100, bytes([1])*100
        rows = [{"cell": "fixture_index_a", "scan_days": ["2025-06-05"]}]
        links = [{"cell": "fixture_index_a", "acquisition_day": "2025-06-05"} for _ in range(100)]
        r = {"synthetic_only": True, "header_sha256": digest(header),
             "samples_sha256": sha(data), "mask_sha256": sha(mask)}
        scan = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                "index_rows_sha256": digest(rows), "associations_sha256": digest(links)}
        coarse = {"synthetic_only": True, "product": "fixture_sentinel_common_grid",
                  "epsg": 3006, "mask_semantics": "fixture_0_invalid_1_valid",
                  "width": 1, "height": 1, "transform": [100, 10, 0, 200, 0, -10],
                  "bounds": [100, 190, 110, 200], "before_day": "2025-06-01", "after_day": "2025-06-10"}
        before, after = bytes([1]), bytes([1])
        def support_receipt(c, bm, am):
            return {"synthetic_only": True, "scan_receipt_sha256": digest(scan),
                    "coarse_header_sha256": digest(c),
                    "before_mask_sha256": sha(bm), "after_mask_sha256": sha(am)}
        support = {"header": header, "payload": data, "mask": mask, "raster_receipt": r,
                   "index_rows": rows, "associations": links, "scan_receipt": scan, "coarse": coarse,
                   "before_mask": before, "after_mask": after, "receipt": support_receipt(coarse, before, after)}
        area = digest(["fixture_common_grid_area_v1", 3006, [100, 190, 110, 200]])
        packet = blind.SyntheticReviewPacket(sha(b"fixture-packet"), "independent_aerial", area,
                 sha(b"invented independent before"), sha(b"invented independent after"),
                 day("2025-06-02"), day("2025-06-08"), day("2025-06-01"), day("2025-06-10"))
        gates = blind.SyntheticCustodianGates(True, True, True, True, True, True, True)
        def review(p=packet, state="harvest", stable=False, g=gates):
            # Existing source-neutral packet API; no class in packet and no predictor.
            body = blind.build_synthetic_review_packet(p, confirm_synthetic=True)
            pin = sha(body)
            votes = tuple(blind.SyntheticReviewVote(i, pin, "unchanged_forest", state, stable, True)
                          for i in ("fixture-reviewer-a", "fixture-reviewer-b"))
            return {"packet": p, "packet_bytes": body, "expected_packet_sha256": pin,
                    "expected_reviewers": ("fixture-reviewer-a", "fixture-reviewer-b"),
                    "votes": votes, "gates": g}
        def receipt(s, rv):
            checked = blind.reconcile_synthetic_reviews(**rv, confirm_synthetic=True)
            return {"synthetic_only": True, "overlap_receipt_sha256": digest(s["receipt"]),
                    "review_receipt_sha256": checked["receipt_sha256"], "area_sha256": area}
        positive = review()
        proof = receipt(support, positive)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_common_grid_verified", "actual_reference_evidence_verified",
            "actual_independence_verified", "actual_blinding_verified", "actual_reviewer_identity_verified",
            "actual_leakage_control_verified", "actual_model_execution_verified", "actual_accuracy_verified",
            "model_evaluation_authorized", "owner_approval_verified", "listing_authorized",
            "download_authorized", "storage_write_authorized"), False))
        def check(reason, *, s=support, rv=positive, rec=proof, cls=None):
            self.assertEqual(bridge.rehearse_reference_support(s, rv, rec),
                             dict(expected, reason=reason, synthetic_reference_class=cls,
                                  synthetic_reference_support_consistent=cls is not None,
                                  synthetic_binary_fixture_eligible=cls in ("positive_harvest", "negative_stable")))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_reference_support_complete", cls="positive_harvest")
            negative = review(replace(packet, source="independent_field", before=day("2025-05-30"),
                                      after=day("2025-06-12")), "unchanged_forest", True)
            check("synthetic_reference_support_complete", rv=negative, rec=receipt(support, negative),
                  cls="negative_stable")
            other = review(state="other_change")
            check("synthetic_reference_support_complete", rv=other, rec=receipt(support, other),
                  cls="other_change")
            for source in ("sentinel", "completed_harvest", "notification", "absence_only", "modelled", "unknown"):
                rv = review(replace(packet, source=source))
                check("fixture_independent_review_ineligible", rv=rv, rec=receipt(support, rv))
            for key in gates.__dataclass_fields__:
                rv = review(g=replace(gates, **{key: False}))
                check("fixture_independent_review_ineligible", rv=rv, rec=receipt(support, rv))
            check("fixture_independent_review_ineligible", rv=dict(positive, votes=positive["votes"][:1]))
            disagree = (positive["votes"][0], replace(positive["votes"][1], after_state="other_change"))
            check("fixture_independent_review_ineligible", rv=dict(positive, votes=disagree))
            check("fixture_blind_review_rejected", rv=dict(positive, votes=(positive["votes"][0],)*2))
            check("fixture_blind_review_rejected", rv=dict(positive, packet_bytes=b"modified"))
            for p in (replace(packet, area_sha256=sha(b"wrong area")),
                      replace(packet, window_start=day("2025-05-31")),
                      replace(packet, window_end=day("2025-06-11"))):
                rv = review(p)
                check("fixture_review_area_or_window_mismatch", rv=rv, rec=receipt(support, rv))
            for prior in (r, scan, support["receipt"]):
                for value in [digest(prior)] + [v for v in prior.values() if type(v) is str]:
                    rv = review(replace(packet, before_evidence_sha256=value))
                    check("fixture_support_evidence_reuse_rejected", rv=rv, rec=receipt(support, rv))
            # Same full geometry, pair mask denies every pixel: no promotion by valid review.
            denied = dict(support, after_mask=bytes([0]),
                          receipt=support_receipt(coarse, before, bytes([0])))
            check("fixture_full_area_support_required", s=denied)
            partial = dict(coarse, transform=[101, 10, 0, 200, 0, -10], bounds=[101, 190, 111, 200])
            shifted = dict(support, coarse=partial, receipt=support_receipt(partial, before, after))
            check("fixture_full_area_support_required", s=shifted)
            check("fixture_overlap_required", s=dict(support, payload=data[:-1]))
            check("fixture_support_shape_rejected", s=dict(support, owner_approved=True))
            check("fixture_review_shape_rejected", rv=dict(positive, expected_class="positive_harvest"))
            # A different valid label/review cannot use the older support/reference receipt.
            check("fixture_reference_support_receipt_rejected", rv=negative)
            for key in proof:
                check("fixture_reference_support_receipt_rejected", rec=dict(proof, **{key: "wrong"}))
                missing = dict(proof)
                del missing[key]
                check("fixture_reference_support_receipt_rejected", rec=missing)
            check("fixture_reference_support_receipt_rejected", rec=dict(proof, owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_laser_reference_support_contract"}', b""))

    def exercise_laser_change_metric_contract(self):
        import json
        from scripts import sentinel_reference_laser_change_metric_contract as metric
        script = pathlib.Path(metric.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "89ff9840cbe45c48e32fbcc331435faf2ed0d57cb5b72d1550b896dccb8e99a6")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        classes = ["fixture_clearcut", "fixture_clearcut", "fixture_stable", "fixture_stable",
                   "fixture_partial_harvest", "fixture_storm_damage", "fixture_other_change",
                   "fixture_harvest_unspecified", "fixture_indeterminate", "fixture_clearcut",
                   "fixture_clearcut", "fixture_stable"]
        roster = [{"group": "fixture_g%02d" % i, "family": "fixture_f%02d" % i,
                   "split": "train" if i == 10 else "validation" if i == 11 else "test",
                   "reference_class": cls, "support": i != 9} for i, cls in enumerate(classes)]
        predictions = [{"group": "fixture_g%02d" % i, "decision": decision}
                       for i, decision in enumerate(("fixture_clearcut_alert", "fixture_no_alert",
                           "fixture_clearcut_alert", "fixture_no_alert", "fixture_clearcut_alert",
                           "fixture_clearcut_alert", "fixture_no_alert"))]
        def pin(rows):
            return {"synthetic_only": True, "target": "fixture_explicit_clearcut", "roster_sha256": digest(rows)}
        r = pin(roster)
        def result_pin(receipt, preds):
            return {"synthetic_only": True, "roster_receipt_sha256": digest(receipt),
                    "predictions_sha256": digest(preds)}
        proof = result_pin(r, predictions)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_reference_verified", "actual_subtype_verified",
            "actual_split_isolation_verified", "actual_model_execution_verified", "actual_accuracy_verified",
            "actual_scope_or_timing_verified", "model_evaluation_authorized", "customer_release_authorized"), False))
        def fraction(n, d):
            return {"numerator": n, "denominator": d}
        rates = {"precision": fraction(1,2), "recall": fraction(1,2),
                 "specificity": fraction(1,2), "f1": fraction(2,4)}
        counts = {"tp":1, "fp":1, "tn":1, "fn":1, "positive_abstain":0, "negative_abstain":0}
        challenges = {"fixture_partial_harvest": {"alert":1,"no_alert":0,"abstain":0},
                      "fixture_storm_damage": {"alert":1,"no_alert":0,"abstain":0},
                      "fixture_other_change": {"alert":0,"no_alert":1,"abstain":0}}
        census = {"roster_groups":12, "binary_groups":4, "binary_decided":4,
                  "excluded_non_test":2, "excluded_unsupported":1, "excluded_uncertain_or_unspecified":2,
                  "challenge_groups":3, "binary_counts":counts, "challenge_counts":challenges,
                  "binary_decision_coverage":fraction(4,4),
                  "decided_binary_metrics":rates, "complete_binary_metrics":rates}
        def check(reason, *, rows=roster, rr=r, preds=predictions, rec=proof, result=None):
            self.assertEqual(metric.rehearse_change_metrics(rows, rr, preds, rec),
                             dict(expected, reason=reason, synthetic_metric_census=result,
                                  synthetic_metric_consistent=result is not None))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_change_metric_complete", result=census)
            abstain = copy.deepcopy(predictions)
            abstain[0]["decision"] = "fixture_abstain"
            check("fixture_metric_receipt_rejected", preds=abstain)
            check("synthetic_change_metric_complete", preds=abstain, rec=result_pin(r, abstain),
                  result=dict(census, binary_decided=3, binary_decision_coverage=fraction(3,4),
                              binary_counts=dict(counts,tp=0,positive_abstain=1),
                              decided_binary_metrics={"precision":fraction(0,1), "recall":fraction(0,1),
                                                       "specificity":fraction(1,2), "f1":fraction(0,2)},
                              complete_binary_metrics=None))
            all_abstain = [dict(p, decision="fixture_abstain") for p in predictions]
            check("synthetic_change_metric_complete", preds=all_abstain, rec=result_pin(r, all_abstain),
                  result=dict(census, binary_decided=0, binary_decision_coverage=fraction(0,4),
                              binary_counts=dict(tp=0,fp=0,tn=0,fn=0,positive_abstain=2,negative_abstain=2),
                              challenge_counts={c:dict(alert=0,no_alert=0,abstain=1) for c in challenges},
                              decided_binary_metrics=dict.fromkeys(rates), complete_binary_metrics=None))
            for invalid in (None, {}, [], roster*3):
                check("fixture_roster_rejected", rows=invalid)
            for key, wrong in (("group","real"), ("family","real"), ("support",1), ("split","all"),
                               ("reference_class","positive_harvest"), ("reference_class","unknown")):
                bad = copy.deepcopy(roster)
                bad[0][key] = wrong
                check("fixture_roster_row_rejected", rows=bad)
            bad = copy.deepcopy(roster)
            bad[0]["owner_approved"] = True
            check("fixture_roster_row_rejected", rows=bad)
            bad = copy.deepcopy(roster)
            bad[1]["group"] = bad[0]["group"]
            check("fixture_duplicate_group", rows=bad)
            bad = copy.deepcopy(roster)
            bad[10]["family"] = bad[0]["family"]
            check("fixture_cross_split_family", rows=bad)
            bad[10]["split"] = "test"
            check("fixture_duplicate_family", rows=bad)
            changed = copy.deepcopy(roster)
            changed[0]["reference_class"] = "fixture_harvest_unspecified"
            check("fixture_roster_receipt_rejected", rows=changed)
            only_other = [roster[4]]
            check("fixture_no_binary_test_reference", rows=only_other, rr=pin(only_other))
            for invalid in (None, predictions[:-1], predictions+[predictions[0]]):
                check("fixture_prediction_count_rejected", preds=invalid)
            for group in ("fixture_g07","fixture_g08","fixture_g09","fixture_g10","fixture_g11","fixture_g31",
                          predictions[1]["group"]):
                bad = copy.deepcopy(predictions)
                bad[0]["group"] = group
                check("fixture_prediction_scope_rejected", preds=bad)
            bad = copy.deepcopy(predictions)
            bad[0]["decision"] = True
            check("fixture_prediction_scope_rejected", preds=bad)
            for key in r:
                check("fixture_roster_receipt_rejected", rr=dict(r, **{key:"wrong"}))
            for key in proof:
                check("fixture_metric_receipt_rejected", rec=dict(proof, **{key:"wrong"}))
            check("fixture_metric_receipt_rejected", rec=dict(proof, owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_change_metric_contract"}', b""))

    def exercise_laser_change_features_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_change_features_contract as features
        script = pathlib.Path(features.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "48b20681f4a4a0bcc35f17cd80aa6ed8ebbbae3a988051700dbede182c05ce60")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 4, "height": 4,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 196, 104, 200]}
        def observation(values, days, mask=bytes([1])*16, h=header):
            payload = struct.pack("<" + "h"*len(values), *values)
            r = {"synthetic_only": True, "header_sha256": digest(h),
                 "samples_sha256": sha(payload), "mask_sha256": sha(mask)}
            links = [{"cell": "fixture_index_a", "acquisition_day": d}
                     if m and v >= 5 else None for v, d, m in zip(values, days, mask)]
            index = [{"cell": "fixture_index_a",
                      "scan_days": sorted({a["acquisition_day"] for a in links if a is not None})}]
            receipt = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                       "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
            return {"header": h, "payload": payload, "mask": mask, "raster_receipt": r,
                    "index_rows": index, "associations": links, "receipt": receipt}
        def pair(a, b):
            return {"synthetic_only": True, "before_scan_receipt_sha256": digest(a["receipt"]),
                    "after_scan_receipt_sha256": digest(b["receipt"])}
        dates1, dates2 = ["2025-06-01"]*16, ["2026-06-01"]*16
        before = observation([100]*16, dates1)
        contiguous = observation([20 if i in (0,1,4,5) else 100 for i in range(16)], dates2)
        dispersed = observation([20 if i in (0,3,12,15) else 100 for i in range(16)], dates2)
        proof = pair(before, contiguous)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_geometry_verified", "actual_scan_dates_verified",
            "actual_physical_change_verified", "actual_cause_verified", "actual_clearcut_verified",
            "actual_thinning_verified", "actual_accuracy_verified", "customer_release_authorized",
            "model_evaluation_authorized"), False))
        census = {"total_pixels":16, "excluded_pixels":0, "non_increasing_date_pixels":0,
                  "loss_pixels":4, "equal_pixels":12, "gain_pixels":0, "loss_dm_sum":320,
                  "gain_dm_sum":0, "large_loss_pixels":4, "large_loss_components":1,
                  "largest_large_loss_component":4}
        def check(reason, *, a=before, b=contiguous, rec=proof, result=None):
            self.assertEqual(features.rehearse_change_features(a, b, rec),
                             dict(expected, reason=reason, synthetic_change_features=result,
                                  synthetic_change_features_consistent=result is not None))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_change_features_complete", result=census)
            check("synthetic_change_features_complete", b=dispersed, rec=pair(before, dispersed),
                  result=dict(census, large_loss_components=4, largest_large_loss_component=1))
            # Diagonal loss and row-edge wrap are not four-neighbor connections.
            diagonal = observation([20 if i in (0,5,10,15) else 100 for i in range(16)], dates2)
            check("synthetic_change_features_complete", b=diagonal, rec=pair(before, diagonal),
                  result=dict(census, large_loss_components=4, largest_large_loss_component=1))
            wrap = observation([20 if i in (3,4) else 100 for i in range(16)], dates2)
            check("synthetic_change_features_complete", b=wrap, rec=pair(before, wrap),
                  result=dict(census, loss_pixels=2, equal_pixels=14, loss_dm_sum=160,
                              large_loss_pixels=2, large_loss_components=2, largest_large_loss_component=1))
            # Low/zero/masked values do not become loss, dates must strictly advance.
            values = [0,4,20,20,120,51,50,100]+[100]*8
            masks = bytes([1,1,0]+[1]*13)
            days = dates2.copy()
            days[3] = dates1[3]
            mixed = observation(values, days, masks)
            check("synthetic_change_features_complete", b=mixed, rec=pair(before,mixed),
                  result=dict(census, excluded_pixels=3, non_increasing_date_pixels=1,
                              loss_pixels=2, equal_pixels=9, gain_pixels=1, loss_dm_sum=99,
                              gain_dm_sum=20, large_loss_pixels=1, large_loss_components=1,
                              largest_large_loss_component=1))
            check("fixture_no_eligible_pair", b=before, rec=pair(before,before))
            check("fixture_no_eligible_pair", a=contiguous, b=before, rec=pair(contiguous,before))
            shifted_h = dict(header, transform=[101,1,0,200,0,-1], bounds=[101,196,105,200])
            shifted = observation([100]*16, dates2, h=shifted_h)
            check("fixture_same_grid_required", b=shifted, rec=pair(before,shifted))
            check("fixture_scan_date_required", b=dict(contiguous,payload=contiguous["payload"][:-1]))
            check("fixture_observation_shape_rejected", b=dict(contiguous, owner_approved=True))
            check("fixture_feature_receipt_rejected", b=dispersed)
            for key in proof:
                check("fixture_feature_receipt_rejected", rec=dict(proof, **{key:"wrong"}))
                missing = dict(proof)
                del missing[key]
                check("fixture_feature_receipt_rejected", rec=missing)
            check("fixture_feature_receipt_rejected", rec=dict(proof, owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_change_features_contract"}', b""))

    def exercise_laser_clearcut_candidate_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_clearcut_candidate_contract as candidate
        script = pathlib.Path(candidate.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "4761bec0aaf570799b316bcad42348c10d1f903338b41475597b031f0bc1bdd3")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 4, "height": 4,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 196, 104, 200]}
        def observation(values, days, mask=bytes([1])*16):
            payload = struct.pack("<" + "h"*len(values), *values)
            r = {"synthetic_only": True, "header_sha256": digest(header),
                 "samples_sha256": sha(payload), "mask_sha256": sha(mask)}
            links = [{"cell": "fixture_index_a", "acquisition_day": d}
                     if m and v >= 5 else None for v,d,m in zip(values,days,mask)]
            index = [{"cell": "fixture_index_a",
                      "scan_days": sorted({a["acquisition_day"] for a in links if a is not None})}]
            r2 = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                  "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
            return {"header": header, "payload": payload, "mask": mask, "raster_receipt": r,
                    "index_rows": index, "associations": links, "receipt": r2}
        dates1, dates2 = ["2025-06-01"]*16, ["2026-06-01"]*16
        before = observation([100]*16, dates1)
        after = observation([20]*12+[100]*4, dates2)
        def pair(a,b):
            return {"synthetic_only": True, "before_scan_receipt_sha256": digest(a["receipt"]),
                    "after_scan_receipt_sha256": digest(b["receipt"])}
        f = pair(before,after)
        context = {"synthetic_only": True, "epsg": 3006, "bounds": [100,196,104,200],
                   "before_day": "2025-06-01", "after_day": "2026-06-01",
                   "optical_signal": "fixture_canopy_loss", "treatment_context": "fixture_clearcut_indication",
                   "competing_context": "fixture_no_conflict_observed"}
        def pin(fr,ctx):
            return {"synthetic_only": True, "feature_receipt_sha256": digest(fr),
                    "context_sha256": digest(ctx)}
        proof = pin(f,context)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_physical_change_verified", "actual_clearcut_verified",
            "actual_cause_verified", "actual_context_verified", "actual_accuracy_verified",
            "model_evaluation_authorized", "customer_release_authorized"), False))
        def check(reason, *, a=before, b=after, fr=f, ctx=context, rec=proof, yes=False):
            self.assertEqual(candidate.rehearse_clearcut_candidate(a,b,fr,ctx,rec),
                             dict(expected, reason=reason, synthetic_clearcut_candidate=yes))
        def changed(values, *, days=dates2, mask=bytes([1])*16, reason="fixture_morphology_not_candidate"):
            b = observation(values,days,mask)
            fr = pair(before,b)
            check(reason,b=b,fr=fr,rec=pin(fr,context))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_clearcut_candidate_only", yes=True)
            # Same morphology, distinct evidence: storm/unknown must not be clearcut.
            for val in ("fixture_storm_conflict", "fixture_other_conflict", "fixture_unknown"):
                ctx = dict(context,competing_context=val)
                check("fixture_competing_cause_unresolved",ctx=ctx,rec=pin(f,ctx))
            for key, vals in (("optical_signal", ("fixture_no_corroboration","fixture_unknown")),
                              ("treatment_context", ("fixture_partial_harvest_indication","fixture_unknown"))):
                for val in vals:
                    ctx = dict(context,**{key:val})
                    check("fixture_context_insufficient",ctx=ctx,rec=pin(f,ctx))
            # Equal pixel counts and losses but disconnected patches.
            # 12 losses split into two blocks by a missing row: 8+4 cells.
            fragmented = [20]*8+[100]*4+[20]*4
            changed(fragmented)
            changed([20]*11+[100]*5)  # less than 3/4
            changed([30]*12+[100]*4)  # large loss, residual not low
            changed([51]*12+[100]*4)  # below large-loss bin
            changed([100]*16)
            changed([0]+[20]*11+[100]*4,reason="fixture_complete_pair_required")
            changed([20]*12+[100]*4,mask=bytes([0]+[1]*15),reason="fixture_complete_pair_required")
            mixed = dates2.copy()
            mixed[0] = "2026-06-02"
            changed([20]*12+[100]*4,days=mixed,reason="fixture_context_dates_mismatch")
            for key, val in (("epsg",4326),("bounds",[101,196,105,200]),("synthetic_only",1),
                             ("optical_signal","real"),("treatment_context",True),("competing_context","storm")):
                check("fixture_context_rejected",ctx=dict(context,**{key:val}))
            check("fixture_context_rejected",ctx=dict(context,owner_approved=True))
            for key in context:
                missing = dict(context)
                del missing[key]
                check("fixture_context_rejected",ctx=missing)
            ctx = dict(context,after_day="2026-06-02")
            check("fixture_candidate_receipt_rejected",ctx=ctx)
            check("fixture_context_dates_mismatch",ctx=ctx,rec=pin(f,ctx))
            check("fixture_change_features_required",b=dict(after,payload=after["payload"][:-1]))
            for key in proof:
                check("fixture_candidate_receipt_rejected",rec=dict(proof,**{key:"wrong"}))
                missing = dict(proof)
                del missing[key]
                check("fixture_candidate_receipt_rejected",rec=missing)
            check("fixture_candidate_receipt_rejected",rec=dict(proof,owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_clearcut_candidate_contract"}', b""))

    def exercise_laser_thinning_candidate_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_thinning_candidate_contract as candidate
        script = pathlib.Path(candidate.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "97f7d8798fc60bbcf71c7a76242b4a1f89d50b5d7f79eaf43008ac517805b420")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 6, "height": 6,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 194, 106, 200]}
        def observation(values, days, mask=bytes([1])*36):
            payload = struct.pack("<" + "h"*len(values), *values)
            r = {"synthetic_only": True, "header_sha256": digest(header),
                 "samples_sha256": sha(payload), "mask_sha256": sha(mask)}
            links = [{"cell": "fixture_index_a", "acquisition_day": d}
                     if m and v >= 5 else None for v,d,m in zip(values,days,mask)]
            index = [{"cell": "fixture_index_a",
                      "scan_days": sorted({a["acquisition_day"] for a in links if a is not None})}]
            r2 = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                  "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
            return {"header": header, "payload": payload, "mask": mask, "raster_receipt": r,
                    "index_rows": index, "associations": links, "receipt": r2}
        dates1, dates2 = ["2025-06-01"]*36, ["2026-06-01"]*36
        before = observation([100]*36, dates1)
        # 8 losses in columns 1 and 4, rows 1..4; 28 retained.
        tracks = {7,10,13,16,19,22,25,28}
        def values(indices, gap=20, retained=100):
            return [gap if i in indices else retained for i in range(36)]
        after = observation(values(tracks), dates2)
        def pair(a,b):
            return {"synthetic_only": True, "before_scan_receipt_sha256": digest(a["receipt"]),
                    "after_scan_receipt_sha256": digest(b["receipt"])}
        f = pair(before,after)
        context = {"synthetic_only": True, "epsg": 3006, "bounds": [100,194,106,200],
                   "before_day": "2025-06-01", "after_day": "2026-06-01",
                   "optical_signal": "fixture_partial_canopy_loss", "treatment_context": "fixture_thinning_indication",
                   "competing_context": "fixture_no_conflict_observed",
                   "track_source": "fixture_height_track_indication", "track_observation_day": "2026-05-01"}
        def pin(fr,ctx):
            return {"synthetic_only": True, "feature_receipt_sha256": digest(fr),
                    "context_sha256": digest(ctx)}
        proof = pin(f,context)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_physical_change_verified", "actual_thinning_verified",
            "actual_cause_verified", "actual_track_evidence_verified", "actual_context_verified",
            "actual_independence_verified", "actual_accuracy_verified", "model_evaluation_authorized",
            "customer_release_authorized"), False))
        def check(reason, *, a=before, b=after, fr=f, ctx=context, rec=proof, yes=False):
            self.assertEqual(candidate.rehearse_thinning_candidate(a,b,fr,ctx,rec),
                             dict(expected, reason=reason, synthetic_thinning_candidate=yes))
        def changed(vals, *, days=dates2, mask=bytes([1])*36, reason="fixture_morphology_not_candidate", yes=False):
            b = observation(vals,days,mask)
            fr = pair(before,b)
            check(reason,b=b,fr=fr,rec=pin(fr,context),yes=yes)
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_thinning_candidate_only", yes=True)
            ctx = dict(context,track_source="fixture_orthophoto_track_indication")
            check("synthetic_thinning_candidate_only",ctx=ctx,rec=pin(f,ctx),yes=True)
            # Rotated by 90 degrees: two rows 1 and 4, columns 1..4.
            changed(values({7,8,9,10,25,26,27,28}),reason="synthetic_thinning_candidate_only",yes=True)
            # Same 8 losses, different pattern; none is a strong track candidate.
            for indices in ({0,1,2,3,6,7,8,9}, {0,2,4,7,9,11,24,35},
                            {0,6,12,18,1,7,13,19}, {1,7,19,25,4,10,22,28},
                            {0,6,12,18,17,23,29,35}):
                changed(values(indices))
            changed(values({0,6,12,18,24,30}))  # lone track
            changed(values({7,10,13,16}))  # too few losses
            changed(values(set(range(28))))  # extensive loss
            changed(values(tracks,gap=30))  # residual height not low
            changed(values(tracks,retained=70))  # retained height insufficient
            changed(values(tracks,gap=51))  # below large-loss bin
            changed([100]*36)
            changed([0]+values(tracks)[1:],reason="fixture_complete_pair_required")
            changed(values(tracks),mask=bytes([0]+[1]*35),reason="fixture_complete_pair_required")
            mixed = dates2.copy()
            mixed[0] = "2026-06-02"
            changed(values(tracks),days=mixed,reason="fixture_context_dates_mismatch")
            for val in ("fixture_storm_conflict","fixture_other_conflict","fixture_unknown"):
                ctx = dict(context,competing_context=val)
                check("fixture_competing_cause_unresolved",ctx=ctx,rec=pin(f,ctx))
            for key, vals in (("optical_signal",("fixture_extensive_loss","fixture_unknown")),
                              ("treatment_context",("fixture_selective_harvest_indication","fixture_clearcut_indication","fixture_unknown")),
                              ("track_source",("fixture_no_track_indication","fixture_conflicting_track_indication","fixture_unknown"))):
                for val in vals:
                    ctx = dict(context,**{key:val})
                    check("fixture_context_insufficient",ctx=ctx,rec=pin(f,ctx))
            for val in ("2025-06-01","2025-01-01","2026-06-02"):
                ctx = dict(context,track_observation_day=val)
                check("fixture_context_dates_mismatch",ctx=ctx,rec=pin(f,ctx))
            for key,val in (("epsg",4326),("bounds",[101,194,107,200]),("synthetic_only",1),
                            ("optical_signal","real"),("track_source",True),("track_observation_day","2025-02-29")):
                check("fixture_context_rejected",ctx=dict(context,**{key:val}))
            check("fixture_context_rejected",ctx=dict(context,owner_approved=True))
            for key in context:
                missing = dict(context)
                del missing[key]
                check("fixture_context_rejected",ctx=missing)
            ctx = dict(context,track_source="fixture_orthophoto_track_indication")
            check("fixture_thinning_receipt_rejected",ctx=ctx)
            check("fixture_change_features_required",b=dict(after,payload=after["payload"][:-1]))
            for key in proof:
                check("fixture_thinning_receipt_rejected",rec=dict(proof,**{key:"wrong"}))
                missing = dict(proof)
                del missing[key]
                check("fixture_thinning_receipt_rejected",rec=missing)
            check("fixture_thinning_receipt_rejected",rec=dict(proof,owner_approved=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_thinning_candidate_contract"}', b""))

    def exercise_laser_two_class_candidate_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_two_class_candidate_contract as candidate
        script = pathlib.Path(candidate.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "042251e88d7728eb27505e3ed57a3072ad6339d474bc6bba86f2e6b6d574655e")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 6, "height": 6,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 194, 106, 200]}
        def observation(values, days, mask=bytes([1])*36):
            payload = struct.pack("<" + "h"*len(values), *values)
            r = {"synthetic_only": True, "header_sha256": digest(header),
                 "samples_sha256": sha(payload), "mask_sha256": sha(mask)}
            links = [{"cell": "fixture_index_a", "acquisition_day": d}
                     if m and v >= 5 else None for v,d,m in zip(values,days,mask)]
            index = [{"cell": "fixture_index_a",
                      "scan_days": sorted({a["acquisition_day"] for a in links if a is not None})}]
            r2 = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                  "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
            return {"header": header, "payload": payload, "mask": mask, "raster_receipt": r,
                    "index_rows": index, "associations": links, "receipt": r2}
        dates1, dates2 = ["2025-06-01"]*36, ["2026-06-01"]*36
        before = observation([100]*36, dates1)
        # 8 losses in columns 1 and 4, rows 1..4; 28 retained.
        tracks = {7,10,13,16,19,22,25,28}
        def values(indices, gap=20, retained=100):
            return [gap if i in indices else retained for i in range(36)]
        after = observation(values(tracks), dates2)
        def pair(a,b):
            return {"synthetic_only": True, "before_scan_receipt_sha256": digest(a["receipt"]),
                    "after_scan_receipt_sha256": digest(b["receipt"])}
        f = pair(before,after)
        context = {"synthetic_only": True, "epsg": 3006, "bounds": [100,194,106,200],
                   "before_day": "2025-06-01", "after_day": "2026-06-01",
                   "optical_signal": "fixture_partial_canopy_loss", "treatment_context": "fixture_thinning_indication",
                   "competing_context": "fixture_no_conflict_observed",
                   "track_source": "fixture_height_track_indication", "track_observation_day": "2026-05-01"}
        def pin(fr,ctx):
            return {"synthetic_only": True, "feature_receipt_sha256": digest(fr),
                    "context_sha256": digest(ctx)}
        proof = pin(f,context)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_physical_change_verified", "actual_clearcut_verified",
            "actual_thinning_verified", "actual_cause_verified", "actual_context_verified",
            "actual_track_evidence_verified", "actual_independence_verified", "actual_accuracy_verified",
            "model_evaluation_authorized", "customer_release_authorized"), False))
        clear_after = observation(values(set(range(28))), dates2)
        clear_f = pair(before, clear_after)
        clear_ctx = dict(context, optical_signal="fixture_extensive_loss",
                         treatment_context="fixture_clearcut_indication",
                         track_source="fixture_no_track_indication")
        def check(reason, *, b=after, fr=f, ctx=context, rec=None, label="fixture_indeterminate"):
            if rec is None:
                rec = pin(fr,ctx)
            self.assertEqual(candidate.rehearse_two_class_candidate(before,b,fr,ctx,rec),
                             dict(expected, reason=reason, synthetic_candidate=label))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            # Spy on both real validators: exactly the same observations and feature pin.
            with patch.object(candidate.clearcut, "rehearse_clearcut_candidate",
                              wraps=candidate.clearcut.rehearse_clearcut_candidate) as cc, \
                 patch.object(candidate.thinning, "rehearse_thinning_candidate",
                              wraps=candidate.thinning.rehearse_thinning_candidate) as tc:
                check("fixture_single_candidate_only",label="fixture_thinning_candidate")
                for child in (cc,tc):
                    child.assert_called_once()
                    for actual,wanted in zip(child.call_args.args[:3],(before,after,f)):
                        self.assertIs(actual,wanted)
                self.assertEqual(cc.call_args.args[3]["treatment_context"],"fixture_partial_harvest_indication")
                self.assertEqual(tc.call_args.args[3],context)
                for child in (cc,tc):
                    self.assertEqual(child.call_args.args[4],pin(f,child.call_args.args[3]))
            check("fixture_single_candidate_only",b=clear_after,fr=clear_f,ctx=clear_ctx,
                  label="fixture_clearcut_candidate")
            check("fixture_single_candidate_only",ctx=dict(context,track_source="fixture_orthophoto_track_indication"),
                  label="fixture_thinning_candidate")
            check("fixture_no_coherent_candidate",b=clear_after,fr=clear_f)
            check("fixture_no_coherent_candidate",ctx=clear_ctx)
            check("fixture_no_coherent_candidate",b=clear_after,fr=clear_f,
                  ctx=dict(clear_ctx,track_source="fixture_height_track_indication"))
            for b,fr,ctx in ((after,f,context),(clear_after,clear_f,clear_ctx)):
                for key,vals in (("competing_context",("fixture_storm_conflict","fixture_other_conflict","fixture_unknown")),
                                 ("optical_signal",("fixture_unknown","fixture_mixed")),
                                 ("treatment_context",("fixture_selective_harvest_indication","fixture_unknown","fixture_mixed")),
                                 ("track_source",("fixture_unknown","fixture_conflicting_track_indication"))):
                    for val in vals:
                        check("fixture_context_unresolved",b=b,fr=fr,ctx=dict(ctx,**{key:val}))
                for key,val in (("epsg",4326),("bounds",[101,194,107,200]),
                                ("synthetic_only",1),("optical_signal","real"),
                                ("track_observation_day","2025-02-29")):
                    check("fixture_context_rejected",b=b,fr=fr,ctx=dict(ctx,**{key:val}))
                for key in ctx:
                    missing = dict(ctx)
                    del missing[key]
                    check("fixture_context_rejected",b=b,fr=fr,ctx=missing)
                check("fixture_context_rejected",b=b,fr=fr,ctx=dict(ctx,owner_approved=True))
                for day in ("2025-06-01","2026-06-02"):
                    check("fixture_context_dates_mismatch",b=b,fr=fr,ctx=dict(ctx,track_observation_day=day))
                check("fixture_common_receipt_rejected",b=b,fr=fr,ctx=dict(ctx,track_observation_day="2026-04-01"),
                      rec=pin(fr,ctx))
                for key in proof:
                    rec = pin(fr,ctx)
                    check("fixture_common_receipt_rejected",b=b,fr=fr,ctx=ctx,rec=dict(rec,**{key:"wrong"}))
                    del rec[key]
                    check("fixture_common_receipt_rejected",b=b,fr=fr,ctx=ctx,rec=rec)
                check("fixture_common_receipt_rejected",b=b,fr=fr,ctx=ctx,rec=dict(pin(fr,ctx),owner_approved=True))
            check("fixture_change_features_required",b=clear_after)
            check("fixture_change_features_required",b=dict(after,payload=after["payload"][:-1]))
            unchanged = observation([100]*36,dates2)
            check("fixture_no_coherent_candidate",b=unchanged,fr=pair(before,unchanged))
            masked = observation(values(tracks),dates2,mask=bytes([0]+[1]*35))
            check("fixture_complete_pair_required",b=masked,fr=pair(before,masked))
            mixed_days = dates2.copy()
            mixed_days[0] = "2026-06-02"
            mixed = observation(values(tracks),mixed_days)
            check("fixture_context_dates_mismatch",b=mixed,fr=pair(before,mixed))
            # Inject deliberately impossible child outputs at the interface;
            # verify dual positives never produce a class, and authority drift fails closed.
            cc_positive = {"decision":"HOLD","reason":"synthetic_clearcut_candidate_only",
                           "synthetic_clearcut_candidate":True,"network_requests":0,
                           **dict.fromkeys(("actual_physical_change_verified","actual_clearcut_verified",
                               "actual_cause_verified","actual_context_verified","actual_accuracy_verified",
                               "model_evaluation_authorized","customer_release_authorized"),False)}
            with patch.object(candidate.clearcut,"rehearse_clearcut_candidate",return_value=cc_positive):
                check("fixture_dual_candidate_conflict")
            for bad in (dict(cc_positive,customer_release_authorized=True),
                        dict(cc_positive,network_requests=False),dict(cc_positive,synthetic_clearcut_candidate=1),
                        dict(cc_positive,reason="fixture_context_insufficient"),
                        dict(cc_positive,unexpected=True), {}):
                with patch.object(candidate.clearcut,"rehearse_clearcut_candidate",return_value=bad):
                    check("fixture_child_report_rejected")
            with patch.object(candidate.thinning,"rehearse_thinning_candidate",return_value={}):
                check("fixture_child_report_rejected",b=clear_after,fr=clear_f,ctx=clear_ctx)
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_two_class_candidate_contract"}',b""))

    def exercise_laser_two_class_metric_contract(self):
        import json
        from scripts import sentinel_reference_laser_two_class_metric_contract as metric
        script = pathlib.Path(metric.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "36c26ec27735a9d5e1a86e2ae3a89925f9c5d161860654fbdd39bbac3c493734")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def bind(roster, results):
            r = {"synthetic_only": True, "target": "fixture_explicit_two_class", "roster_sha256": digest(roster)}
            return r, {"synthetic_only": True, "roster_receipt_sha256": digest(r), "results_sha256": digest(results)}
        # Explicit independent invented oracle, not derived from metric constants.
        c,t,a,m,u = ("fixture_clearcut_candidate","fixture_thinning_candidate","fixture_indeterminate",
                     "fixture_missing_prediction","fixture_unsupported_reference")
        cases = [
            ("clearcut",c),("clearcut",t),("clearcut",a),("clearcut",m),
            ("thinning",t),("thinning",c),("thinning",a),("thinning",m),
            ("stable",c),("stable",t),("stable",a),("stable",m),
            ("storm_damage",c),("selective_harvest",t),("partial_harvest",a),
            ("other_change",m),("mixed_change",a),("harvest_unspecified",c),("indeterminate",m),
            ("clearcut",u),("storm_damage",u),("indeterminate",u)]
        roster = [{"group":"fixture_g%02d"%i,"family":"fixture_f%02d"%i,"split":"test",
                   "reference_class":"fixture_"+cls,"support":outcome!=u}
                  for i,(cls,outcome) in enumerate(cases)]
        results = [{"group":"fixture_g%02d"%i,"decision":outcome} for i,(_,outcome) in enumerate(cases)]
        roster += [dict(roster[0],group="fixture_g22",family="fixture_f22",split="train"),
                   dict(roster[4],group="fixture_g23",family="fixture_f23",split="validation")]
        rp,sp = bind(roster,results)
        flags = {"decision":"HOLD","network_requests":0}
        flags.update(dict.fromkeys(("actual_reference_verified","actual_subtype_verified",
            "actual_split_isolation_verified","actual_independence_verified","actual_model_execution_verified",
            "actual_accuracy_verified","actual_scope_or_timing_verified","model_evaluation_authorized",
            "customer_release_authorized"),False))
        def fraction(n,d):
            return {"numerator":n,"denominator":d}
        matrix = {
            "fixture_clearcut":{c:1,t:1,a:1,m:1}, "fixture_thinning":{c:1,t:1,a:1,m:1},
            "fixture_stable":{c:1,t:1,a:1,m:1}, "fixture_storm_damage":{c:1,t:0,a:0,m:0},
            "fixture_selective_harvest":{c:0,t:1,a:0,m:0}, "fixture_partial_harvest":{c:0,t:0,a:1,m:0},
            "fixture_other_change":{c:0,t:0,a:0,m:1}, "fixture_mixed_change":{c:0,t:0,a:1,m:0},
            "fixture_harvest_unspecified":{c:1,t:0,a:0,m:0}, "fixture_indeterminate":{c:0,t:0,a:0,m:1}}
        cm = {"counts":{"tp":1,"fp":2,"tn":2,"fn":1,"positive_abstain":1,
                        "negative_abstain":2,"positive_missing":1,"negative_missing":2},
              "supported_positive_groups":4,"supported_negative_groups":8,
              "decided_known_metrics":{"precision":fraction(1,3),"recall":fraction(1,2),
                                       "specificity":fraction(2,4)},
              "all_supported_positive_recall":fraction(1,4),
              "all_supported_negative_specificity":fraction(2,8),
              "known_candidate_coverage":fraction(6,12)}
        expected = {"roster_groups":24,"non_test_groups":2,"test_groups":22,"supported_test_groups":19,
                    "unsupported_reference_by_class":{k:int(k in ("fixture_clearcut","fixture_storm_damage",
                        "fixture_indeterminate")) for k in matrix},
                    "supported_stratum_groups":{"known":12,"challenge":5,"uncertain":2},
                    "supported_outcome_totals":{c:5,t:4,a:5,m:5},"supported_matrix":matrix,
                    "supported_candidate_coverage":fraction(9,19),"all_test_candidate_coverage":fraction(9,22),
                    "reference_support_coverage":fraction(19,22),
                    "class_metrics":{"fixture_clearcut":cm,"fixture_thinning":cm}}
        def check(reason, *, rows=roster, outcomes=results, r=None, s=None, census=None):
            rr,ss = bind(rows,outcomes)
            out = metric.rehearse_two_class_metrics(rows,rr if r is None else r,outcomes,ss if s is None else s)
            if census is not None:
                self.assertEqual(out,dict(flags,reason=reason,synthetic_metric_consistent=True,
                                          synthetic_metric_census=census))
            else:
                self.assertEqual(out,dict(flags,reason=reason,synthetic_metric_consistent=False,
                                          synthetic_metric_census=None))
        def accepted(rows,outcomes):
            rr,ss = bind(rows,outcomes)
            out = metric.rehearse_two_class_metrics(rows,rr,outcomes,ss)
            self.assertEqual({k:v for k,v in out.items() if k not in ("reason","synthetic_metric_consistent",
                             "synthetic_metric_census")}, flags)
            self.assertIs(out["synthetic_metric_consistent"],True)
            return out["synthetic_metric_census"]
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket","socket.create_connection","socket.getaddrinfo",
                                     "ssl.SSLContext","ssl.create_default_context","builtins.open",
                                     "pathlib.Path.open","subprocess.Popen")]
            check("synthetic_two_class_metric_complete",census=expected)
            check("synthetic_two_class_metric_complete",rows=list(reversed(roster)),
                  outcomes=list(reversed(results)),census=expected)
            # Omission, duplicate or wrong split cannot change a denominator.
            check("fixture_result_count_rejected",outcomes=results[:-1])
            check("fixture_result_scope_rejected",outcomes=results[:-1]+[results[0]])
            check("fixture_result_scope_rejected",outcomes=results[:-1]+[dict(results[-1],group="fixture_g22")])
            for i,outcome in ((0,u),(19,c),(0,"fixture_stable"),(0,"fixture_no_alert"),(0,True)):
                altered = copy.deepcopy(results)
                altered[i]["decision"] = outcome
                check("fixture_result_scope_rejected" if type(outcome) is not str else
                      "fixture_result_disposition_rejected",outcomes=altered)
            check("fixture_result_scope_rejected",outcomes=[dict(results[0],actual=True)]+results[1:])
            check("fixture_duplicate_group",rows=roster+[roster[0]])
            check("fixture_duplicate_family",rows=roster+[dict(roster[0],group="fixture_g24")])
            check("fixture_cross_split_family",rows=roster+[dict(roster[0],group="fixture_g24",split="train")])
            check("fixture_roster_row_rejected",rows=[dict(roster[0],support=1)]+roster[1:])
            check("fixture_roster_row_rejected",rows=[dict(roster[0],reference_class="actual_clearcut")]+roster[1:])
            check("fixture_roster_row_rejected",rows=[dict(roster[0],owner_approved=True)]+roster[1:])
            check("fixture_no_test_groups",rows=roster[-2:],outcomes=[])
            check("fixture_roster_rejected",rows=[],outcomes=[])
            check("fixture_roster_rejected",rows=roster*2)
            altered = [dict(roster[0],reference_class="fixture_thinning")]+roster[1:]
            check("fixture_roster_receipt_rejected",rows=altered,r=rp)
            altered_results = [dict(results[0],decision=t)]+results[1:]
            check("fixture_result_receipt_rejected",outcomes=altered_results,s=sp)
            for rec, key, reason in ((rp,"r","fixture_roster_receipt_rejected"),
                                     (sp,"s","fixture_result_receipt_rejected")):
                for k in rec:
                    check(reason,**{key:dict(rec,**{k:"wrong"})})
                    missing = dict(rec)
                    del missing[k]
                    check(reason,**{key:missing})
                check(reason,**{key:dict(rec,owner_approved=True)})
            # No supported references: denominator retained, no invented rates.
            lone = accepted([roster[19]],[results[19]])
            self.assertEqual((lone["test_groups"],lone["supported_test_groups"],
                              lone["supported_candidate_coverage"],lone["all_test_candidate_coverage"]),
                             (1,0,None,fraction(0,1)))
            for value in lone["class_metrics"].values():
                self.assertEqual(value["decided_known_metrics"],{"precision":None,"recall":None,"specificity":None})
                self.assertIsNone(value["all_supported_positive_recall"])
            for index in (2,3):  # abstention and missing remain distinct, both count in full recall
                one = accepted([roster[index]],[results[index]])["class_metrics"]["fixture_clearcut"]
                self.assertEqual(one["all_supported_positive_recall"],fraction(0,1))
                self.assertIsNone(one["decided_known_metrics"]["recall"])
                self.assertEqual((one["counts"]["positive_abstain"],one["counts"]["positive_missing"]),
                                 (int(index==2),int(index==3)))
            # Asymmetric known-truth subset distinguishes class denominators.
            ids = (0,1,4,8)
            asym = accepted([roster[i] for i in ids],[results[i] for i in ids])["class_metrics"]
            self.assertEqual(asym["fixture_clearcut"]["counts"],
                             dict(tp=1,fp=1,tn=1,fn=1,positive_abstain=0,negative_abstain=0,
                                  positive_missing=0,negative_missing=0))
            self.assertEqual(asym["fixture_thinning"]["counts"],
                             dict(tp=1,fp=1,tn=2,fn=0,positive_abstain=0,negative_abstain=0,
                                  positive_missing=0,negative_missing=0))
            self.assertEqual(asym["fixture_clearcut"]["all_supported_positive_recall"],fraction(1,2))
            self.assertEqual(asym["fixture_thinning"]["all_supported_positive_recall"],fraction(1,1))
            # Challenge-only candidate is not a known-reference false positive.
            challenge = accepted([roster[12]],[results[12]])
            self.assertEqual(challenge["supported_matrix"]["fixture_storm_damage"][c],1)
            self.assertEqual(challenge["class_metrics"]["fixture_clearcut"]["counts"]["fp"],0)
            self.assertIsNone(challenge["class_metrics"]["fixture_clearcut"]["decided_known_metrics"]["precision"])
            for guard in guards:
                guard.assert_not_called()
        for args in ([],["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_two_class_metric_contract"}',b""))

    def exercise_laser_calibration_holdout_contract(self):
        import json
        from scripts import sentinel_reference_laser_calibration_holdout_contract as held
        from scripts import sentinel_reference_laser_two_class_candidate_contract as candidate
        from scripts import sentinel_reference_laser_two_class_metric_contract as metric
        script = pathlib.Path(held.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "c1c9cee0d5b6ad675b2424da9caa5137c10c8b89462f7bf4db1ff2ccfadc03de")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        policy = {"synthetic_only":True,"policy_id":"fixture_unfitted_two_class",
                  "candidate_contract_sha256":hashlib.sha256(pathlib.Path(candidate.__file__).read_bytes()).hexdigest(),
                  "metric_contract_sha256":hashlib.sha256(pathlib.Path(metric.__file__).read_bytes()).hexdigest()}
        classes = ("clearcut","thinning","stable","clearcut","thinning","stable",
                   "storm_damage","selective_harvest","mixed_change","indeterminate")
        rows,labels = [],[]
        for i,cls in enumerate(classes):
            year = "2025" if i<3 else "2026"
            rows.append({"group":"fixture_g%02d"%i,"family":"fixture_f%02d"%i,
                         "split":"calibration" if i<3 else "holdout","bounds":[i*10,0,i*10+4,4],
                         "before_day":year+"-01-01","after_day":year+"-06-01",
                         "input_lineages":["fixture_l%02d"%i]})
            labels.append({"group":"fixture_g%02d"%i,"reference_class":"fixture_"+cls,"support":i!=9,
                           "source_kind":"fixture_field_reference" if i!=9 else "fixture_missing",
                           "label_id":"fixture_label%02d"%i if i!=9 else None,
                           "reference_lineage":"fixture_l%02d"%(20+i) if i!=9 else None,
                           "observation_day":year+"-05-01" if i!=9 else None})
        def bind(roster,refs,p=policy):
            rr = {"synthetic_only":True,"roster_sha256":digest(roster)}
            lr = {"synthetic_only":True,"roster_receipt_sha256":digest(rr),"labels_sha256":digest(refs)}
            by_group = {x["group"]:x for x in refs}
            cal = [x for x in roster if x["split"]=="calibration"]
            test = [x for x in roster if x["split"]=="holdout"]
            cr = {"synthetic_only":True,"policy_sha256":digest(p),"calibration_roster_sha256":digest(cal),
                  "calibration_labels_sha256":digest([by_group[x["group"]] for x in cal if x["group"] in by_group])}
            hr = {"synthetic_only":True,"calibration_receipt_sha256":digest(cr),
                  "roster_receipt_sha256":digest(rr),"label_receipt_sha256":digest(lr),
                  "holdout_roster_sha256":digest(test),
                  "holdout_labels_sha256":digest([by_group[x["group"]] for x in test if x["group"] in by_group])}
            return rr,lr,cr,hr
        rr,lr,cr,hr = bind(rows,labels)
        base = {"decision":"HOLD","network_requests":0}
        base.update(dict.fromkeys(("actual_reference_verified","actual_independence_verified",
                     "actual_spatial_split_verified","actual_temporal_split_verified","actual_policy_frozen_verified",
                     "actual_calibration_verified","actual_accuracy_verified","model_evaluation_authorized",
                     "customer_release_authorized"),False))
        all_classes = ("clearcut","thinning","stable","storm_damage","selective_harvest","partial_harvest",
                       "other_change","mixed_change","harvest_unspecified","indeterminate")
        expected = {"roster_groups":10,"split_groups":{"calibration":3,"holdout":7},
                    "supported_reference_counts":{
                        "calibration":{"fixture_"+k:int(k in classes[:3]) for k in all_classes},
                        "holdout":{"fixture_"+k:int(k in classes[3:9]) for k in all_classes}},
                    "unsupported_reference_groups":{"calibration":0,"holdout":1},
                    "distinct_label_artifacts":9,"distinct_input_lineages":10,"distinct_reference_lineages":9}
        def check(reason, *, roster=rows, refs=labels, p=policy, pins=None, census=None):
            # Reject malformed inputs before pin validation; use original pins
            # when the test intentionally makes projection construction impossible.
            rp,lp,cp,hp = bind(roster,refs,p) if pins is None else pins
            out = held.rehearse_calibration_holdout(roster,rp,refs,lp,p,cp,hp)
            self.assertEqual(out,dict(base,reason=reason,synthetic_holdout_consistent=census is not None,
                                      synthetic_holdout_census=census))
        def edit(items,index,**kw):
            other = copy.deepcopy(items)
            other[index].update(kw)
            return other
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket","socket.create_connection","socket.getaddrinfo",
                                     "ssl.SSLContext","ssl.create_default_context","builtins.open",
                                     "pathlib.Path.open","subprocess.Popen")]
            check("synthetic_holdout_custody_complete",census=expected)
            check("synthetic_holdout_custody_complete",roster=list(reversed(rows)),
                  refs=list(reversed(labels)),census=expected)
            check("synthetic_holdout_custody_complete",refs=edit(labels,4,source_kind="fixture_separate_orthophoto_reference"),
                  census=expected)
            for bounds in ([0,0,4,4],[4,0,8,4],[2,2,6,6]):
                check("fixture_spatial_split_overlap",roster=edit(rows,3,bounds=bounds))
            for bounds in ([0,0,4,4],[4,0,8,4],[2,2,6,6]):
                check("fixture_within_split_area_overlap",roster=edit(rows,1,bounds=bounds))
            for day in ("2025-06-01","2025-05-31"):
                check("fixture_temporal_split_overlap",roster=edit(rows,3,before_day=day))
            check("fixture_cross_split_family",roster=edit(rows,3,family=rows[0]["family"]))
            check("fixture_duplicate_family",roster=edit(rows,1,family=rows[0]["family"]))
            check("fixture_duplicate_group",roster=edit(rows,3,group=rows[0]["group"]))
            check("fixture_cross_split_input_lineage",roster=edit(rows,3,input_lineages=rows[0]["input_lineages"]))
            for changes in ({"bounds":[0,0,0,4]},{"bounds":[False,0,4,4]},{"bounds":[0,0,5000,4]},
                            {"before_day":"2025-02-29"},{"before_day":"2025-06-01"},
                            {"input_lineages":["fixture_l01","fixture_l01"]},{"input_lineages":["actual_data"]},
                            {"owner_approved":True}):
                check("fixture_roster_row_rejected",roster=edit(rows,0,**changes))
            check("fixture_missing_split",roster=rows[:3],refs=labels[:3])
            check("fixture_label_count_rejected",refs=labels[:-1])
            check("fixture_label_scope_rejected",refs=edit(labels,3,group=labels[0]["group"]))
            check("fixture_label_scope_rejected",refs=edit(labels,0,support=1))
            check("fixture_label_scope_rejected",refs=edit(labels,0,owner_approved=True))
            check("fixture_duplicate_label_artifact",refs=edit(labels,3,label_id=labels[0]["label_id"]))
            check("fixture_reference_input_lineage_overlap",refs=edit(labels,0,reference_lineage="fixture_l03"))
            check("fixture_reference_input_lineage_overlap",refs=edit(labels,3,reference_lineage="fixture_l03"))
            check("fixture_cross_split_reference_lineage",refs=edit(labels,3,reference_lineage=labels[0]["reference_lineage"]))
            for changes in ({"source_kind":"fixture_height_input"},{"observation_day":"2025-01-01"},
                            {"observation_day":"2025-06-02"},{"label_id":None}):
                check("fixture_reference_context_rejected",refs=edit(labels,0,**changes))
            check("fixture_unsupported_label_rejected",refs=edit(labels,9,reference_class="fixture_clearcut"))
            check("fixture_unsupported_label_rejected",refs=edit(labels,9,label_id="fixture_label09"))
            for index in (0,1,2,3,4,5,6,7,8):
                check("fixture_reference_strata_missing",refs=edit(labels,index,reference_class="fixture_indeterminate"))
            check("fixture_policy_rejected",p=dict(policy,threshold=0.9))
            check("fixture_policy_rejected",p=dict(policy,policy_id="actual_fitted"))
            for i,(pin,reason) in enumerate(zip((rr,lr,cr,hr),("fixture_roster_receipt_rejected",
                    "fixture_label_receipt_rejected","fixture_calibration_receipt_rejected","fixture_holdout_receipt_rejected"))):
                for key in pin:
                    for wrong in (dict(pin,**{key:"wrong"}),{k:v for k,v in pin.items() if k!=key}):
                        altered = [rr,lr,cr,hr]
                        altered[i] = wrong
                        check(reason,pins=altered)
                altered = [rr,lr,cr,hr]
                altered[i] = dict(pin,owner_approved=True)
                check(reason,pins=altered)
            # Changing holdout metadata cannot change the calibration-only pin,
            # but its stale holdout pin must fail even with updated full pins.
            changed = edit(labels,7,source_kind="fixture_separate_orthophoto_reference")
            nr,nl,nc,nh = bind(rows,changed)
            self.assertEqual(nc,cr)
            self.assertNotEqual(nh,hr)
            check("fixture_holdout_receipt_rejected",refs=changed,pins=(nr,nl,nc,hr))
            check("synthetic_holdout_custody_complete",refs=changed,census=expected)
            changed = edit(labels,0,source_kind="fixture_separate_orthophoto_reference")
            nr,nl,nc,nh = bind(rows,changed)
            self.assertNotEqual(nc,cr)
            check("fixture_calibration_receipt_rejected",refs=changed,pins=(nr,nl,cr,nh))
            # Whole-roster or holdout-selected data cannot masquerade as calibration.
            check("fixture_calibration_receipt_rejected",pins=(rr,lr,dict(cr,calibration_roster_sha256=digest(rows)),hr))
            for guard in guards:
                guard.assert_not_called()
        for args in ([],["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_calibration_holdout_contract"}',b""))

        self.exercise_laser_holdout_metric_contract(rows, labels, policy, bind, digest)

    def exercise_laser_holdout_metric_contract(self, rows, labels, policy, bind, digest):
        from scripts import sentinel_reference_laser_holdout_metric_contract as bridge
        script = pathlib.Path(bridge.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "95af3f280a9e96a54c395582c4d338b63e8dcf4003edadffe8e5eae385560900")
        rr,lr,cr,hr = bind(rows,labels)
        outcomes = [
            {"group":"fixture_g03","decision":"fixture_clearcut_candidate"},
            {"group":"fixture_g04","decision":"fixture_thinning_candidate"},
            {"group":"fixture_g05","decision":"fixture_clearcut_candidate"},
            {"group":"fixture_g06","decision":"fixture_indeterminate"},
            {"group":"fixture_g07","decision":"fixture_missing_prediction"},
            {"group":"fixture_g08","decision":"fixture_thinning_candidate"},
            {"group":"fixture_g09","decision":"fixture_unsupported_reference"},
        ]
        def pin(roster,refs,holdout,results):
            by_group = {x["group"]:x for x in refs}
            projection = [{"group":r["group"],"family":r["family"],
                           "split":"test" if r["split"]=="holdout" else "validation",
                           "reference_class":by_group[r["group"]]["reference_class"],
                           "support":by_group[r["group"]]["support"]} for r in roster]
            mp = {"synthetic_only":True,"target":"fixture_explicit_two_class",
                  "roster_sha256":digest(projection)}
            rp = {"synthetic_only":True,"roster_receipt_sha256":digest(mp),"results_sha256":digest(results)}
            return {"synthetic_only":True,"holdout_receipt_sha256":digest(holdout),
                    "metric_result_receipt_sha256":digest(rp)}
        expected_pin = pin(rows,labels,hr,outcomes)
        def run(results=outcomes, receipt=expected_pin, roster=rows, refs=labels, pins=None):
            rp,lp,cp,hp = (rr,lr,cr,hr) if pins is None else pins
            report = bridge.rehearse_holdout_metrics(roster,rp,refs,lp,policy,cp,hp,results,receipt)
            self.assertEqual(report["decision"],"HOLD")
            self.assertEqual(report["network_requests"],0)
            for k,v in report.items():
                if k.startswith("actual_") or k.endswith("_authorized"):
                    self.assertIs(v,False)
            return report
        def reject(reason, **kwargs):
            report = run(**kwargs)
            self.assertEqual(report["reason"],reason)
            self.assertIs(report["synthetic_holdout_metric_consistent"],False)
            self.assertIsNone(report["synthetic_holdout_metric_census"])
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket","socket.create_connection","socket.getaddrinfo",
                                     "ssl.SSLContext","ssl.create_default_context","builtins.open",
                                     "pathlib.Path.open","subprocess.Popen")]
            report = run()
            self.assertEqual(report["reason"],"synthetic_holdout_metric_complete")
            self.assertIs(report["synthetic_holdout_metric_consistent"],True)
            census = report["synthetic_holdout_metric_census"]
            for key in ("holdout_receipt_sha256","metric_result_receipt_sha256"):
                self.assertEqual(census[key],expected_pin[key])
            m = census["holdout_metrics"]
            self.assertEqual((m["roster_groups"],m["non_test_groups"],m["test_groups"],m["supported_test_groups"]),
                             (10,3,7,6))
            self.assertEqual(m["unsupported_reference_by_class"]["fixture_indeterminate"],1)
            self.assertEqual(m["supported_stratum_groups"],{"known":3,"challenge":3,"uncertain":0})
            self.assertEqual(m["supported_outcome_totals"],{"fixture_clearcut_candidate":2,
                "fixture_thinning_candidate":2,"fixture_indeterminate":1,"fixture_missing_prediction":1})
            self.assertEqual(m["all_test_candidate_coverage"],{"numerator":4,"denominator":7})
            self.assertEqual(m["class_metrics"]["fixture_clearcut"]["counts"],
                             {"tp":1,"fp":1,"tn":1,"fn":0,"positive_abstain":0,
                              "negative_abstain":0,"positive_missing":0,"negative_missing":0})
            self.assertEqual(m["class_metrics"]["fixture_thinning"]["all_supported_negative_specificity"],
                             {"numerator":2,"denominator":2})
            reordered = list(reversed(outcomes))
            self.assertEqual(run(results=reordered,receipt=pin(rows,labels,hr,reordered))
                             ["synthetic_holdout_metric_census"]["holdout_metrics"],m)
            reject("fixture_holdout_metric_receipt_rejected",results=reordered)
            for key in expected_pin:
                reject("fixture_holdout_metric_receipt_rejected",receipt=dict(expected_pin,**{key:"wrong"}))
            reject("fixture_holdout_metric_receipt_rejected",receipt=dict(expected_pin,owner_approved=True))
            for invalid in (outcomes[:-1],outcomes+[outcomes[0]],None,
                            [dict(outcomes[0],decision=[]),*outcomes[1:]],
                            [dict(outcomes[0],owner_approved=True),*outcomes[1:]]):
                reject("fixture_holdout_results_rejected",results=invalid)
            for group,decision in (("fixture_g00","fixture_clearcut_candidate"),
                                   ("fixture_g04","fixture_clearcut_candidate"),
                                   ("fixture_g03","fixture_unsupported_reference")):
                changed = [dict(group=group,decision=decision),*outcomes[1:]]
                reject("fixture_holdout_metric_rejected",results=changed,
                       receipt=pin(rows,labels,hr,changed))
            changed = outcomes[:-1]+[dict(outcomes[-1],decision="fixture_indeterminate")]
            reject("fixture_holdout_metric_rejected",results=changed,receipt=pin(rows,labels,hr,changed))
            refs = copy.deepcopy(labels)
            refs[3]["source_kind"] = "fixture_separate_orthophoto_reference"
            new_pins = bind(rows,refs)
            reject("fixture_holdout_metric_receipt_rejected",refs=refs,pins=new_pins)
            reject("fixture_holdout_custody_rejected",refs=refs)
            self.assertEqual(run(refs=refs,pins=new_pins,receipt=pin(rows,refs,new_pins[-1],outcomes))
                             ["synthetic_holdout_metric_census"]["holdout_metrics"],m)
            for guard in guards:
                guard.assert_not_called()
        for args in ([],["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_holdout_metric_contract"}',b""))

        self.exercise_laser_holdout_candidate_contract(rows, labels, policy, bind, digest)

    def exercise_laser_holdout_candidate_contract(self, rows, labels, policy, bind, digest):
        import struct
        from scripts import sentinel_reference_laser_holdout_candidate_contract as replay
        script = pathlib.Path(replay.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "feafff3f45e9ee797615bc9479a0216f1acf1aad179ca519975ae377351fd415")
        # Six-by-six invented grids allow actual child-policy replay, not injected decisions.
        rows = copy.deepcopy(rows)
        for r in rows:
            x,y,_,_ = r["bounds"]
            r["bounds"] = [x,y,x+6,y+6]
        rr,lr,cr,hr = bind(rows,labels)
        def observation(row, kind):
            x,y,e,n = row["bounds"]
            header = {"synthetic_only":True,"product":"fixture_laser_skog",
                      "format":"fixture_normalized_g3_cog_header","epsg":3006,
                      "pixel_type":"signed_int16_le","unit":"dm","band_count":1,
                      "mask_semantics":"fixture_0_invalid_1_valid","width":6,"height":6,
                      "transform":[x,1,0,n,0,-1],"bounds":[x,y,e,n]}
            def obs(values, day):
                payload = struct.pack("<"+"h"*36,*values)
                mask = bytes([1])*36
                rp = {"synthetic_only":True,"header_sha256":digest(header),
                      "samples_sha256":hashlib.sha256(payload).hexdigest(),
                      "mask_sha256":hashlib.sha256(mask).hexdigest()}
                associations = [{"cell":"fixture_index_a","acquisition_day":day} for _ in values]
                index = [{"cell":"fixture_index_a","scan_days":[day]}]
                sp = {"synthetic_only":True,"raster_receipt_sha256":digest(rp),
                      "index_rows_sha256":digest(index),"associations_sha256":digest(associations)}
                return {"header":header,"payload":payload,"mask":mask,"raster_receipt":rp,
                        "index_rows":index,"associations":associations,"receipt":sp}
            a = obs([100]*36,row["before_day"])
            losses = set(range(28)) if kind=="clearcut" else {7,10,13,16,19,22,25,28}
            b = obs([20 if i in losses else 100 for i in range(36)],row["after_day"])
            fr = {"synthetic_only":True,"before_scan_receipt_sha256":digest(a["receipt"]),
                  "after_scan_receipt_sha256":digest(b["receipt"])}
            context = {"synthetic_only":True,"epsg":3006,"bounds":row["bounds"],
                       "before_day":row["before_day"],"after_day":row["after_day"],
                       "optical_signal":"fixture_extensive_loss" if kind=="clearcut" else "fixture_partial_canopy_loss",
                       "treatment_context":"fixture_clearcut_indication" if kind=="clearcut" else "fixture_thinning_indication",
                       "competing_context":"fixture_storm_conflict" if kind=="abstain" else "fixture_no_conflict_observed",
                       "track_source":"fixture_no_track_indication" if kind=="clearcut" else "fixture_height_track_indication",
                       "track_observation_day":row["after_day"]}
            return {"before":a,"after":b,"feature_receipt":fr,"context":context,
                    "receipt":{"synthetic_only":True,"feature_receipt_sha256":digest(fr),
                               "context_sha256":digest(context)}}
        kinds = ["clearcut","thinning","clearcut","abstain",None,"thinning","clearcut"]
        items = [{"group":r["group"],"input_lineages":r["input_lineages"],
                  "observation":observation(r,k) if k is not None else None}
                 for r,k in zip(rows[3:],kinds)]
        def input_pin(batch, r=rows, hp=hr):
            by_group = {row["group"]:row for row in r}
            manifest = [{"group":x["group"],"group_scope_sha256":digest(by_group[x["group"]]),
                         "candidate_receipt_sha256":digest(x["observation"]["receipt"])
                         if x["observation"] is not None else None} for x in batch]
            return {"synthetic_only":True,"policy_sha256":digest(policy),
                    "holdout_roster_sha256":hp["holdout_roster_sha256"],
                    "input_manifest_sha256":digest(sorted(manifest,key=lambda x:x["group"]))}
        ip = input_pin(items)
        expected = [{"group":r["group"],"decision":d} for r,d in zip(rows[3:],
            ["fixture_clearcut_candidate","fixture_thinning_candidate","fixture_clearcut_candidate",
             "fixture_indeterminate","fixture_missing_prediction","fixture_thinning_candidate",
             "fixture_clearcut_candidate"])]
        def run(batch=items, pin=ip, refs=labels, pins=None):
            rp,lp,cp,hp = (rr,lr,cr,hr) if pins is None else pins
            report = replay.rehearse_holdout_candidates(rows,rp,refs,lp,policy,cp,hp,batch,pin)
            self.assertEqual(report["decision"],"HOLD")
            self.assertEqual(report["network_requests"],0)
            for k,v in report.items():
                if k.startswith("actual_") or k.endswith("_authorized"):
                    self.assertIs(v,False)
            return report
        def reject(reason, **kwargs):
            report = run(**kwargs)
            self.assertEqual(report["reason"],reason)
            self.assertIs(report["synthetic_holdout_candidate_consistent"],False)
            self.assertIsNone(report["synthetic_holdout_candidate_census"])
        def changed(i, **kw):
            other = copy.deepcopy(items)
            other[i].update(kw)
            return other
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket","socket.create_connection","socket.getaddrinfo",
                                     "ssl.SSLContext","ssl.create_default_context","builtins.open",
                                     "pathlib.Path.open","subprocess.Popen")]
            result = run()
            self.assertEqual(result["reason"],"synthetic_holdout_candidate_complete")
            self.assertIs(result["synthetic_holdout_candidate_consistent"],True)
            census = result["synthetic_holdout_candidate_census"]
            self.assertEqual(census["input_receipt_sha256"],digest(ip))
            self.assertEqual(census["prediction_rows_sha256"],digest(expected))
            self.assertEqual(census["prediction_counts"],{"fixture_clearcut_candidate":3,
                "fixture_thinning_candidate":2,"fixture_indeterminate":1,"fixture_missing_prediction":1})
            m = census["metric_census"]["holdout_metrics"]
            self.assertEqual(m["all_test_candidate_coverage"],{"numerator":4,"denominator":7})
            self.assertEqual(m["supported_test_groups"],6)
            self.assertEqual(run(batch=list(reversed(items))),result)
            # Changing labels alone cannot change prediction identity or input seal.
            refs = copy.deepcopy(labels)
            refs[9].update(support=True,source_kind="fixture_field_reference",
                           label_id="fixture_label09",reference_lineage="fixture_l29",
                           observation_day=rows[9]["after_day"])
            rejoined = run(refs=refs,pins=bind(rows,refs))["synthetic_holdout_candidate_census"]
            self.assertEqual(rejoined["prediction_rows_sha256"],census["prediction_rows_sha256"])
            self.assertEqual(rejoined["input_receipt_sha256"],census["input_receipt_sha256"])
            self.assertEqual(rejoined["metric_census"]["holdout_metrics"]["all_test_candidate_coverage"],
                             {"numerator":5,"denominator":7})
            reject("fixture_holdout_custody_rejected",refs=refs)
            for key in ip:
                reject("fixture_candidate_input_receipt_rejected",pin=dict(ip,**{key:"wrong"}))
            reject("fixture_candidate_input_receipt_rejected",pin=dict(ip,owner_approved=True))
            reject("fixture_candidate_item_count_rejected",batch=items[:-1])
            reject("fixture_candidate_item_scope_rejected",batch=changed(0,group=rows[0]["group"]))
            reject("fixture_candidate_item_scope_rejected",batch=changed(0,group=items[1]["group"],input_lineages=items[1]["input_lineages"]))
            reject("fixture_candidate_item_scope_rejected",batch=changed(0,decision="fixture_clearcut_candidate"))
            reject("fixture_candidate_lineage_rejected",batch=changed(0,input_lineages=rows[0]["input_lineages"]))
            reject("fixture_candidate_observation_rejected",batch=changed(0,observation={}))
            # Valid replay from another group, re-sealed under this group, is still rejected.
            wrong = changed(0,observation=items[1]["observation"])
            reject("fixture_candidate_input_receipt_rejected",batch=wrong)
            reject("fixture_candidate_group_binding_rejected",batch=wrong,pin=input_pin(wrong))
            wrong_day = dict(rows[3],before_day="2026-02-01")
            wrong = changed(0,observation=observation(wrong_day,"clearcut"))
            reject("fixture_candidate_group_binding_rejected",batch=wrong,pin=input_pin(wrong))
            bad = copy.deepcopy(items)
            bad[0]["observation"]["before"]["payload"] = b""
            reject("fixture_candidate_replay_rejected",batch=bad)
            bad = copy.deepcopy(items)
            bad[0]["observation"]["context"]["track_observation_day"] = "2026-06-02"
            bad[0]["observation"]["receipt"]["context_sha256"] = digest(bad[0]["observation"]["context"])
            reject("fixture_candidate_replay_rejected",batch=bad,pin=input_pin(bad))
            missing = changed(0,observation=None)
            reject("fixture_candidate_input_receipt_rejected",batch=missing)
            self.assertEqual(run(batch=missing,pin=input_pin(missing))["synthetic_holdout_candidate_census"]
                             ["prediction_counts"]["fixture_missing_prediction"],2)
            with patch.object(replay.candidate,"rehearse_two_class_candidate",return_value={}):
                reject("fixture_candidate_replay_rejected")
            for guard in guards:
                guard.assert_not_called()
        for args in ([],["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_holdout_candidate_contract"}',b""))

    def exercise_laser_map_projection_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_map_projection_contract as project
        script = pathlib.Path(project.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "f9bde8082d18a7888d58b5e1b06ec590758ef1b40e6ecd2238063239dc43265e")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 6, "height": 6,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 194, 106, 200]}
        def observation(values, days, mask=bytes([1])*36):
            payload = struct.pack("<" + "h"*len(values), *values)
            r = {"synthetic_only": True, "header_sha256": digest(header),
                 "samples_sha256": sha(payload), "mask_sha256": sha(mask)}
            links = [{"cell": "fixture_index_a", "acquisition_day": d}
                     if m and v >= 5 else None for v,d,m in zip(values,days,mask)]
            index = [{"cell": "fixture_index_a",
                      "scan_days": sorted({a["acquisition_day"] for a in links if a is not None})}]
            r2 = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                  "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
            return {"header": header, "payload": payload, "mask": mask, "raster_receipt": r,
                    "index_rows": index, "associations": links, "receipt": r2}
        dates1, dates2 = ["2025-06-01"]*36, ["2026-06-01"]*36
        before = observation([100]*36, dates1)
        # 8 losses in columns 1 and 4, rows 1..4; 28 retained.
        tracks = {7,10,13,16,19,22,25,28}
        def values(indices, gap=20, retained=100):
            return [gap if i in indices else retained for i in range(36)]
        after = observation(values(tracks), dates2)
        def pair(a,b):
            return {"synthetic_only": True, "before_scan_receipt_sha256": digest(a["receipt"]),
                    "after_scan_receipt_sha256": digest(b["receipt"])}
        f = pair(before,after)
        context = {"synthetic_only": True, "epsg": 3006, "bounds": [100,194,106,200],
                   "before_day": "2025-06-01", "after_day": "2026-06-01",
                   "optical_signal": "fixture_partial_canopy_loss", "treatment_context": "fixture_thinning_indication",
                   "competing_context": "fixture_no_conflict_observed",
                   "track_source": "fixture_height_track_indication", "track_observation_day": "2026-05-01"}
        def pin(fr,ctx):
            return {"synthetic_only": True, "feature_receipt_sha256": digest(fr),
                    "context_sha256": digest(ctx)}
        proof = pin(f,context)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_physical_change_verified", "actual_clearcut_verified",
            "actual_thinning_verified", "actual_cause_verified", "actual_context_verified",
            "actual_track_evidence_verified", "actual_independence_verified", "actual_accuracy_verified",
            "model_evaluation_authorized", "customer_release_authorized"), False))
        clear_after = observation(values(set(range(28))), dates2)
        clear_f = pair(before, clear_after)
        clear_ctx = dict(context, optical_signal="fixture_extensive_loss",
                         treatment_context="fixture_clearcut_indication",
                         track_source="fixture_no_track_indication")
        request = {"synthetic_only":True,"view":"fixture_internal_map_review","cell":"fixture_cell00"}
        flags = {"decision":"HOLD","network_requests":0,"customer_map_payload":None,"customer_feed_payload":None}
        flags.update(dict.fromkeys(("actual_geometry_verified","actual_change_verified","actual_class_verified",
                                   "actual_event_date_verified","actual_quality_verified","actual_rights_verified",
                                   "customer_release_authorized"),False))
        def candidate_result(label,reason):
            return dict(expected,synthetic_candidate=label,reason=reason)
        def project_pin(fr,rec,req,label,reason):
            return {"synthetic_only":True,"request_sha256":digest(req),"feature_receipt_sha256":digest(fr),
                    "common_receipt_sha256":digest(rec),"candidate_result_sha256":digest(candidate_result(label,reason))}
        thin = "fixture_thinning_candidate"
        clear = "fixture_clearcut_candidate"
        uncertain = "fixture_indeterminate"
        positive = "fixture_single_candidate_only"
        no_coherent = "fixture_no_coherent_candidate"
        unresolved = "fixture_context_unresolved"
        default_pin = project_pin(f,proof,request,thin,positive)
        def preview(label,reason,n,rec,req):
            category = {thin:"fixture_review_thinning_candidate",clear:"fixture_review_clearcut_candidate",
                        uncertain:"fixture_review_indeterminate"}[label]
            return {"synthetic_only":True,"view":"fixture_internal_map_review",
                    "preview_ref":"fixture_preview_"+digest(rec),"cell":req["cell"],"category":category,
                    "candidate_state":label,"candidate_reason":reason,
                    "local_extent":{"frame":"fixture_pixel_grid","bounds":[0,0,6,6],
                                    "role":"fixture_observation_support_not_change_footprint"},
                    "observation_period":{"before_day":"2025-06-01","after_day":"2026-06-01","treatment_date":None},
                    "quality":{"total_pixels":36,"usable_ordered_pixels":36,"loss_pixels":n,
                               "equal_pixels":36-n,"gain_pixels":0,"large_loss_pixels":n,"calibrated_confidence":None},
                    "projection_receipt_sha256":digest(rec),"customer_visibility":"not_assessed","rights_evidence_ref":None}
        def check(reason, *, b=after,fr=f,ctx=context,common=None,req=request,rec=None,
                  label=thin,candidate_reason=positive,n=None):
            if common is None:
                common = pin(fr,ctx)
            if rec is None:
                rec = project_pin(fr,common,req,label,candidate_reason)
            wanted = None if n is None else preview(label,candidate_reason,n,rec,req)
            self.assertEqual(project.rehearse_map_projection(before,b,fr,ctx,common,req,rec),
                             dict(flags,reason=reason,synthetic_preview_consistent=wanted is not None,
                                  synthetic_internal_preview=wanted))
        success = "synthetic_internal_map_preview_complete"
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket","socket.create_connection","socket.getaddrinfo",
                                     "ssl.SSLContext","ssl.create_default_context","builtins.open",
                                     "pathlib.Path.open","subprocess.Popen")]
            # Independent result and coverage oracle; exact objects go to actual arbitration.
            with patch.object(project.candidate,"rehearse_two_class_candidate",
                              wraps=project.candidate.rehearse_two_class_candidate) as spy:
                check(success,n=8)
                spy.assert_called_once()
                for actual,wanted in zip(spy.call_args.args,(before,after,f,context,proof)):
                    self.assertEqual(actual,wanted)
            check(success,b=clear_after,fr=clear_f,ctx=clear_ctx,label=clear,n=28)
            for ctx in (dict(context,competing_context="fixture_storm_conflict"),
                        dict(context,treatment_context="fixture_selective_harvest_indication"),
                        dict(context,optical_signal="fixture_mixed"),
                        dict(context,track_source="fixture_unknown")):
                check(success,ctx=ctx,label=uncertain,candidate_reason=unresolved,n=8)
            unchanged = observation([100]*36,dates2)
            check(success,b=unchanged,fr=pair(before,unchanged),label=uncertain,
                  candidate_reason=no_coherent,n=0)
            check(success,ctx=clear_ctx,label=uncertain,candidate_reason=no_coherent,n=8)
            req = dict(request,cell="fixture_cell01")
            check(success,req=req,n=8)
            check("fixture_projection_receipt_rejected",req=req,rec=default_pin)
            # Changing context or paired bytes with coherent pins requires a new projection receipt.
            ctx = dict(context,track_source="fixture_orthophoto_track_indication")
            check("fixture_projection_receipt_rejected",ctx=ctx,rec=default_pin)
            check("fixture_projection_receipt_rejected",b=clear_after,fr=clear_f,ctx=clear_ctx,rec=default_pin)
            for req in (dict(request,view="customer_map"),dict(request,cell="real_parcel"),
                        dict(request,synthetic_only=1),dict(request,customer_release_authorized=True),
                        dict(request,geometry={"type":"Polygon"}),{}):
                with patch.object(project.candidate,"rehearse_two_class_candidate",
                                  side_effect=AssertionError("wrong view must not evaluate")) as spy:
                    check("fixture_review_request_rejected",req=req)
                    spy.assert_not_called()
            for k in default_pin:
                check("fixture_projection_receipt_rejected",rec=dict(default_pin,**{k:"wrong"}))
                check("fixture_projection_receipt_rejected",rec={p:v for p,v in default_pin.items() if p!=k})
            check("fixture_projection_receipt_rejected",rec=dict(default_pin,customer_visibility="approved"))
            check("fixture_review_evidence_required",ctx=dict(context,bounds=[0,0,6,6]))
            check("fixture_review_evidence_required",ctx=dict(context,after_day="2026-06-02"))
            check("fixture_review_evidence_required",ctx=dict(context,track_source="fixture_orthophoto_track_indication"),
                  common=proof)
            check("fixture_review_evidence_required",b=clear_after)
            masked = observation(values(tracks),dates2,mask=bytes([0]+[1]*35))
            check("fixture_review_evidence_required",b=masked,fr=pair(before,masked))
            good = candidate_result(thin,positive)
            for bad in (dict(good,customer_release_authorized=True),dict(good,actual_accuracy_verified=True),
                        dict(good,network_requests=False),dict(good,synthetic_candidate="fixture_stable"),
                        dict(good,reason=no_coherent),dict(good,unexpected=True),{}):
                with patch.object(project.candidate,"rehearse_two_class_candidate",return_value=bad):
                    check("fixture_candidate_report_rejected")
            with patch.object(project.candidate,"rehearse_two_class_candidate",
                              return_value=candidate_result(uncertain,"fixture_dual_candidate_conflict")):
                check("fixture_review_evidence_required")
            # Isolate output-schema guards from arbitration for impossible injected reports.
            quality = project.features.rehearse_change_features(before,after,f)
            for bad in (dict(quality,customer_release_authorized=True),
                        dict(quality,synthetic_change_features=dict(quality["synthetic_change_features"],loss_pixels=9)),
                        dict(quality,synthetic_change_features=dict(quality["synthetic_change_features"],excluded_pixels=1)),
                        dict(quality,synthetic_change_features=dict(quality["synthetic_change_features"],large_loss_pixels=9)),{}):
                with patch.object(project.candidate,"rehearse_two_class_candidate",return_value=good), \
                     patch.object(project.features,"rehearse_change_features",return_value=bad):
                    check("fixture_quality_report_rejected")
            for guard in guards:
                guard.assert_not_called()
        for args in ([],["--customer-map"],["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_map_projection_contract"}',b""))

    def exercise_laser_shared_review_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_shared_review_contract as shared
        script = pathlib.Path(shared.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(), "51e0abb902f4bdb71e13a236ce1dc583991907403fe249fd27e53f797c3a7a06")
        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                separators=(",", ":")).encode("ascii")).hexdigest()
        def sha(value):
            return hashlib.sha256(value).hexdigest()
        header = {"synthetic_only": True, "product": "fixture_laser_skog",
                  "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                  "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                  "mask_semantics": "fixture_0_invalid_1_valid", "width": 6, "height": 6,
                  "transform": [100, 1, 0, 200, 0, -1], "bounds": [100, 194, 106, 200]}
        def observation(values, days, mask=bytes([1])*36):
            payload = struct.pack("<" + "h"*len(values), *values)
            r = {"synthetic_only": True, "header_sha256": digest(header),
                 "samples_sha256": sha(payload), "mask_sha256": sha(mask)}
            links = [{"cell": "fixture_index_a", "acquisition_day": d}
                     if m and v >= 5 else None for v,d,m in zip(values,days,mask)]
            index = [{"cell": "fixture_index_a",
                      "scan_days": sorted({a["acquisition_day"] for a in links if a is not None})}]
            r2 = {"synthetic_only": True, "raster_receipt_sha256": digest(r),
                  "index_rows_sha256": digest(index), "associations_sha256": digest(links)}
            return {"header": header, "payload": payload, "mask": mask, "raster_receipt": r,
                    "index_rows": index, "associations": links, "receipt": r2}
        dates1, dates2 = ["2025-06-01"]*36, ["2026-06-01"]*36
        before = observation([100]*36, dates1)
        # 8 losses in columns 1 and 4, rows 1..4; 28 retained.
        tracks = {7,10,13,16,19,22,25,28}
        def values(indices, gap=20, retained=100):
            return [gap if i in indices else retained for i in range(36)]
        after = observation(values(tracks), dates2)
        def pair(a,b):
            return {"synthetic_only": True, "before_scan_receipt_sha256": digest(a["receipt"]),
                    "after_scan_receipt_sha256": digest(b["receipt"])}
        f = pair(before,after)
        context = {"synthetic_only": True, "epsg": 3006, "bounds": [100,194,106,200],
                   "before_day": "2025-06-01", "after_day": "2026-06-01",
                   "optical_signal": "fixture_partial_canopy_loss", "treatment_context": "fixture_thinning_indication",
                   "competing_context": "fixture_no_conflict_observed",
                   "track_source": "fixture_height_track_indication", "track_observation_day": "2026-05-01"}
        def pin(fr,ctx):
            return {"synthetic_only": True, "feature_receipt_sha256": digest(fr),
                    "context_sha256": digest(ctx)}
        proof = pin(f,context)
        expected = {"decision": "HOLD", "network_requests": 0}
        expected.update(dict.fromkeys(("actual_physical_change_verified", "actual_clearcut_verified",
            "actual_thinning_verified", "actual_cause_verified", "actual_context_verified",
            "actual_track_evidence_verified", "actual_independence_verified", "actual_accuracy_verified",
            "model_evaluation_authorized", "customer_release_authorized"), False))
        clear_after = observation(values(set(range(28))), dates2)
        clear_f = pair(before, clear_after)
        clear_ctx = dict(context, optical_signal="fixture_extensive_loss",
                         treatment_context="fixture_clearcut_indication",
                         track_source="fixture_no_track_indication")
        request = {"synthetic_only":True,"view":"fixture_internal_map_review","cell":"fixture_cell00"}
        flags = {"decision":"HOLD","network_requests":0,"customer_map_payload":None,"customer_feed_payload":None}
        flags.update(dict.fromkeys(("actual_geometry_verified","actual_change_verified","actual_class_verified",
                                   "actual_event_date_verified","actual_quality_verified","actual_rights_verified",
                                   "customer_release_authorized"),False))
        def candidate_result(label,reason):
            return dict(expected,synthetic_candidate=label,reason=reason)
        def project_pin(fr,rec,req,label,reason):
            return {"synthetic_only":True,"request_sha256":digest(req),"feature_receipt_sha256":digest(fr),
                    "common_receipt_sha256":digest(rec),"candidate_result_sha256":digest(candidate_result(label,reason))}
        thin = "fixture_thinning_candidate"
        clear = "fixture_clearcut_candidate"
        uncertain = "fixture_indeterminate"
        positive = "fixture_single_candidate_only"
        no_coherent = "fixture_no_coherent_candidate"
        unresolved = "fixture_context_unresolved"
        def item(cell,b,ctx,label,reason):
            fr = pair(before,b)
            common = pin(fr,ctx)
            req = dict(request,cell=cell)
            rec = project_pin(fr,common,req,label,reason)
            return {"before":before,"after":b,"feature_receipt":fr,"context":ctx,
                    "common_receipt":common,"request":req,"receipt":rec}
        later = observation(values(set(range(28))),["2026-07-01"]*36)
        rows = [item("fixture_cell02",after,dict(context,competing_context="fixture_storm_conflict"),uncertain,unresolved),
                item("fixture_cell00",after,context,thin,positive),
                item("fixture_cell01",later,dict(clear_ctx,after_day="2026-07-01"),clear,positive)]
        def batch_pin(items):
            roster = [{"cell":x["request"]["cell"],"projection_receipt_sha256":digest(x["receipt"])}
                      for x in items]
            return {"synthetic_only":True,"scope":"fixture_internal_shared_review",
                    "member_roster_sha256":digest(sorted(roster,key=lambda x:x["cell"]))}
        bp = batch_pin(rows)
        base = dict(flags,actual_feed_event_created=False)
        def common_oracle(entry,label,reason,n,after_day):
            h = digest(entry["receipt"])
            return {"synthetic_only":True,"preview_ref":"fixture_preview_"+h,
                    "cell":entry["request"]["cell"],"category":{
                        thin:"fixture_review_thinning_candidate",clear:"fixture_review_clearcut_candidate",
                        uncertain:"fixture_review_indeterminate"}[label],
                    "candidate_state":label,"candidate_reason":reason,
                    "observation_period":{"before_day":"2025-06-01","after_day":after_day,"treatment_date":None},
                    "quality":{"total_pixels":36,"usable_ordered_pixels":36,"loss_pixels":n,
                               "equal_pixels":36-n,"gain_pixels":0,"large_loss_pixels":n,"calibrated_confidence":None},
                    "projection_receipt_sha256":h,"customer_visibility":"not_assessed","rights_evidence_ref":None}
        ordered = [common_oracle(rows[2],clear,positive,28,"2026-07-01"),
                   common_oracle(rows[1],thin,positive,8,"2026-06-01"),
                   common_oracle(rows[0],uncertain,unresolved,8,"2026-06-01")]
        maps = [dict(x,local_extent={"frame":"fixture_pixel_grid","bounds":[0,0,6,6],
                                    "role":"fixture_observation_support_not_change_footprint"}) for x in ordered]
        timeline = [dict(x,observation_end_day=x["observation_period"]["after_day"],detected_at=None,
                         event_id=None,source_event_at=None,source_published_at=None) for x in ordered]
        expected_page = {"synthetic_only":True,"view":"fixture_internal_shared_review",
                         "review_receipt_sha256":digest(bp),"observation_count":3,
                         "timeline_day_semantics":"fixture_observation_end_not_event_or_detection",
                         "map_review_items":maps,"timeline_review_items":timeline}
        def check(reason, *, items=rows,rec=None,page=None):
            if rec is None:
                rec = batch_pin(items)
            out = shared.rehearse_shared_review(items,rec)
            self.assertEqual(out,dict(base,reason=reason,synthetic_shared_review_consistent=page is not None,
                                      synthetic_shared_review=page))
            return out
        # The offline presentation embeds exactly the actual guarded batch,
        # not a separately hand-authored event/geometry source. Normalize only
        # line endings for the Windows checkout.
        import re
        fixture_path = pathlib.Path(__file__).parent / "fixtures" / "sentinel-laser-shared-review-presentation.html"
        fixture_text = fixture_path.read_text(encoding="utf-8")
        self.assertEqual(hashlib.sha256(fixture_text.encode("utf-8")).hexdigest(),
                         "a54aba9b2ee2a45a82d255cbc1e81ee739fc5c1b08b8833e7055d832016ef2be")
        # Browser acceptance runner is retained and pinned for a future
        # separately approved disposable offline runtime; CI does not launch it.
        browser_runner = fixture_path.with_name("sentinel-laser-shared-review-browser.cjs")
        self.assertEqual(hashlib.sha256(browser_runner.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
                         "96869567c426606c103383515b087b189d9a056bf12472000fee19bdddb232c4")
        # Joint PM-035 review plan is source-only; no browser or cross-workflow
        # execution is implied by this byte binding.
        joint_plan = fixture_path.with_name("sentinel-laser-pm035-joint-review.cjs")
        self.assertEqual(hashlib.sha256(joint_plan.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
                         "92c269ce60a2f1acae9ee39e80a53de93286f757804e7ad3acb2862cdb481c13")
        matches = re.findall(r'<script type="application/json" id="fixture-data">([\s\S]*?)</script>', fixture_text)
        self.assertEqual(len(matches), 1)
        embedded = json.loads(matches[0])
        success = "synthetic_shared_review_complete"
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket","socket.create_connection","socket.getaddrinfo",
                                     "ssl.SSLContext","ssl.create_default_context","builtins.open",
                                     "pathlib.Path.open","subprocess.Popen")]
            with patch.object(shared.map_review,"rehearse_map_projection",
                              wraps=shared.map_review.rehearse_map_projection) as spy:
                out = check(success,page=expected_page)
                self.assertEqual(embedded,out)
                self.assertEqual(spy.call_count,3)
                for call,entry in zip(spy.call_args_list,rows):
                    self.assertEqual(set(call.kwargs),set(entry))
                    for key in entry:
                        self.assertIs(call.kwargs[key],entry[key])
            check(success,items=list(reversed(rows)),page=expected_page)
            # Output view parity is explicit, and the two nested value copies
            # do not mutate each other when a caller changes a local preview.
            pg = out["synthetic_shared_review"]
            for mp,tl in zip(pg["map_review_items"],pg["timeline_review_items"]):
                self.assertEqual({k:v for k,v in mp.items() if k!="local_extent"},
                                 {k:v for k,v in tl.items() if k not in (
                                   "observation_end_day","detected_at","event_id","source_event_at","source_published_at")})
                self.assertIsNot(mp["quality"],tl["quality"])
                self.assertIsNot(mp["observation_period"],tl["observation_period"])
            pg["map_review_items"][0]["quality"]["loss_pixels"] = 0
            self.assertEqual(pg["timeline_review_items"][0]["quality"]["loss_pixels"],28)
            for items in ([],rows*3,tuple(rows)):
                check("fixture_review_batch_rejected",items=items,rec=bp)
            check("fixture_duplicate_review_cell",items=rows+[rows[0]])
            check("fixture_review_item_rejected",items=[dict(rows[0],event_id="real")]+rows[1:],rec=bp)
            check("fixture_review_item_rejected",items=[dict(rows[0],request=dict(rows[0]["request"],view="customer"))]+rows[1:],rec=bp)
            check("fixture_review_item_rejected",items=[dict(rows[0],receipt=dict(rows[0]["receipt"],candidate_result_sha256="bad"))]+rows[1:],rec=bp)
            for key in bp:
                check("fixture_shared_receipt_rejected",rec=dict(bp,**{key:"wrong"}))
                check("fixture_shared_receipt_rejected",rec={k:v for k,v in bp.items() if k!=key})
            check("fixture_shared_receipt_rejected",rec=dict(bp,customer_release_authorized=True))
            check("fixture_shared_receipt_rejected",items=rows[:2],rec=bp)
            # Even a late failure yields no partial page, no empty map or event.
            bad = [*rows[:2],dict(rows[2],after=after)]
            with patch.object(shared.map_review,"rehearse_map_projection",
                              wraps=shared.map_review.rehearse_map_projection) as spy:
                check("fixture_member_projection_rejected",items=bad)
                self.assertEqual(spy.call_count,3)
            replaced = copy.deepcopy(rows)
            replaced[2]["receipt"]["candidate_result_sha256"] = "0"*64
            check("fixture_shared_receipt_rejected",items=replaced,rec=bp)
            check("fixture_member_projection_rejected",items=replaced)
            good = shared.map_review.rehearse_map_projection(**rows[0])
            p = good["synthetic_internal_preview"]
            for bad_report in (dict(good,customer_release_authorized=True),dict(good,customer_feed_payload=[]),
                               dict(good,network_requests=False),dict(good,unexpected=True),{},
                               dict(good,synthetic_internal_preview=dict(p,category="actual_clearcut")),
                               dict(good,synthetic_internal_preview=dict(p,event_id="fake")),
                               dict(good,synthetic_internal_preview=dict(p,preview_ref="fixture_preview_wrong")),
                               dict(good,synthetic_internal_preview=dict(p,rights_evidence_ref="fake")),
                               dict(good,synthetic_internal_preview=dict(p,local_extent=dict(p["local_extent"],bounds=[False,0,6,6]))),
                               dict(good,synthetic_internal_preview=dict(p,quality=dict(p["quality"],loss_pixels=99))),
                               dict(good,synthetic_internal_preview=dict(p,observation_period=dict(p["observation_period"],treatment_date="2026-06-01")))):
                with patch.object(shared.map_review,"rehearse_map_projection",return_value=bad_report):
                    check("fixture_member_projection_rejected")
            for guard in guards:
                guard.assert_not_called()
        for args in ([],["--customer-feed"],["--owner-approved"]):
            result = subprocess.run([sys.executable,"-I","-S","-B",str(script),*args],
                                    capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                             (2,b'{"decision":"HOLD","reason":"inert_shared_review_contract"}',b""))

    def exercise_laser_local_pilot_contract(self):
        import json
        from scripts import sentinel_reference_laser_local_pilot_contract as pilot
        script = pathlib.Path(pilot.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "ab6bb9bdd777c0d660e73d58ffe2243f195f56d22d69d5ff1608a964bbd0f1f0")
        # Independent literal geometry, size, transcript and digest oracle.
        source = {"synthetic_only": True, "catalog_product": "fixture_laser_skog",
                  "sources": [{"product": "fixture_laser_skog", "role": "fixture_initial_catalog",
                               "format_family": "fixture_g2_mrf_g3_cog"}],
                  "fallback": False, "validation": "fixture_independent_validation_pending"}
        intent = {"synthetic_only": True, "scope": "fixture-local-first-single-cell",
                  "generation": "fixture-g3-cog-v1", "cell": "fixture_index_a",
                  "format": "fixture_g3_cog", "target": "fixture_local_staging_only",
                  "cell_bounds": [0, 0, 6, 6], "max_transfer_bytes": 1000,
                  "max_object_pixels": 64, "max_transfer_seconds": 10}
        row = {"synthetic_only": True, "cell": "fixture_index_a",
               "generation": "fixture-g3-cog-v1", "format": "fixture_g3_cog",
               "whole_object": True, "self_contained": True, "mapping_census_complete": True,
               "name": "fixture-object-a.tif", "object_bounds": [-1, -1, 7, 7],
               "declared_bytes": 1000, "scan_days": ["2025-06-01", "2026-07-01"]}
        raw = (b"type=file;size=1000;modify=20261201000000; fixture-object-a.tif\r\n"
               b"type=file;size=2000; fixture-object-b.tif\r\n")
        def transcript(data):
            return [{"phase": p, "value": v, "elapsed_ms": i}
                    for i, (p, v) in enumerate([
                        ("greeting", 220), ("explicit_tls", 234), ("peer_verified", True),
                        ("fixture_authenticated", 230), ("pbsz_zero", 200), ("protected_data", 200),
                        ("single_inventory_start", 150), ("data_peer_verified", True),
                        ("inventory_data", [data]), ("inventory_complete", 226),
                        ("session_closed", 221)])]
        def digest(x):
            return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"),
                                             ensure_ascii=True).encode("ascii")).hexdigest()
        def receipt(s, i, rows, data):
            selected = digest({"version": "fixture-selection-v1", "generation": "fixture-g3-cog-v1",
                               "scope": "fixture-small-sample", "wire_sha256": hashlib.sha256(data).hexdigest(),
                               "names": [rows[0]["name"]]})
            return {"synthetic_only": True, "source_scope_sha256": digest(s), "intent_sha256": digest(i),
                    "mapping_sha256": digest(rows), "selection_sha256": selected}
        pin = receipt(source, intent, [row], raw)
        census = {"metadata_cells": 1, "whole_objects": 1,
                  "cell_fixture_pixels": 36, "object_fixture_pixels": 64,
                  "declared_transfer_bytes": 1000, "scan_candidate_days": 2,
                  "pixel_dates_resolved": 0, "fixture_transfer_seconds_ceiling": 10}
        expected = {"decision": "HOLD", "reason": "synthetic_local_pilot_complete",
                    "synthetic_local_pilot_consistent": True, "synthetic_local_pilot_census": census,
                    "network_requests": 0}
        expected.update(dict.fromkeys((
            "actual_cell_verified", "actual_delivery_extent_verified", "actual_object_format_verified",
            "actual_listing_verified", "actual_scan_dates_verified", "actual_pixel_dates_verified",
            "actual_capacity_verified", "actual_rights_verified", "actual_independent_validation_verified",
            "owner_approval_verified", "listing_authorized", "download_authorized",
            "storage_write_authorized", "customer_release_authorized"), False))
        def check(reason="synthetic_local_pilot_complete", *, s=source, i=intent,
                  rows=None, data=raw, wire=None, proof=pin, observed=census):
            if rows is None:
                rows = [row]
            out = pilot.rehearse_local_pilot(s, i, rows, transcript(data) if wire is None else wire, proof)
            ok = reason == "synthetic_local_pilot_complete"
            self.assertEqual(out, dict(expected, reason=reason,
                                       synthetic_local_pilot_consistent=ok,
                                       synthetic_local_pilot_census=observed if ok else None))
        def repin(rows, i=intent, data=raw):
            return receipt(source, i, rows, data)
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check()
            with patch.object(pilot.selection, "_selection", wraps=pilot.selection._selection) as selected:
                check()
                selected.assert_called_once_with(transcript(raw), "fixture-g3-cog-v1", ["fixture-object-a.tif"])
            # One candidate date still supplies zero pixel dates. Same cell,
            # different explicitly bound larger object and actual listed size.
            one = [dict(row, scan_days=["2025-06-01"])]
            check(rows=one, proof=repin(one), observed=dict(census, scan_candidate_days=1))
            same = [dict(row, object_bounds=[0, 0, 6, 6])]
            check(rows=same, proof=repin(same), observed=dict(census, object_fixture_pixels=36))
            check("fixture_source_scope_required", s=dict(source, fallback=True))
            for key, wrong in (("cell", "Lulea"), ("max_transfer_bytes", True),
                               ("max_object_pixels", 4097), ("max_transfer_seconds", 31),
                               ("target", "OneDrive"), ("cell_bounds", [0, 0, 0, 6])):
                check("fixture_pilot_intent_rejected", i=dict(intent, **{key: wrong}))
            check("fixture_pilot_intent_rejected", i=dict(intent, owner_approved=True))
            for rows in ([], [row, row], [row, dict(row, name="fixture-object-b.tif")]):
                check("fixture_unambiguous_single_mapping_required", rows=rows)
            for key, wrong in (("whole_object", False), ("self_contained", False),
                               ("mapping_census_complete", 1), ("format", "fixture_g2_mrf"),
                               ("generation", "fixture-g2"), ("declared_bytes", True),
                               ("object_bounds", [False, 0, 6, 6])):
                check("fixture_object_mapping_rejected", rows=[dict(row, **{key: wrong})])
            for days in ([], ["2026-07-01", "2025-06-01"], ["2026-07-01"] * 2,
                         ["2026-12-01", "2026-13-01"], ["2024-01-01"]):
                check("fixture_scan_candidates_rejected", rows=[dict(row, scan_days=days)])
            check("fixture_object_identity_rejected", rows=[dict(row, name="real-source.tif")])
            check("fixture_object_does_not_cover_cell", rows=[dict(row, object_bounds=[1, 0, 7, 7])])
            check("fixture_whole_object_area_budget", rows=[dict(row, object_bounds=[-2, -2, 8, 8])])
            check("fixture_listed_size_mismatch", rows=[dict(row, declared_bytes=999)])
            check("fixture_full_transfer_budget", i=dict(intent, max_transfer_bytes=999))
            for broken in (raw[:-1], raw.replace(b"size=2000", b"size=broken"),
                           raw.replace(b"fixture-object-b.tif", b"FIXTURE-OBJECT-A.TIF"),
                           raw.replace(b"type=file;size=1000", b"type=file;size=0")):
                check("fixture_listing_or_selection_rejected", data=broken)
            check("fixture_listing_or_selection_rejected", wire=transcript(raw)[:-1])
            check("fixture_pilot_receipt_rejected", data=raw.replace(b"size=2000", b"size=2001"))
            # Rebinding explicitly changes the synthetic identity; stale pins
            # never authorize silent budget, mapping or unrelated listing drift.
            changed = raw.replace(b"size=2000", b"size=2001")
            check(data=changed, proof=repin([row], data=changed))
            for key in pin:
                check("fixture_pilot_receipt_rejected", proof=dict(pin, **{key: "wrong"}))
            check("fixture_pilot_receipt_rejected", proof=dict(pin, download_authorized=True))
            check("fixture_pilot_receipt_rejected", rows=one)
            check("fixture_pilot_receipt_rejected", i=dict(intent, max_transfer_seconds=9))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"], ["--download"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_local_pilot_contract"}', b""))

    def exercise_laser_delivery_pair_contract(self):
        import json
        import struct
        from scripts import sentinel_reference_laser_delivery_pair_contract as pair
        script = pathlib.Path(pair.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "6263722190742f33994e3401aca1d2ce8dac767f4a2c2aca6a418386bc8a9658")

        def digest(x):
            return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":"),
                                             ensure_ascii=True).encode("ascii")).hexdigest()

        def binary(x):
            return hashlib.sha256(x).hexdigest()

        def delivery(side, days, values, extent=(0, 0, 2, 2), name=None, raw=None):
            name = name or ("fixture-object-a.tif" if side == "before" else "fixture-object-b.tif")
            raw = raw if raw is not None else (b"A" if side == "before" else b"B") * 12
            source = {"synthetic_only": True, "catalog_product": "fixture_laser_skog",
                      "sources": [{"product": "fixture_laser_skog", "role": "fixture_initial_catalog",
                                   "format_family": "fixture_g2_mrf_g3_cog"}],
                      "fallback": False, "validation": "fixture_independent_validation_pending"}
            intent = {"synthetic_only": True, "scope": "fixture-local-first-single-cell",
                      "generation": "fixture-g3-cog-v1", "cell": "fixture_index_a",
                      "format": "fixture_g3_cog", "target": "fixture_local_staging_only",
                      "cell_bounds": list(extent), "max_transfer_bytes": 24,
                      "max_object_pixels": 64, "max_transfer_seconds": 10}
            rows = [{"synthetic_only": True, "cell": "fixture_index_a",
                     "generation": "fixture-g3-cog-v1", "format": "fixture_g3_cog",
                     "whole_object": True, "self_contained": True, "mapping_census_complete": True,
                     "name": name, "object_bounds": [-1, -1, 4, 4],
                     "declared_bytes": len(raw), "scan_days": days}]
            wire = f"type=file;size={len(raw)};modify=20261201000000; {name}\r\n".encode("ascii")
            transcript = [{"phase": p, "value": v, "elapsed_ms": i}
                          for i, (p, v) in enumerate([
                              ("greeting", 220), ("explicit_tls", 234), ("peer_verified", True),
                              ("fixture_authenticated", 230), ("pbsz_zero", 200), ("protected_data", 200),
                              ("single_inventory_start", 150), ("data_peer_verified", True),
                              ("inventory_data", [wire]), ("inventory_complete", 226),
                              ("session_closed", 221)])]
            sel = digest({"version": "fixture-selection-v1", "generation": "fixture-g3-cog-v1",
                          "scope": "fixture-small-sample", "wire_sha256": binary(wire), "names": [name]})
            proof = {"synthetic_only": True, "source_scope_sha256": digest(source),
                     "intent_sha256": digest(intent), "mapping_sha256": digest(rows),
                     "selection_sha256": sel}
            header = {"synthetic_only": True, "product": "fixture_laser_skog",
                      "format": "fixture_normalized_g3_cog_header", "epsg": 3006,
                      "pixel_type": "signed_int16_le", "unit": "dm", "band_count": 1,
                      "mask_semantics": "fixture_0_invalid_1_valid", "width": 2, "height": 2,
                      "transform": [extent[0], 1, 0, extent[3], 0, -1], "bounds": list(extent)}
            payload = struct.pack("<4h", *values)
            mask = b"\x01" * 4
            raster = {"synthetic_only": True, "header_sha256": digest(header),
                      "samples_sha256": binary(payload), "mask_sha256": binary(mask)}
            index = [{"cell": "fixture_index_a", "scan_days": days}]
            dates = [{"cell": "fixture_index_a", "acquisition_day": days[0]} if x >= 5 else None
                     for x in values]
            scan = {"synthetic_only": True, "raster_receipt_sha256": digest(raster),
                    "index_rows_sha256": digest(index), "associations_sha256": digest(dates)}
            custody = {"synthetic_only": True, "delivery_id": "fixture-delivery-" + side,
                       "availability": "fixture_documented_available",
                       "normalization": "fixture_cell_extract_not_decoded",
                       "original_sha256": binary(raw), "pilot_receipt_sha256": digest(proof),
                       "scan_receipt_sha256": digest(scan)}
            return {"delivery_id": "fixture-delivery-" + side, "availability": "fixture_documented_available",
                    "pilot": {"source_plan": source, "intent": intent, "mappings": rows,
                              "transcript": transcript, "receipt": proof}, "object_bytes": raw,
                    "observation": {"header": header, "payload": payload, "mask": mask,
                                    "raster_receipt": raster, "index_rows": index,
                                    "associations": dates, "receipt": scan}, "custody": custody}

        before = delivery("before", ["2025-06-01", "2025-06-02"], [100, 100, 0, 100])
        after = delivery("after", ["2026-07-01"], [50, 100, 100, 120])
        def pin(b, a):
            return {"synthetic_only": True, "before_custody_sha256": digest(b["custody"]),
                    "after_custody_sha256": digest(a["custody"])}
        expected = {"decision": "HOLD", "reason": "synthetic_delivery_pair_complete",
                    "synthetic_delivery_pair_consistent": True, "network_requests": 0,
                    "synthetic_pair_census": {"deliveries": 2, "metadata_cells": 1,
                                              "declared_total_object_bytes": 24,
                                              "before_candidate_days": 2, "after_candidate_days": 1,
                                              "total_cell_pixels": 4, "excluded_pixels": 1,
                                              "eligible_pair_pixels": 3, "loss_pixels": 1,
                                              "equal_pixels": 1, "gain_pixels": 1}}
        expected.update(dict.fromkeys(("actual_historical_availability_verified",
                                       "actual_original_bytes_verified", "actual_normalization_verified",
                                       "actual_scan_dates_verified", "actual_comparable_coverage_verified",
                                       "actual_change_or_cause_verified", "actual_rights_verified",
                                       "owner_approval_verified", "listing_authorized", "download_authorized",
                                       "storage_write_authorized", "model_evaluation_authorized",
                                       "customer_release_authorized"), False))
        def check(reason, b=before, a=after, proof=None):
            out = pair.rehearse_delivery_pair(b, a, pin(b, a) if proof is None else proof)
            self.assertEqual(out, dict(expected, reason=reason,
                                       synthetic_delivery_pair_consistent=False,
                                       synthetic_pair_census=None))
        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            self.assertEqual(pair.rehearse_delivery_pair(before, after, pin(before, after)), expected)
            with patch.object(pair.change, "rehearse_change_features",
                              wraps=pair.change.rehearse_change_features) as child:
                self.assertEqual(pair.rehearse_delivery_pair(before, after, pin(before, after)), expected)
                child.assert_called_once_with(before["observation"], after["observation"],
                    {"synthetic_only": True, "before_scan_receipt_sha256": digest(before["observation"]["receipt"]),
                     "after_scan_receipt_sha256": digest(after["observation"]["receipt"])})
            check("fixture_delivery_identity_or_availability_rejected", a=dict(after, availability="unknown"))
            check("fixture_delivery_identity_or_availability_rejected", a=before)
            check("fixture_delivery_identity_or_availability_rejected", a=dict(after, owner_approved=True))
            check("fixture_pilot_shape_rejected", a=dict(after, pilot={}))
            check("fixture_whole_object_plan_required", a=dict(after, pilot=dict(after["pilot"], mappings=[])))
            check("fixture_original_byte_count_rejected", a=dict(after, object_bytes=b"B"))
            check("fixture_delivery_custody_rejected", a=dict(after, object_bytes=b"C"*12))
            check("fixture_delivery_custody_rejected", a=dict(after, custody=dict(after["custody"], normalization="decoded")))
            check("fixture_scan_date_required", a=dict(after, observation=dict(after["observation"], associations=[None]*4)))
            check("fixture_cell_or_index_custody_mismatch", a=dict(after, observation=before["observation"]))
            check("fixture_same_cell_grid_required", a=delivery("after", ["2026-07-01"], [50, 100, 100, 120], (1, 0, 3, 2)))
            check("fixture_distinct_delivery_bytes_and_selection_required",
                  a=delivery("after", ["2026-07-01"], [50, 100, 100, 120], raw=b"A"*12))
            check("fixture_distinct_delivery_bytes_and_selection_required",
                  a=delivery("after", ["2026-07-01"], [50, 100, 100, 120], name="fixture-object-a.tif"))
            check("fixture_candidate_periods_not_disjoint_ordered",
                  a=delivery("after", ["2025-06-02", "2026-07-01"], [50, 100, 100, 120]))
            check("fixture_candidate_periods_not_disjoint_ordered",
                  a=delivery("after", ["2025-05-01"], [50, 100, 100, 120]))
            check("fixture_pair_receipt_rejected", proof=dict(pin(before, after), after_custody_sha256="wrong"))
            check("fixture_pair_receipt_rejected", proof=dict(pin(before, after), customer_release_authorized=True))
            check("fixture_comparable_observations_required",
                  b=delivery("before", ["2025-06-01"], [100, 0, 0, 0]),
                  a=delivery("after", ["2026-07-01"], [0, 100, 0, 0]))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"], ["--download"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_delivery_pair_contract"}', b""))

        self.exercise_laser_geographic_nomination_contract(before, after, delivery, pin)

    def exercise_laser_geographic_nomination_contract(self, before, after, delivery, pair_pin):
        import json
        from scripts import sentinel_reference_laser_geographic_nomination_contract as geo
        script = pathlib.Path(geo.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "b48d6ddb1718537671842507fe2069e56bde37e2e2d876672adc1c8000036ec7")

        def digest(value):
            return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                             ensure_ascii=True).encode("ascii")).hexdigest()

        def row(label, plan):
            return {"cell_id": "fixture-cell-" + label, "pilot": plan["pilot"]}

        def at(extent):
            return delivery("after", ["2026-07-01"], [50, 100, 100, 120], extent)

        # Independent literal geometry: partial a, full b/c, boundary-only d.
        rows = [row("a", at((0, 2, 2, 4))), row("b", before),
                row("c", at((2, 0, 4, 2))), row("d", at((2, 3, 4, 4)))]
        scope = {"synthetic_only": True, "scope": "fixture-lulea-nomination",
                 "geometry": "fixture-integer-rectangles", "census_complete": True,
                 "municipality_bounds": [0, 0, 4, 3],
                 "expected_ids": ["fixture-cell-a", "fixture-cell-b", "fixture-cell-c", "fixture-cell-d"]}

        def receipt(s, candidates):
            roster = [{"cell_id": x["cell_id"], "pilot_receipt_sha256": digest(x["pilot"]["receipt"])}
                      for x in sorted(candidates, key=lambda x: x["cell_id"])]
            return {"synthetic_only": True, "scope_sha256": digest(s), "roster_sha256": digest(roster)}

        proof = receipt(scope, rows)
        expected = {"candidate_cells": 4, "fully_covered_cells": 2, "partial_cells": 1,
                    "outside_or_boundary_only_cells": 1, "nominated_fixture_cell": "fixture-cell-b",
                    "pilot_receipt_sha256": digest(before["pilot"]["receipt"])}
        def check(reason, s=scope, candidates=rows, rec=proof, census=None):
            out = geo.rehearse_nomination(s, candidates, rec)
            self.assertEqual(out["reason"], reason)
            self.assertEqual(out["decision"], "HOLD")
            self.assertIs(out["synthetic_nomination_consistent"], census is not None)
            self.assertEqual(out["synthetic_nomination_census"], census)
            self.assertIs(out["synthetic_pair_bound"], False)
            for key, value in out.items():
                if key.startswith("actual_") or key.endswith("_authorized") or key == "owner_approval_verified":
                    self.assertIs(value, False)
            self.assertEqual(out["network_requests"], 0)

        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            check("synthetic_geographic_nomination_complete", census=expected)
            check("synthetic_geographic_nomination_complete", candidates=rows[::-1], census=expected)
            check("fixture_roster_incomplete", candidates=rows[:-1])
            check("fixture_candidate_shape_or_identity_rejected", candidates=rows[:-1]+[rows[0]])
            check("fixture_geographic_scope_rejected", s=dict(scope, census_complete=1))
            check("fixture_geographic_scope_rejected", s=dict(scope, expected_ids=scope["expected_ids"][::-1]))
            check("fixture_geographic_scope_rejected", s=dict(scope, owner_approved=True))
            check("fixture_geographic_scope_rejected", s=dict(scope, municipality_bounds=[0, 0, True, 3]))
            check("fixture_candidate_shape_or_identity_rejected",
                  candidates=[dict(rows[0], predicted_class="clearcut")]+rows[1:])
            check("fixture_candidate_whole_object_plan_rejected",
                  candidates=[dict(rows[0], pilot=dict(rows[0]["pilot"], mappings=[]))]+rows[1:])
            overlap = rows[:-1]+[row("d", before)]
            check("fixture_overlapping_index_cells_rejected", candidates=overlap)
            check("fixture_nomination_receipt_rejected", rec=dict(proof, roster_sha256="wrong"))
            check("fixture_nomination_receipt_rejected", rec=dict(proof, download_authorized=True))
            none = dict(scope, municipality_bounds=[10, 10, 12, 12])
            check("fixture_no_fully_covered_cell", s=none, rec=receipt(none, rows))
            with patch.object(geo.pair, "rehearse_delivery_pair", wraps=geo.pair.rehearse_delivery_pair) as child:
                linked = geo.rehearse_nominated_pair(scope, rows, proof, before, after, pair_pin(before, after))
                child.assert_called_once_with(before, after, pair_pin(before, after))
            self.assertEqual(linked["reason"], "synthetic_nominated_pair_complete")
            self.assertEqual(linked["synthetic_nomination_census"], expected)
            self.assertIs(linked["synthetic_pair_bound"], True)
            self.assertEqual(linked["decision"], "HOLD")
            self.assertIs(linked["download_authorized"], False)
            self.assertEqual(geo.rehearse_nominated_pair(scope, rows, proof, before, after, {})["reason"],
                             "fixture_delivery_pair_rejected")
            other = dict(scope, municipality_bounds=[2, 0, 4, 3])
            self.assertEqual(geo.rehearse_nominated_pair(other, rows, receipt(other, rows), before, after,
                                                        pair_pin(before, after))["reason"],
                             "fixture_pair_not_bound_to_nomination")
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"], ["--download"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_geographic_nomination_contract"}', b""))

        self.exercise_laser_nomination_readiness_contract(scope, rows, proof, digest)

    def exercise_laser_nomination_readiness_contract(self, scope, rows, nomination, digest):
        from scripts import sentinel_reference_laser_nomination_readiness_contract as readiness
        script = pathlib.Path(readiness.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "f9cfd4a87dc27b9f59702f08a6226e0bea5b2e9ab5974b19775dccb55e5d883d")

        def pin(label):
            return hashlib.sha256(("fixture-readiness-v1:" + label).encode("ascii")).hexdigest()

        chosen = rows[1]["pilot"]
        observations = {
            "boundary": {"synthetic_only": True, "reference": "fixture-fixed-2025-study",
                         "municipality": "fixture-2580", "crs": "EPSG:3006",
                         "geometry_type": "MultiPolygon", "source_sha256": pin("boundary-source"),
                         "geometry_sha256": pin("boundary-geometry"), "valid": True,
                         "native_unchanged": True, "historical_equivalence_claimed": False},
            "index": {"synthetic_only": True, "product": "fixture_laser_skog",
                      "source_sha256": pin("index-source"), "crs": "EPSG:3006",
                      "census_receipt_sha256": nomination["roster_sha256"], "cell": "fixture-cell-b",
                      "geometry_sha256": pin("index-geometry:fixture-cell-b"), "valid": True,
                      "native_unchanged": True},
            "coverage": {"synthetic_only": True,
                         "boundary_geometry_sha256": pin("boundary-geometry"),
                         "index_geometry_sha256": pin("index-geometry:fixture-cell-b"),
                         "predicate": "covers", "covers": True, "intersects": True,
                         "buffer_or_repair": False, "used_bbox_or_centroid": False,
                         "runtime_sha256": pin("geometry-runtime")},
            "catalog": {"synthetic_only": True, "product": "fixture_laser_skog",
                        "pilot_receipt_sha256": digest(chosen["receipt"]),
                        "catalog_sha256": pin("catalog"), "metadata_only_observation": True,
                        "whole_objects": 1, "declared_bytes": 12},
            "rights": {"synthetic_only": True, "scope_sha256": chosen["receipt"]["source_scope_sha256"],
                       "terms_sha256": pin("terms"), "review": "fixture-private-analysis-only",
                       "no_customer_release": True, "no_second_object": True},
            "transport": {"synthetic_only": True, "profile_sha256": pin("service-profile"),
                          "isolation_sha256": pin("isolation"), "tls_sha256": pin("tls"),
                          "actual_runtime_started": False},
        }
        limits = {"synthetic_only": True, "target": "local_only",
                  "owner_decision": "not_requested", "extra_cost_minor": 0,
                  "second_object": False, "stage_outside_sync": True,
                  "max_seconds": 10, "transfer_budget_bytes": 12, "free_bytes": 41,
                  "reserve_bytes": 5}

        def receipt(obs, lim):
            return {"synthetic_only": True, "nomination_sha256": digest(nomination),
                    "observations_sha256": digest(obs), "limits_sha256": digest(lim)}

        proof = receipt(observations, limits)
        expected = {"whole_objects": 1, "declared_fixture_bytes": 12,
                    "max_fixture_seconds": 10, "local_coexistence_fixture_bytes": 36,
                    "reserve_fixture_bytes": 5, "cloud_bytes": 0,
                    "owner_decision": "not_requested"}

        def check(reason, *, obs=observations, lim=limits, rec=None, candidates=rows, census=None):
            result = readiness.rehearse_readiness(scope, candidates, nomination, obs, lim,
                                                  receipt(obs, lim) if rec is None else rec)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["decision"], "HOLD")
            self.assertIs(result["synthetic_decision_packet_consistent"], census is not None)
            self.assertEqual(result["synthetic_packet_census"], census)
            for k, v in result.items():
                if k.startswith("actual_") or k.endswith("_authorized") or k == "owner_approval_verified":
                    self.assertIs(v, False)
            self.assertEqual(result["network_requests"], 0)

        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            with patch.object(readiness.geo, "rehearse_nomination",
                              wraps=readiness.geo.rehearse_nomination) as nominate, \
                    patch.object(readiness.archive, "rehearse_target",
                                 wraps=readiness.archive.rehearse_target) as target:
                check("synthetic_private_decision_packet_complete", census=expected)
                nominate.assert_called_once_with(scope, rows, nomination)
                self.assertEqual(target.call_count, 1)
                self.assertEqual(target.call_args.args[2], [12])
            check("synthetic_private_decision_packet_complete", candidates=rows[::-1], census=expected)
            check("fixture_nomination_required", candidates=rows[:-1])
            for lane, key, wrong in (
                    ("boundary", "crs", "EPSG:4326"), ("boundary", "valid", False),
                    ("boundary", "historical_equivalence_claimed", True),
                    ("index", "cell", "fixture-cell-c"), ("index", "census_receipt_sha256", "wrong"),
                    ("coverage", "covers", False), ("coverage", "predicate", "intersects"),
                    ("coverage", "buffer_or_repair", True), ("coverage", "used_bbox_or_centroid", True),
                    ("coverage", "index_geometry_sha256", pin("boundary-geometry")),
                    ("catalog", "whole_objects", 2), ("catalog", "declared_bytes", 11),
                    ("rights", "no_second_object", False), ("rights", "terms_sha256", ""),
                    ("transport", "actual_runtime_started", True), ("transport", "tls_sha256", "wrong")):
                check("fixture_independent_review_observations_rejected",
                      obs=dict(observations, **{lane: dict(observations[lane], **{key: wrong})}))
            check("fixture_independent_review_observations_rejected",
                  obs=dict(observations, owner_approved=True))
            check("fixture_independent_review_observations_rejected",
                  obs={k: v for k, v in observations.items() if k != "rights"})
            for key, wrong in (("target", "onedrive"), ("owner_decision", "approved"),
                               ("extra_cost_minor", 1), ("second_object", True),
                               ("stage_outside_sync", False), ("max_seconds", 11),
                               ("transfer_budget_bytes", 25), ("max_seconds", True)):
                check("fixture_private_limits_rejected", lim=dict(limits, **{key: wrong}))
            for changes in ({"free_bytes": 40}, {"reserve_bytes": 0}, {"transfer_budget_bytes": 11},
                            {"free_bytes": True}):
                check("fixture_capacity_envelope_rejected", lim=dict(limits, **changes))
            check("fixture_readiness_receipt_rejected", lim=dict(limits, free_bytes=42), rec=proof)
            check("fixture_readiness_receipt_rejected", rec=dict(proof, download_authorized=True))
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"], ["--download"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_nomination_readiness_contract"}', b""))

        self.exercise_laser_boundary_header_contract()

    def exercise_laser_boundary_header_contract(self):
        import struct
        from scripts import sentinel_reference_laser_boundary_header_contract as header
        script = pathlib.Path(header.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "f0c2006aa35cc4dee594cdd0106332ae5c07456419a0f79c70f6b1704918d74f")

        def fixture(h=1, w=1, envelope=True, *, crs=3006, parts=2, root=6,
                    bounds=(100000.0, 100010.0, 6100000.0, 6100010.0)):
            ho, wo = ("<" if h else ">"), ("<" if w else ">")
            return (b"GP\x00" + bytes([h + (2 if envelope else 0)]) + struct.pack(ho+"i", crs)
                    + (struct.pack(ho+"4d", *bounds) if envelope else b"")
                    + bytes([w]) + struct.pack(wo+"II", root, parts))

        raw = fixture()
        def mutate(data, start, replacement):
            return data[:start]+replacement+data[start+len(replacement):]

        def check(reason, prefix=raw, size=249, summary=None):
            result = header.screen_boundary_header(prefix, size)
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["decision"], "HOLD")
            self.assertIs(result["header_screen_consistent"], summary is not None)
            self.assertEqual(result["header_summary"], summary)
            for k, v in result.items():
                if k.startswith("actual_") or k.endswith("_authorized") or k=="owner_approval_verified":
                    self.assertIs(v, False)
            self.assertEqual(result["network_requests"], 0)

        with ExitStack() as stack:
            guards = [stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                      for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                     "ssl.SSLContext", "ssl.create_default_context", "builtins.open",
                                     "pathlib.Path.open", "subprocess.Popen")]
            # Independent root-header oracles: both endian flags may differ and
            # no envelope is allowed. No polygon body is fabricated or read.
            for h in (0, 1):
                for w in (0, 1):
                    for envelope in (False, True):
                        prefix = fixture(h, w, envelope)
                        check("boundary_header_screen_complete", prefix, 249, {
                            "prefix_bytes": 49 if envelope else 17,
                            "declared_geometry_bytes": 249, "declared_srs": 3006,
                            "declared_wkb_root_type": "MultiPolygon", "declared_parts": 2,
                            "xy_envelope_present": envelope,
                            "header_byte_order": "little" if h else "big",
                            "root_byte_order": "little" if w else "big",
                            "prefix_sha256": hashlib.sha256(prefix).hexdigest(),
                            "wkb_body_read": False, "coordinates_reported": False})
            for bad, size in ((raw[:-1], 249), (raw+b"X", 249), (bytearray(raw), 249),
                              (raw, True), (raw, len(raw)), (raw, 10981377)):
                check("boundary_prefix_or_size_rejected", bad, size)
            for bad in (b"XX"+raw[2:], mutate(raw, 2, b"\x01")):
                check("boundary_magic_or_version_rejected", bad)
            for flag in (0x10, 0x20, 0x40, 0x80):
                check("boundary_reserved_extended_or_empty_flag_rejected",
                      mutate(raw, 3, bytes([raw[3] | flag])))
            for code in (2, 3, 4, 5, 6, 7):
                check("boundary_non_2d_envelope_rejected", mutate(raw, 3, bytes([1+2*code])))
            check("boundary_prefix_extent_rejected", mutate(raw, 3, b"\x01"))
            check("boundary_srs_rejected", fixture(crs=4326))
            for bounds in ((float("nan"), 100010, 6100000, 6100010),
                           (100000, float("inf"), 6100000, 6100010),
                           (100010, 100000, 6100000, 6100010),
                           (100000, 100000, 6100000, 6100010),
                           (100000, 100010, 10, 20)):
                check("boundary_envelope_plausibility_rejected", fixture(bounds=bounds))
            check("boundary_wkb_endian_rejected", mutate(raw, 40, b"\x02"))
            for root in (3, 1006, 2006, 3006, 0x80000006):
                check("boundary_wkb_root_type_rejected", fixture(root=root))
            for parts, size in ((0, 249), (100001, 10981376), (3, len(raw)+26)):
                check("boundary_declared_part_count_rejected", fixture(parts=parts), size)
            for guard in guards:
                guard.assert_not_called()
        for args in ([], ["--owner-approved"], ["--read-boundary"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout.strip(), result.stderr),
                             (2, b'{"decision":"HOLD","reason":"inert_boundary_header_contract"}', b""))

        self.exercise_laser_boundary_private_review()

    def exercise_laser_boundary_private_review(self):
        import sqlite3
        import struct
        import tempfile
        import time
        import zipfile
        from scripts import sentinel_reference_laser_boundary_private_review as reader
        from scripts import sentinel_reference_boundary_2025 as boundary
        script = pathlib.Path(reader.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "b53c56b7a3aa269c25e61ae638c62bff9a6bcb3b4e6bdf715c092bb750b1e56f")
        def blob(envelope):
            return (b"GP" + bytes((0, 3 if envelope else 1)) + struct.pack("<i", 3006)
                    + (struct.pack("<4d", 100000, 100010, 6100000, 6100010) if envelope else b"")
                    + b"\x01" + struct.pack("<II", 6, 1) + b"not a valid WKB body")
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE kommun(kommunkod TEXT,lanskod TEXT,beslutatnamn TEXT,geometri MULTIPOLYGON)")
            for envelope in (False, True):
                db.execute("DELETE FROM kommun")
                db.execute("INSERT INTO kommun VALUES (?,?,?,?)", (*reader.TARGET, blob(envelope)))
                db.execute("INSERT INTO kommun VALUES ('2582','25','Bodens kommun',?)", (b"ignored",))
                statements = []
                db.set_trace_callback(statements.append)
                result = reader._project(db)
                db.set_trace_callback(None)
                self.assertEqual(len(statements), 2)
                self.assertIn("substr(geometri,1,8)", statements[0])
                self.assertIn(f"substr(geometri,1,{49 if envelope else 17})", statements[1])
                self.assertEqual(result["header_summary"]["prefix_bytes"], 49 if envelope else 17)
                self.assertFalse(result["actual_geometry_validated"])
                self.assertFalse(result["actual_source_verified"])
            for wrong in (None, "text", b"GP", b"GP\x00\xff" + b"x"*40):
                db.execute("UPDATE kommun SET geometri=? WHERE kommunkod='2580'", (wrong,))
                with self.assertRaises(boundary.Blocked):
                    reader._project(db)
            db.execute("INSERT INTO kommun VALUES (?,?,?,?)", (*reader.TARGET, blob(True)))
            with self.assertRaisesRegex(boundary.Blocked, "boundary_target_count"):
                reader._project(db)
            db.execute("DELETE FROM kommun WHERE kommunkod='2580'")
            with self.assertRaisesRegex(boundary.Blocked, "boundary_target_count"):
                reader._project(db)
        with patch.object(boundary, "read_pinned") as forbidden:
            with self.assertRaisesRegex(boundary.Blocked, "deadline"):
                reader.review_local_pair("no", "no", deadline=time.monotonic()-1)
            with patch.object(reader, "EXPECTED_RUNTIME", ((0, 0, 0), "0")):
                with self.assertRaisesRegex(boundary.Blocked, "runtime"):
                    reader.review_local_pair("no", "no", deadline=time.monotonic()+10)
            forbidden.assert_not_called()
        # Real SQLite, ZIP and cleanup using entirely invented census fixture.
        with tempfile.TemporaryDirectory() as d:
            gpkg = pathlib.Path(d) / boundary.MEMBER
            archive = pathlib.Path(d) / boundary.ZIP_NAME
            with sqlite3.connect(gpkg) as db:
                db.execute("PRAGMA application_id=1196444487")
                db.execute("PRAGMA user_version=10400")
                db.execute("CREATE TABLE gpkg_contents(table_name,data_type,srs_id)")
                db.execute("CREATE TABLE gpkg_geometry_columns(table_name,column_name,geometry_type_name,srs_id,z,m)")
                db.execute("CREATE TABLE gpkg_spatial_ref_sys(organization,organization_coordsys_id,srs_id)")
                db.execute("INSERT INTO gpkg_spatial_ref_sys VALUES ('EPSG',3006,3006)")
                for name in boundary.COUNTS:
                    db.execute(f"CREATE TABLE {name}(kommunkod TEXT,lanskod TEXT,beslutatnamn TEXT,referensdatumfran TEXT,referensdatumtill TEXT,geometri MULTIPOLYGON)")
                    db.execute("INSERT INTO gpkg_contents VALUES (?,'features',3006)", (name,))
                    db.execute("INSERT INTO gpkg_geometry_columns VALUES (?,'geometri','MULTIPOLYGON',3006,0,0)", (name,))
                counties = [f"{i:02}" for i in range(1,21)] + ["25"]
                db.executemany("INSERT INTO lan VALUES (NULL,?,?,?,?,NULL)",
                               [(c, "Norrbottens län" if c=="25" else "fixture", boundary.START, boundary.END) for c in counties])
                db.execute("INSERT INTO rike VALUES (NULL,NULL,NULL,?,?,NULL)", (boundary.START,boundary.END))
                rows = [(f"{c}{i:02}",c,"fixture",boundary.START,boundary.END,None)
                        for c in counties[:20] for i in range(14)]
                rows += [(f"25{i:02}","25","fixture",boundary.START,boundary.END,None) for i in range(8)]
                rows += [(*reader.TARGET,boundary.START,boundary.END,blob(True)),
                         ("2582","25","Bodens kommun",boundary.START,boundary.END,None)]
                db.executemany("INSERT INTO kommun VALUES (?,?,?,?,?,?)", rows)
            db.close()
            with zipfile.ZipFile(archive,"w") as z:
                z.write(gpkg,boundary.MEMBER)
            gp, zp = gpkg.read_bytes(), archive.read_bytes()
            exact_runtime = (tuple(sys.version_info[:3]), sqlite3.sqlite_version)
            with patch.object(reader,"EXPECTED_RUNTIME",exact_runtime):
                with self.assertRaisesRegex(boundary.Blocked,"byte_pin_mismatch"):
                    reader.review_local_pair(archive,gpkg,deadline=time.monotonic()+10)
                with patch.multiple(boundary, ZIP_BYTES=len(zp), ZIP_SHA=boundary.digest(zp),
                                    GPKG_BYTES=len(gp), GPKG_SHA=boundary.digest(gp)):
                    result = reader.review_local_pair(archive,gpkg,deadline=time.monotonic()+10)
                    self.assertTrue(result["source_byte_pin_verified"])
                    self.assertEqual(result["source_census"]["layer_counts"], boundary.COUNTS)
                    self.assertEqual(result["header_summary"]["prefix_bytes"],49)
                    self.assertTrue(result["temporary_database_cleanup_complete"])
                    for key in ("hard_deadline_verified","input_copy_cleanup_verified",
                                "physical_page_reads_bounded_to_prefix","actual_cell_selected",
                                "actual_geometry_validated","geometry_read_authorized",
                                "download_authorized"):
                        self.assertFalse(result[key],key)
                    gpkg.write_bytes(gp+b"x")
                    with self.assertRaisesRegex(boundary.Blocked,"byte_pin_mismatch"):
                        reader.review_local_pair(archive,gpkg,deadline=time.monotonic()+10)
        result = subprocess.run([sys.executable,"-I","-S","-B",str(script),"--owner-approved"],
                                capture_output=True,timeout=5)
        self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                         (2,b'{"decision":"HOLD","reason":"supervised_reader_required"}',b""))

        self.exercise_laser_boundary_transfer_rehearsal()

    def exercise_laser_boundary_transfer_rehearsal(self):
        import os
        import shutil
        from scripts import sentinel_reference_laser_boundary_transfer_rehearsal as transfer
        script = pathlib.Path(transfer.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "f8583e8ac8f74de64628dd323cb7628088120eaff64d61563285b69ff4746769")
        def check(r):
            self.assertEqual(r["decision"], "HOLD")
            for key in ("actual_transport_verified","actual_cleanup_verified",
                        "actual_hard_deadline_verified","actual_source_read",
                        "owner_approval_consumed","actual_cell_selected"):
                self.assertFalse(r[key],key)
            self.assertEqual((r["network_requests"],r["raster_requests"]),(0,0))
        for args in (("bad",10),("complete",True),("complete",float("nan")),("complete",300)):
            r=transfer.rehearse_boundary_transfer(*args)
            check(r)
            self.assertFalse(r["worker_started"])
        result = subprocess.run([sys.executable,"-I","-S","-B",str(script),"--owner-approved"],
                                capture_output=True,timeout=5)
        self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                         (2,b'{"decision":"HOLD","reason":"inert_boundary_transfer_rehearsal"}',b""))
        if os.name!="posix" or not shutil.rmtree.avoids_symlink_attacks:
            r=transfer.rehearse_boundary_transfer()
            check(r)
            self.assertEqual(r["reason"],"fixture_platform_unsupported")
            return
        r=transfer.rehearse_boundary_transfer()
        check(r)
        self.assertTrue(r["synthetic_accepted"])
        self.assertEqual(r["synthetic_attempts"],[1,1])
        for key in ("worker_exit_confirmed","worker_handle_released",
                    "stage_cleanup_observed","completed_within_budget"):
            self.assertTrue(r[key],key)
        for scenario in ("short","overflow","drift","crash","extra_artifact","symlink","receipt_missing"):
            with self.subTest(scenario=scenario):
                r=transfer.rehearse_boundary_transfer(scenario)
                check(r)
                self.assertFalse(r["synthetic_accepted"])
                self.assertEqual(r["synthetic_attempts"],[1,1])
                self.assertTrue(r["worker_exit_confirmed"])
                self.assertTrue(r["stage_cleanup_observed"])
        for scenario,marker,attempts in (("first_stall",1,[1,0]),("second_stall",2,[1,1]),
                                         ("after_receipt_stall",3,[1,1])):
            with self.subTest(scenario=scenario):
                r=transfer.rehearse_boundary_transfer(scenario,3.5)
                check(r)
                self.assertFalse(r["synthetic_accepted"])
                self.assertTrue(r["timed_out"])
                self.assertEqual(r["stall_marker"],marker)
                self.assertEqual(r["synthetic_attempts"],attempts)
                self.assertTrue(r["worker_exit_confirmed"])
                self.assertTrue(r["worker_handle_released"])
                self.assertTrue(r["stage_cleanup_observed"])
        # Deliberately deny cleanup, then remove only our invented fixture.
        paths=[]
        def fail(root):
            paths.append(root)
            raise OSError("fixture_cleanup_denied")
        try:
            with patch.object(transfer.shutil,"rmtree",side_effect=fail):
                r=transfer.rehearse_boundary_transfer()
            check(r)
            self.assertEqual(r["reason"],"fixture_cleanup_unverified")
            self.assertFalse(r["stage_cleanup_observed"])
            self.assertFalse(r["synthetic_accepted"])
            self.assertEqual(len(paths),1)
        finally:
            for root in paths:
                shutil.rmtree(root)

    def exercise_laser_archive_restore_contract(self):
        import json
        from scripts import sentinel_reference_laser_archive_restore_contract as restore
        from scripts import sentinel_reference_laser_private_archive_contract as archive
        script = pathlib.Path(restore.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "97f02fc90dc1a5ca352165d5c2dddc4036d4bf4bdfe3f826a81b081f9e8f3a84")
        source, prior, dest = "fixture-source","fixture-older","fixture-recovery"
        payloads={"A.tif":b"abc","b.tif":b"12345"}
        def digest(raw):
            return hashlib.sha256(raw).hexdigest()
        def canon(obj):
            return digest(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii"))
        def row(g,name,raw):
            return dict(generation=g,name=name,declared_bytes=len(raw),sha256=digest(raw))
        entries=[dict(name=n,declared_bytes=len(b),sha256=digest(b),
                      retrieved_utc="2025-01-02T00:00:00Z",remote_modified_utc=None,
                      scan_date=None,scan_date_source="unverified") for n,b in payloads.items()]
        fixture=dict(scope="fixture-small-sample",generation=source,entries=entries,
                     prior=[dict(generation=prior,name="old.tif")],synthetic_only=True,prior_complete=True,
                     capacity=dict(local_free_bytes=100,cloud_free_bytes=100,local_reserve_bytes=0,
                                   cloud_reserve_bytes=0,transfer_budget_bytes=8))
        pin=canon(dict(scope=fixture["scope"],generation=source,entries=entries,synthetic_only=True))
        copies=[dict(name=n,staged=b,archive=b,working=b,archive_local_available=True,
                     working_local_available=True,sync_complete=True) for n,b in payloads.items()]
        self.assertEqual(archive.verify_synthetic_copies(fixture,copies)["synthetic_manifest_sha256"],pin)
        archived=[row(prior,"old.tif",b"old")]+[row(source,n,b) for n,b in payloads.items()]
        working=[row("fixture-work-old","old.tif",b"keep")]
        recovered=working+[row(dest,n,b) for n,b in payloads.items()]
        obs=[dict(name=n,archive=b,recovered=b,read_attempts=1,create_attempts=1,
                  readback_attempts=1,create_only_observed=True) for n,b in payloads.items()]
        cap=dict(local_free_bytes=21,local_reserve_bytes=5,read_budget_bytes=8)
        args=[fixture,pin,dest,archived,copy.deepcopy(archived),working,recovered,obs,cap]
        original=copy.deepcopy(args)
        def run(changes=None,complete=True,reason="synthetic_restore_verified"):
            a=copy.deepcopy(args)
            if changes: changes(a)
            before=copy.deepcopy(a)
            r=restore.rehearse_restore(*a,inventories_complete=complete)
            self.assertEqual(a,before)
            self.assertEqual(r["reason"],reason)
            self.assertEqual(r["decision"],"HOLD")
            self.assertEqual(r["synthetic_restore_verified"],reason=="synthetic_restore_verified")
            for key in ("actual_readback_verified","actual_recovery_verified",
                        "actual_prior_generation_preserved","actual_storage_write_authorized",
                        "actual_restore_authorized","actual_delete_authorized","owner_approval_consumed"):
                self.assertFalse(r[key],key)
            self.assertEqual(r["network_requests"],0)
            if reason!="synthetic_restore_verified":
                self.assertIsNone(r["synthetic_restore_receipt"])
            return r
        with patch("builtins.open",side_effect=AssertionError("unexpected_io")), \
                patch("socket.socket",side_effect=AssertionError("unexpected_network")):
            r=run()
            receipt=r["synthetic_restore_receipt"]
            self.assertEqual((receipt["files"],receipt["read_bytes"],receipt["additional_local_bytes"]),(2,8,16))
            self.assertTrue(receipt["archive_snapshot_unchanged"])
            def ordered(rows):
                return sorted(rows,key=lambda x:(x["generation"],x["name"]))
            expected=canon(dict(version="fixture-restore-v1",manifest_sha256=pin,source_generation=source,
                                recovery_generation=dest,archive_inventory_sha256=canon(ordered(archived)),
                                working_before_sha256=canon(ordered(working)),working_after_sha256=canon(ordered(recovered)),
                                files=2,read_bytes=8,additional_local_bytes=16,local_reserve_bytes=5))
            self.assertEqual(receipt["receipt_sha256"],expected)
            self.assertEqual(run(lambda a:a[4].reverse())["synthetic_restore_receipt"],receipt)
            run(complete=False,reason="restore_inventory_incomplete")
            run(lambda a:a.__setitem__(1,"0"*64),reason="restore_manifest_pin_mismatch")
            run(lambda a:a[0]["entries"][0].update(sha256=digest(b"bad")),reason="restore_manifest_pin_mismatch")
            run(lambda a:a.__setitem__(2,source),reason="restore_generation_collision")
            run(lambda a:a.__setitem__(2,"fixture-work-old"),reason="restore_generation_collision")
            run(lambda a:a[4].pop(0),reason="restore_archive_changed")
            run(lambda a:a[4][1].update(name="a.tif"),reason="restore_archive_changed")
            run(lambda a:(a[3].pop(0),a[4].pop(0)),reason="restore_prior_generation_missing")
            run(lambda a:(a[3].pop(),a[4].pop()),reason="restore_source_inventory_mismatch")
            run(lambda a:a[4].append(dict(a[4][1],name="a.tif")),reason="restore_inventory_duplicate")
            run(lambda a:a[6].pop(0),reason="restore_working_inventory_mismatch")
            run(lambda a:a[6].append(row(dest,"extra.tif",b"x")),reason="restore_working_inventory_mismatch")
            run(lambda a:a[7][0].update(archive=b"abd",recovered=b"abd"),reason="restore_digest_mismatch")
            run(lambda a:a[7][0].update(recovered=b"abd"),reason="restore_digest_mismatch")
            run(lambda a:a[7][0].update(archive=b"ab"),reason="restore_size_mismatch")
            run(lambda a:a[7][0].update(read_attempts=2),reason="restore_attempt_count")
            run(lambda a:a[7][0].update(create_attempts=True),reason="restore_attempt_count")
            run(lambda a:a[7][0].update(create_only_observed=False),reason="restore_create_only_unverified")
            run(lambda a:a[7].pop(),reason="restore_observation_shape")
            run(lambda a:a[7][1].update(name="A.tif"),reason="restore_observation_identity")
            run(lambda a:a[8].update(read_budget_bytes=7),reason="restore_read_budget")
            run(lambda a:a[8].update(local_free_bytes=20),reason="restore_local_capacity")
            run(lambda a:a[8].update(local_free_bytes=True),reason="restore_capacity_value")
        self.assertEqual(args,original)
        result=subprocess.run([sys.executable,"-I","-S","-B",str(script),"--owner-approved"],
                              capture_output=True,timeout=5)
        self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                         (2,b'{"decision":"HOLD","reason":"inert_archive_restore_contract"}',b""))

    def exercise_laser_archive_chain_contract(self):
        import json
        from scripts import sentinel_reference_laser_archive_chain_contract as chain
        from scripts import sentinel_reference_laser_archive_target_contract as route
        from scripts import sentinel_reference_laser_archive_selection_contract as selection
        script=pathlib.Path(chain.__file__)
        self.assertEqual(hashlib.sha256(script.read_bytes()).hexdigest(),
                         "3b68fd1ba5b0c5b59fa2a0cbb36ad0c1708181a1d0eab825b124a59c718b8a7c")
        generation="fixture-private-generation"
        source={"a.tif":b"abc","b.tif":b"12345"}
        def digest(raw): return hashlib.sha256(raw).hexdigest()
        def canon(obj):
            return digest(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii"))
        def row(g,n,b):
            return dict(generation=g,name=n,declared_bytes=len(b),sha256=digest(b))
        raw=b"type=file;size=3; a.tif\r\ntype=file;size=5; b.tif\r\n"
        transcript=[dict(phase=p,value=v,elapsed_ms=i) for i,(p,v) in enumerate([
            ("greeting",220),("explicit_tls",234),("peer_verified",True),("fixture_authenticated",230),
            ("pbsz_zero",200),("protected_data",200),("single_inventory_start",150),
            ("data_peer_verified",True),("inventory_data",[raw]),("inventory_complete",226),("session_closed",221)])]
        selected=selection.select_synthetic(transcript,generation,list(source))["synthetic_selection_sha256"]
        self.assertEqual(selected,canon(dict(version="fixture-selection-v1",generation=generation,
                                             scope="fixture-small-sample",wire_sha256=digest(raw),names=list(source))))
        entries=[dict(name=n,declared_bytes=len(b),sha256=digest(b),retrieved_utc="2025-01-02T00:00:00Z",
                      remote_modified_utc=None,scan_date=None,scan_date_source="unverified") for n,b in source.items()]
        fixture=dict(scope="fixture-small-sample",generation=generation,entries=entries,prior=[],synthetic_only=True,
                     prior_complete=True,capacity=dict(local_free_bytes=30,cloud_free_bytes=13,local_reserve_bytes=6,
                                                      cloud_reserve_bytes=5,transfer_budget_bytes=8))
        copies=[dict(name=n,staged=b,archive=b,working=b,archive_local_available=True,
                     working_local_available=True,sync_complete=True) for n,b in source.items()]
        manifest=route._fixture_manifest([3,5])
        plan=dict(route.PLAN,manifest_sha256=digest(manifest))
        local=dict(free_bytes=30,reserve_bytes=6,transfer_budget_bytes=8)
        target=dict(kind="onedrive",fixture_target=route.TARGETS["onedrive"],private=True,separate_scope=True,
                    synthetic_only=True,exact_quota_free_bytes=13,cloud_reserve_bytes=5)
        azure=dict(kind="azure_blob",fixture_target=route.TARGETS["azure_blob"],private=True,separate_scope=True,
                   synthetic_only=True,allocation_ceiling_bytes=13,cloud_reserve_bytes=5,estimated_all_in_minor=1,
                   spend_ceiling_minor=1,currency="SEK",cost_scope_complete=True)
        args=[transcript,selected,fixture,copies,plan,manifest,local,target]
        archived=[row(generation,n,b) for n,b in source.items()]
        recovery=dict(generation="fixture-recovered",archive_before=archived,archive_after=copy.deepcopy(archived),
                      working_before=[],working_after=[row("fixture-recovered",n,b) for n,b in source.items()],
                      observations=[dict(name=n,archive=b,recovered=b,read_attempts=1,create_attempts=1,
                                         readback_attempts=1,create_only_observed=True) for n,b in source.items()],
                      capacity=dict(local_free_bytes=21,local_reserve_bytes=5,read_budget_bytes=8),
                      inventories_complete=True)
        original=copy.deepcopy((args,recovery))
        def check(r,reason):
            self.assertEqual(r["reason"],reason)
            self.assertEqual(r["decision"],"HOLD")
            for key in ("actual_selection_verified","actual_archive_verified","actual_recovery_verified",
                        "actual_target_capacity_verified","actual_storage_write_authorized",
                        "actual_download_authorized","actual_restore_authorized","owner_approval_consumed"):
                self.assertFalse(r[key],key)
            self.assertEqual((r["network_requests"],r["storage_writes"]),(0,0))
            if reason not in ("synthetic_archive_retained","synthetic_archive_chain_verified"):
                self.assertIsNone(r["synthetic_retained_receipt"])
                self.assertIsNone(r["synthetic_chain_receipt"])
        with patch("builtins.open",side_effect=AssertionError("unexpected_io")), \
                patch("socket.socket",side_effect=AssertionError("unexpected_network")):
            retained=chain.retain_synthetic(*args)
            check(retained,"synthetic_archive_retained")
            pin=retained["synthetic_retained_receipt"]
            binding=selection.verify_synthetic_binding(transcript,selected,fixture,copies)
            expected=canon(dict(version="fixture-retained-archive-v1",generation=generation,selection_sha256=selected,
                                archive_manifest_sha256=binding["synthetic_manifest_sha256"],
                                archive_binding_sha256=binding["synthetic_binding_sha256"],
                                route_manifest_sha256=digest(manifest),local=local,target=target,
                                route_envelope=dict(target_kind="onedrive",sample_files=2,source_bytes=8,
                                                    local_copy_bytes=24,cloud_bytes=8)))
            self.assertEqual(pin,expected)
            def run(change=None,reason="synthetic_archive_chain_verified",retained_pin=pin):
                a,rec=copy.deepcopy((args,recovery))
                if change: change(a,rec)
                before=copy.deepcopy((a,rec))
                r=chain.recover_synthetic(retained_pin,*a,rec)
                self.assertEqual((a,rec),before)
                check(r,reason)
                return r
            r=run()
            self.assertEqual((r["synthetic_chain_receipt"]["files"],r["synthetic_chain_receipt"]["read_bytes"],
                              r["synthetic_chain_receipt"]["additional_local_bytes"]),(2,8,16))
            self.assertEqual(r["synthetic_chain_receipt"]["target_kind"],"onedrive")
            self.assertEqual(run()["synthetic_chain_receipt"],r["synthetic_chain_receipt"])
            alternate=copy.deepcopy(args)
            alternate[7]=azure
            alt=chain.retain_synthetic(*alternate)
            check(alt,"synthetic_archive_retained")
            self.assertNotEqual(pin,alt["synthetic_retained_receipt"])
            run(lambda a,r:a.__setitem__(7,azure),"chain_retained_receipt_mismatch")
            a=run(lambda a,r:a.__setitem__(7,azure),retained_pin=alt["synthetic_retained_receipt"])
            self.assertEqual(a["synthetic_chain_receipt"]["target_kind"],"azure_blob")
            run(retained_pin="0"*64,reason="chain_retained_receipt_mismatch")
            run(lambda a,r:a.__setitem__(1,"0"*64),"selection_receipt_mismatch")
            run(lambda a,r:a[3][0].update(archive=b"abd"),"copy_digest_mismatch")
            run(lambda a,r:a[6].update(free_bytes=31),"chain_local_capacity_mismatch")
            run(lambda a,r:a[7].update(exact_quota_free_bytes=14),"chain_cloud_capacity_mismatch")
            run(lambda a,r:a[4].update(fallback=True),"chain_private_target_required")
            run(lambda a,r:a.__setitem__(5,route._fixture_manifest([5,3])),"chain_private_target_required")
            run(lambda a,r:a.__setitem__(7,dict(kind="local_only",fixture_target=route.TARGETS["local_only"],
                                               private=True,separate_scope=True,synthetic_only=True)),
                "chain_private_target_required")
            run(lambda a,r:r["archive_after"].pop(),"restore_archive_changed")
            run(lambda a,r:r["observations"][0].update(recovered=b"abd"),"restore_digest_mismatch")
            run(lambda a,r:r["capacity"].update(local_free_bytes=20),"restore_local_capacity")
            run(lambda a,r:r.update(extra=True),"chain_recovery_shape")
        self.assertEqual((args,recovery),original)
        result=subprocess.run([sys.executable,"-I","-S","-B",str(script),"--owner-approved"],
                              capture_output=True,timeout=5)
        self.assertEqual((result.returncode,result.stdout.strip(),result.stderr),
                         (2,b'{"decision":"HOLD","reason":"inert_archive_chain_contract"}',b""))

    def test_success_is_still_blocked(self):
        self.check("synthetic_documentary_binding_complete", consistent=True)
        self.exercise_disposable_review_contract()
        self.exercise_windows_chain_policy_contract()
        self.exercise_archive_target_contract()
        self.exercise_laser_archive_restore_contract()
        self.exercise_laser_archive_chain_contract()
        self.exercise_catalog_review_contract()
        self.exercise_source_scope_contract()
        self.exercise_laser_local_pilot_contract()
        self.exercise_laser_delivery_pair_contract()
        self.exercise_raster_qa_contract()
        self.exercise_laser_scan_date_contract()
        self.exercise_laser_sentinel_overlap_contract()
        self.exercise_laser_reference_support_contract()
        self.exercise_laser_change_metric_contract()
        self.exercise_laser_change_features_contract()
        self.exercise_laser_clearcut_candidate_contract()
        self.exercise_laser_thinning_candidate_contract()
        self.exercise_laser_two_class_candidate_contract()
        self.exercise_laser_two_class_metric_contract()
        self.exercise_laser_calibration_holdout_contract()
        self.exercise_laser_map_projection_contract()
        self.exercise_laser_shared_review_contract()
        self.exercise_windows_bootstrap()
        self.exercise_windows_census()
        self.exercise_windows_wire()
        self.exercise_windows_native_abi()
        self.exercise_windows_owner_preflight()
        self.exercise_windows_owner_preflight_supervisor()
        self.exercise_native_file_contract()
        self.exercise_linux_namespace_fixture()
        self.exercise_windows_appcontainer_fixture()
        self.exercise_windows_wire_external_deadline()
        for version in ("TLSv1.2", "TLSv1.3"):
            with self.subTest(version=version):
                o = self.connection_fixture()
                o["control"]["tls_version"] = o["data"]["tls_version"] = version
                with ExitStack() as stack:
                    for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo",
                                   "ssl.SSLContext", "ssl.create_default_context"):
                        guard = stack.enter_context(patch(target, side_effect=AssertionError("offline only")))
                        self.addCleanup(guard.assert_not_called)
                    self.connection_check("synthetic_connection_policy_complete", observation=o,
                                          consistent=True)

    def test_no_default_or_inferred_provenance(self):
        for key in gate.EVIDENCE_FIELDS:
            for label in ("default", "inferred", "guessed", "observed_live", None):
                with self.subTest(key=key, label=label):
                    r = copy.deepcopy(self.review)
                    r["provenance"][key] = label
                    self.check("direct_documentary_evidence_required", review=r)
                    self.connection_check("direct_documentary_evidence_required", review=r, documentary=False)

    def test_missing_provenance(self):
        del self.review["provenance"]["port"]
        self.check("direct_documentary_evidence_required")

    def test_changed_evidence(self):
        self.check("evidence_binding_mismatch", evidence=self.evidence + b"changed")
        self.connection_check("evidence_binding_mismatch", evidence=self.evidence + b"changed", documentary=False)

    def test_invalid_evidence(self):
        for value in (b"", b"x" * (gate.MAX_EVIDENCE_BYTES + 1), "text", bytearray(b"x")):
            self.check("evidence_invalid", evidence=value)

    def test_provider_host_rejected(self):
        self.review["host"] = gate.DOCUMENTED_HOST
        self.check("scope_or_terms_mismatch")
        self.connection_check("scope_or_terms_mismatch", documentary=False)

    def test_legacy_or_broad_account_rejected(self):
        for scope in ("legacy_nh", "all_products", None):
            self.review["account_scope"] = scope
            self.check("scope_or_terms_mismatch")
            self.connection_check("scope_or_terms_mismatch", documentary=False)

    def test_terms_are_separate(self):
        for value in (False, None, 1, "true"):
            self.review["terms_reviewed"] = value
            self.check("scope_or_terms_mismatch")
            self.connection_check("scope_or_terms_mismatch", documentary=False)

    def test_scope_is_exact_and_strictly_typed(self):
        for key, value in (("directory", "product_directory"), ("mlsd_limit", 2),
                           ("mlsd_limit", True), ("cwd_limit", 1), ("retr_limit", 1),
                           ("retry_limit", 1)):
            with self.subTest(key=key, value=value):
                r = copy.deepcopy(self.review)
                r["scope"][key] = value
                self.check("scope_or_terms_mismatch", review=r)

    def test_mode_missing_or_unknown(self):
        for mode in (None, "ftps", "auto", "plain_ftp"):
            self.review["mode"] = mode
            self.check("mode_unresolved")
            self.connection_check("mode_unresolved", documentary=False)

    def test_implicit_documented_but_not_rehearsed(self):
        self.review["mode"] = "implicit_tls"
        self.candidate["mode"] = "implicit_tls"
        self.check("transport_mode_not_rehearsed")
        self.connection_check("transport_mode_not_rehearsed", documentary=False)

    def test_port_missing_or_invalid(self):
        for port in (None, "21", True, 0, 65536, 21.0):
            self.review["port"] = port
            self.check("port_unresolved")
            self.connection_check("port_unresolved", documentary=False)

    def test_no_default_port_substitution(self):
        for p in (21, 990):
            self.candidate["port"] = p
            self.check("candidate_profile_mismatch")
            self.connection_check("candidate_profile_mismatch", documentary=False)

    def test_candidate_exact_binding(self):
        for key, value in (("host", gate.DOCUMENTED_HOST), ("mode", "implicit_tls"),
                           ("synthetic_only", 1), ("port", 23456.0)):
            c = dict(self.candidate, **{key: value})
            self.check("candidate_profile_mismatch", candidate=c)
        self.check("candidate_profile_mismatch", candidate=dict(self.candidate, retry=True))
        self.connection_check("candidate_profile_mismatch", candidate=dict(self.candidate, retry=True),
                              documentary=False)
        # One exact artificial resolution, no second address or peer fallback.
        for key, value in (("host", gate.DOCUMENTED_HOST), ("record_type", "AAAA"),
                           ("attempts", 2), ("attempts", True), ("elapsed_ms", 2001),
                           ("elapsed_ms", -1), ("elapsed_ms", True)):
            with self.subTest(resolution=key, value=value):
                o = self.connection_fixture()
                o["resolution"][key] = value
                self.connection_check("synthetic_resolution_mismatch", observation=o)
        for answers in ([], ["192.0.2.41", "192.0.2.42"], ["192.0.2.41", "192.0.2.41"],
                        ["127.0.0.1"], ["10.0.0.1"], ["169.254.1.1"], ["8.8.8.8"],
                        ["2001:db8::1"], ["::ffff:192.0.2.41"], ["192.0.2.041"],
                        ["192.0.2.0"], ["203.0.113.255"], [True], "192.0.2.41"):
            with self.subTest(answers=answers):
                o = self.connection_fixture()
                o["resolution"]["answers"] = answers
                self.connection_check("synthetic_resolution_answer_rejected", observation=o)
        for key, value in (("address", "192.0.2.42"), ("port", 990), ("port", True),
                           ("hostname", gate.DOCUMENTED_HOST), ("certificate_verified", False),
                           ("hostname_verified", 1), ("context_id", "different"),
                           ("tls_version", "TLSv1.1"), ("session_reused", True),
                           ("elapsed_ms", 10001)):
            with self.subTest(control=key, value=value):
                o = self.connection_fixture()
                o["control"][key] = value
                self.connection_check("synthetic_control_peer_or_tls_mismatch", observation=o)
        for value in (None, True, 21, 65536, 23456, "23457"):
            with self.subTest(epsv=value):
                o = self.connection_fixture()
                o["epsv_port"] = value
                self.connection_check("synthetic_epsv_port_rejected", observation=o)
        for key, value in (("address", "192.0.2.42"), ("port", 23458),
                           ("hostname", "different.invalid"), ("certificate_verified", False),
                           ("hostname_verified", False), ("context_id", "different"),
                           ("tls_version", "TLSv1.2"), ("session_reused", False),
                           ("elapsed_ms", -1)):
            with self.subTest(data=key, value=value):
                o = self.connection_fixture()
                o["data"][key] = value
                self.connection_check("synthetic_data_peer_or_tls_mismatch", observation=o)
        for phase, value in (("control", 40), ("data", 99)):
            with self.subTest(phase=phase):
                o = self.connection_fixture()
                o[phase]["elapsed_ms"] = value
                self.connection_check("synthetic_connection_order_rejected", observation=o)
        o = self.connection_fixture()
        o["control"]["elapsed_ms"] = 2051
        o["data"]["elapsed_ms"] = 2052
        self.connection_check("synthetic_resolution_stale", observation=o)
        for key in ("resolution", "control", "data", "epsv_port"):
            with self.subTest(missing=key):
                o = self.connection_fixture()
                del o[key]
                self.connection_check("synthetic_observation_shape", observation=o)

    def test_extra_authorization_or_credentials_rejected(self):
        for key in ("owner_approved", "password"):
            self.check("synthetic_review_required", review=dict(self.review, **{key: "fixture"}))
            self.connection_check("synthetic_review_required",
                                  review=dict(self.review, **{key: "fixture"}), documentary=False)
        # Each forbidden trust relaxation and type alias must fail independently.
        for key, value in (("trust_source", "custom"), ("verify_certificate", False),
                           ("verify_hostname", 1), ("common_name_fallback", True),
                           ("custom_ca", True), ("fixture_ca", True),
                           ("certificate_override", True), ("keylog", True), ("proxy", True),
                           ("environment_override", True), ("minimum_tls", "TLSv1.1"),
                           ("maximum_tls", "auto"), ("resolution_attempts", 2),
                           ("control_connect_attempts", True), ("data_connect_attempts", 2),
                           ("fallback", True), ("synthetic_only", False)):
            with self.subTest(policy=key, value=value):
                policy = dict(gate.FIXTURE_TRUST_POLICY, **{key: value})
                self.connection_check("synthetic_trust_policy_mismatch", policy=policy)
        with self.assertRaises(TypeError):
            gate.FIXTURE_TRUST_POLICY["verify_certificate"] = False
        for extra in ("password", "trust_path", "owner_approved"):
            self.connection_check("synthetic_trust_policy_mismatch",
                                  policy=dict(gate.FIXTURE_TRUST_POLICY, **{extra: "fixture"}))

    def test_cli_inert_even_with_arguments(self):
        script = pathlib.Path(gate.__file__)
        for args in ([], ["--confirm-owner-one-shot"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout.strip(), b'{"status":"blocked","reason":"documentary_review_only","network_requests":0}')
            self.assertFalse(result.stderr)
