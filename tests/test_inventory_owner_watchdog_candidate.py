"""Synthetic children only, including a Windows-only native fixture replay."""
import base64
import hashlib
import itertools
import json
import os
from pathlib import Path
import sys
import time
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from inventory_owner_watchdog_candidate import MAX_WIRE, supervise_fixture

NOW = "2026-12-21T08:00:00Z"


def receipt():
    rows = []
    for alias, count, scope, why in (
        ("boden_property", 1, True, "residency_evidence_missing"),
        ("planned_harvest", 0, True, "candidate_not_observed"),
        ("completed_harvest", None, False, "scope_not_covered"),
    ):
        rows.append(dict(dataset_alias=alias, candidate_count=count, scope_covered=scope,
                         status="unknown", reason=why, physical_residency_verified=False,
                         file_read_authorized=False))
    payload = dict(schema_version="status-candidate-1", report_state="metadata_ready",
                   reason="fresh_complete_declared_scope", observed_at_utc="2026-12-21T07:00:00Z",
                   max_age_hours=36, datasets=rows, physical_residency_verified=False,
                   file_read_authorized=False)
    return seal(payload)


def seal(payload):
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return dict(decision="candidate", byte_count=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                base64=base64.b64encode(raw).decode())


class Watchdog(unittest.TestCase):
    def run_child(self, code, timeout=5, now=NOW):
        return supervise_fixture([sys.executable, "-I", "-c", code], now, timeout)

    def send(self, raw, now=NOW):
        return self.run_child("import sys; sys.stdout.buffer.write(" + repr(raw) + ")", now=now)

    def denied(self, result, why=None):
        self.assertEqual(result["decision"], "HOLD")
        self.assertIsNone(result["receipt"])
        if why is not None:
            self.assertEqual(result["reason"], why)

    def test_exact_receipt(self):
        obj = receipt()
        result = self.send(json.dumps(obj).encode() + b"\r\n")
        self.assertEqual(result["receipt"], obj)
        self.assertEqual(result["decision"], "candidate")

    def test_coverage_matrix_through_bounded_pipes(self):
        # Synthetic public receipts only: fixed child echoes the input wire in
        # short chunks. This exercises the existing supervisor, not a native
        # process-tree or file-reader qualification.
        code = ("import sys\n"
                "data = sys.stdin.buffer.read(12289)\n"
                "out = sys.stdout.buffer\n"
                "for i in range(0, len(data), 17):\n"
                "    out.write(data[i:i+17])\n"
                "    out.flush()\n")
        for states in itertools.product(range(3), repeat=3):
            with self.subTest(states=states):
                payload = json.loads(base64.b64decode(receipt()["base64"]))
                payload["observed_at_utc"] = "2026-12-21T07:00:00.1234567Z"
                for row, state in zip(payload["datasets"], states):
                    row.update(candidate_count=(None, 0, 1)[state],
                               scope_covered=state != 0, status="unknown",
                               reason=("scope_not_covered", "candidate_not_observed",
                                       "residency_evidence_missing")[state])
                obj = seal(payload)
                wire = json.dumps(obj, separators=(",", ":")).encode("ascii") + b"\r\n"
                result = supervise_fixture([sys.executable, "-I", "-c", code], NOW, 5,
                                           fixture_input=wire)
                self.assertEqual(result["decision"], "candidate", result["reason"])
                self.assertEqual(result["receipt"], obj)
                self.assertEqual(result["reason"], "synthetic_receipt_verified")

    def test_shared_reader_evidence_is_not_inventory_authority(self):
        # Exact public schema of #2083's successful hosted C fixture receipt.
        # Neither its success exit nor a valid seal grants inventory authority.
        native = dict(decision="HOLD", reason="reader_windows_fixture_complete",
                      metadata_fixture_passed=True, windows_handle_fixture_passed=True,
                      owner_entrypoint=False, private_files_read=0, network_requests=0,
                      native_binding_authorized=False, actual_runtime_provenance_verified=False,
                      actual_network_isolation_verified=False, certificate_store_accessed=False,
                      census_authorized=False, listing_authorized=False, download_authorized=False)
        self.denied(self.send(json.dumps(native).encode("ascii")), "invalid_receipt")
        self.denied(self.send(json.dumps(seal(native)).encode("ascii")), "invalid_receipt")
        obj = receipt()
        obj["native_fixture_evidence"] = native
        self.denied(self.send(json.dumps(obj).encode("ascii")), "invalid_receipt")

    def test_shared_path_evidence_is_not_inventory_authority(self):
        # Exact public successful path fixture receipt from #2092.
        # Zero payload bytes and successful metadata checks cannot stand in
        # for the file-derived inventory projection.
        native = dict(decision="HOLD", reason="path_windows_complete",
                      metadata_fixture_passed=True, windows_path_fixture_passed=True,
                      owner_entrypoint=False, private_files_read=0, fixture_bytes_read=0,
                      network_requests=0, physical_residency_verified=False,
                      actual_network_isolation_verified=False,
                      actual_runtime_provenance_verified=False,
                      native_binding_authorized=False, census_authorized=False,
                      listing_authorized=False, download_authorized=False)
        self.denied(self.send(json.dumps(native).encode("ascii")), "invalid_receipt")
        self.denied(self.send(json.dumps(seal(native)).encode("ascii")), "invalid_receipt")
        obj = receipt()
        obj["native_path_evidence"] = native
        self.denied(self.send(json.dumps(obj).encode("ascii")), "invalid_receipt")

    def test_complete_frame_followed_by_late_output(self):
        raw = json.dumps(receipt(), separators=(",", ":")).encode("ascii") + b"\n"
        for stream in ("stdout", "stderr"):
            with self.subTest(stream=stream):
                code = ("import sys,time; sys.stdout.buffer.write(" + repr(raw) +
                        "); sys.stdout.flush(); time.sleep(0.05); "
                        "sys." + stream + ".write('synthetic-extra'); sys." + stream + ".flush()")
                self.denied(self.run_child(code))

    def test_nonzero_even_after_receipt(self):
        raw = json.dumps(receipt())
        self.denied(self.run_child("import sys; print(" + repr(raw) + "); sys.exit(7)"), "child_failed")

    def test_stderr_even_after_receipt(self):
        raw = json.dumps(receipt())
        self.denied(self.run_child("import sys; print(" + repr(raw) + "); sys.stderr.write('private')"))

    def test_overflow(self):
        self.denied(self.run_child("import sys; sys.stdout.write('x'*" + str(MAX_WIRE+1) + ")"))

    def test_unterminated_child(self):
        start = time.monotonic()
        result = self.run_child("import time; time.sleep(20)", timeout=1.2)
        self.denied(result)
        self.assertLess(time.monotonic() - start, 3.0)

    def test_receipt_before_hang(self):
        raw = json.dumps(receipt())
        self.denied(self.run_child("import time; print(" + repr(raw) + ",flush=True); time.sleep(20)", timeout=1.2))

    def test_empty_and_extra_lines(self):
        for raw in (b"", b"{}\n{}\n", json.dumps(receipt()).encode() + b"\n\n"):
            with self.subTest(raw_len=len(raw)):
                self.denied(self.send(raw))

    def test_duplicate_keys(self):
        raw = json.dumps(receipt()).encode()
        self.denied(self.send(b'{"decision":"candidate",' + raw[1:]))

    def test_digest_size_base64_mismatch(self):
        for key, value in (("sha256", "0"*64), ("byte_count", True), ("base64", "AAAA")):
            obj = receipt()
            obj[key] = value
            self.denied(self.send(json.dumps(obj).encode()))

    def test_private_extra_field_and_promoted_status(self):
        obj = receipt()
        obj["private_path"] = "fixture-secret"
        self.denied(self.send(json.dumps(obj).encode()))
        payload = json.loads(base64.b64decode(receipt()["base64"]))
        payload["datasets"][0].update(status="local_candidate_hint", reason="ordinary_fixed_volume_metadata")
        self.denied(self.send(json.dumps(seal(payload)).encode()))

    def test_stale(self):
        self.denied(self.send(json.dumps(receipt()).encode(), now="2026-12-23T08:00:00Z"))

    def test_scope_and_spawn_failure(self):
        for command, timeout in ((["python"], 5), ([], 5), ([sys.executable], 121),
                                 ([sys.executable], float("nan"))):
            self.denied(supervise_fixture(command, NOW, timeout), "invalid_fixture_scope")
        missing = str(Path(sys.executable).with_name("nonexistent-inventory-fixture-executable"))
        self.denied(supervise_fixture([missing], NOW, 2), "child_failed")

    @unittest.skipUnless(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true"
                         and os.environ.get("RUNNER_TEMP"), "Disposable Windows CI only")
    def test_supervised_owned_report_read(self):
        # Three independent owned-report producers, no caller-supplied path.
        for case, states in (("uncovered", (0, 0, 0)), ("mixed", (0, 1, 2)),
                             ("observed", (2, 2, 2))):
            with self.subTest(case=case):
                self.assert_supervised_read_case(case, states)

    @unittest.skipUnless(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true"
                         and os.environ.get("RUNNER_TEMP"), "Disposable Windows CI only")
    def test_supervised_owned_report_hardlink_boundary(self):
        # Valid reports must be refused through BOTH names while linked,
        # then accepted after removing the alias, for plain and BOM.
        # Child emits no receipt unless all four denials and cleanup pass.
        self.assert_supervised_read_case("hardlink", (0, 1, 2))

    def assert_supervised_read_case(self, case, states):
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = [str(shell), "-NoLogo", "-NoProfile", "-NonInteractive",
                   "-File", str(SCRIPTS / "test_inventory_owner_status_fixture.ps1"),
                   "-EmitSupervisedReadCase", case]
        result = supervise_fixture(command, NOW, 30)
        self.assertEqual(result["decision"], "candidate", result["reason"])
        self.assertEqual(result["reason"], "synthetic_receipt_verified")
        expected = json.loads(base64.b64decode(receipt()["base64"]))
        expected["observed_at_utc"] = "2026-12-21T07:00:00.1234567Z"
        for row, state in zip(expected["datasets"], states):
            row.update(candidate_count=(None, 0, 1)[state],
                       scope_covered=state != 0,
                       reason=("scope_not_covered", "candidate_not_observed",
                               "residency_evidence_missing")[state])
        obj = result["receipt"]
        raw = base64.b64decode(obj["base64"], validate=True)
        self.assertEqual(len(raw), obj["byte_count"])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), obj["sha256"])
        self.assertEqual(json.loads(raw), expected)
        # Same file-derived receipt must fail under an expired clock.
        self.denied(self.send(json.dumps(obj).encode("ascii"),
                              now="2026-12-23T08:00:00Z"),
                    "invalid_receipt")

    @unittest.skipUnless(os.name == "nt", "Windows native fixture only")
    def test_native_fixture_receipt(self):
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        result = supervise_fixture([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive",
                                    "-File", str(SCRIPTS / "test_inventory_owner_status_fixture.ps1"),
                                    "-EmitReceipt"], NOW)
        self.assertEqual(result["decision"], "candidate", result["reason"])
        self.assertIsNotNone(result["receipt"])


if __name__ == "__main__":
    unittest.main()
