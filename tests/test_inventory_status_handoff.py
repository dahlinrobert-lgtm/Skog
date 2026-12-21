import base64
import copy
import hashlib
import itertools
import os
import json
import unittest
import subprocess
import sys
from pathlib import Path

from scripts.inventory_status_handoff import ALIASES, consume_status
from scripts.property_boden_inventory_triage import project_boden_inventory_triage

NOW = "2026-12-21T08:00:00Z"


def sample():
    return dict(schema_version="status-candidate-1", report_state="metadata_ready",
                reason="fresh_complete_declared_scope", observed_at_utc="2026-12-20T20:00:00.0000000Z",
                max_age_hours=36, physical_residency_verified=False, file_read_authorized=False,
                datasets=[dict(dataset_alias=a, candidate_count=1, scope_covered=True,
                               status=s, reason=r, physical_residency_verified=False,
                               file_read_authorized=False)
                          for a, s, r in zip(ALIASES,
                              ("local_candidate_hint", "remote_or_virtual_hint", "not_fully_local_hint"),
                              ("ordinary_fixed_volume_metadata", "recall_on_open", "offline"))])


class HandoffTest(unittest.TestCase):
    def consume(self, doc, now=NOW):
        return consume_status(json.dumps(doc).encode(), now)

    def hold(self, result, why):
        self.assertEqual(result["report_state"], "unknown")
        self.assertEqual(result["reason"], why)
        self.assertFalse(result["pilot_authorized"])
        self.assertEqual(len(result["datasets"]), 3)
        for row in result["datasets"]:
            self.assertEqual(row["status"], "unknown")
            self.assertFalse(row["physical_residency_verified"])
            self.assertFalse(row["file_read_authorized"])
            self.assertIsNone(row["candidate_count"])

    def test_roundtrip(self):
        doc = sample()
        before = copy.deepcopy(doc)
        result = self.consume(doc)
        self.assertEqual(result["datasets"], doc["datasets"])
        self.assertEqual(result["observed_at_utc"], doc["observed_at_utc"])
        self.assertFalse(result["pilot_authorized"])
        self.assertEqual(doc, before)

    def test_scope_and_missing_are_not_absence(self):
        doc = sample()
        doc["datasets"][0].update(candidate_count=None, scope_covered=False, status="unknown", reason="scope_not_covered")
        doc["datasets"][1].update(candidate_count=0, status="unknown", reason="candidate_not_observed")
        self.assertEqual(self.consume(doc)["datasets"], doc["datasets"])

    def test_time_exact_tick(self):
        doc = sample()
        self.assertEqual(self.consume(doc, "2026-12-22T08:00:00Z")["report_state"], "metadata_ready")
        self.hold(self.consume(doc, "2026-12-22T08:00:00.0000001Z"), "handoff_stale_report")
        self.hold(self.consume(doc, "2026-12-20T19:59:59.9999999Z"), "handoff_future_report")
        self.hold(self.consume(doc, "2026-02-30T00:00:00Z"), "handoff_invalid_reference_time")

    def test_source_unknown(self):
        doc = sample()
        doc.update(report_state="unknown", reason="adapter_disabled", observed_at_utc=None)
        for row in doc["datasets"]:
            row.update(status="unknown", reason="adapter_disabled", candidate_count=None, scope_covered=False)
        self.hold(self.consume(doc), "adapter_disabled")

    def test_no_batch_or_mismatch(self):
        for why in ("residency_evidence_missing", "residency_evidence_mismatch"):
            doc = sample()
            doc["datasets"][0].update(status="unknown", reason=why)
            result = self.consume(doc)
            self.assertEqual(result["datasets"][0]["reason"], why)
            self.assertFalse(result["pilot_authorized"])

    def test_payload_bounds_and_invalid(self):
        self.hold(consume_status(None, NOW), "handoff_unavailable")
        for payload in (b"", b" " * 8193, b"\xff", b"[", b"[]" , b"null",
                        b'{"a":1,"a":2}', b'{"a":NaN}', b"[" * 1500 + b"]" * 1500):
            with self.subTest(payload=payload[:20]):
                self.hold(consume_status(payload, NOW), "handoff_invalid_payload")

    def test_semantic_mutations(self):
        mutations = [
            lambda d: d.update(schema_version="2.1"),
            lambda d: d.update(max_age_hours=37),
            lambda d: d.update(file_read_authorized=True),
            lambda d: d.update(physical_residency_verified=0),
            lambda d: d.update(observed_at_utc=None),
            lambda d: d.update(reason="private-canary"),
            lambda d: d.update(private_path="private-canary"),
            lambda d: d.update(datasets=d["datasets"][:2]),
            lambda d: d["datasets"][1].update(dataset_alias=ALIASES[0]),
            lambda d: d["datasets"][0].update(dataset_alias="private-canary"),
            lambda d: d["datasets"][0].update(candidate_count=True),
            lambda d: d["datasets"][0].update(candidate_count=2),
            lambda d: d["datasets"][0].update(scope_covered=False),
            lambda d: d["datasets"][0].update(reason="offline"),
            lambda d: d["datasets"][0].update(status="verified"),
            lambda d: d["datasets"][0].update(file_read_authorized=True),
            lambda d: d["datasets"][0].update(private_name="private-canary"),
        ]
        for n, mutate in enumerate(mutations):
            with self.subTest(n=n):
                doc = sample()
                mutate(doc)
                result = self.consume(doc)
                self.hold(result, "handoff_invalid_payload")
                self.assertNotIn("private-canary", json.dumps(result))

    def test_duplicate_keys_in_nested_row(self):
        data = json.dumps(sample()).replace('"candidate_count": 1', '"candidate_count": 1, "candidate_count": 1', 1)
        self.hold(consume_status(data.encode(), NOW), "handoff_invalid_payload")

    def test_cli_native_style_wire(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "inventory_status_handoff.py"
        doc = sample()
        for row in doc["datasets"]:
            row.update(status="local_candidate_hint", reason="ordinary_fixed_volume_metadata")
        # Windows PowerShell native pipeline appends CRLF to its compact JSON.
        def invoke(now):
            data = json.dumps(doc, separators=(",", ":")).encode("utf-8") + b"\r\n"
            completed = subprocess.run([sys.executable, str(script), now], input=data,
                                       capture_output=True, check=True, timeout=5)
            self.assertEqual(completed.stderr, b"")
            self.assertEqual(len(completed.stdout.splitlines()), 1)
            return completed.stdout, json.loads(completed.stdout)
        wire, result = invoke("2026-12-20T20:00:00Z")
        self.assertIn(b'"observed_at_utc":"2026-12-20T20:00:00.0000000Z"', wire)
        self.assertEqual(result["datasets"], doc["datasets"])
        self.assertEqual(result["report_state"], "metadata_ready")
        self.assertFalse(result["pilot_authorized"])
        _, stale = invoke("2026-12-22T08:00:00.0000001Z")
        self.hold(stale, "handoff_stale_report")
        for row in doc["datasets"]:
            row.update(status="unknown", reason="residency_evidence_missing")
        wire, legacy = invoke("2026-12-20T20:00:00Z")
        self.assertIn(b'"observed_at_utc":"2026-12-20T20:00:00.0000000Z"', wire)
        self.assertEqual(legacy["datasets"], doc["datasets"])
        self.assertEqual(legacy["report_state"], "metadata_ready")

    @staticmethod
    def matrix_document(states):
        doc = sample()
        doc["observed_at_utc"] = "2026-12-21T07:00:00.1234567Z"
        for row, state in zip(doc["datasets"], states):
            row.update(candidate_count=(None, 0, 1)[state],
                       scope_covered=state != 0, status="unknown",
                       reason=("scope_not_covered", "candidate_not_observed",
                               "residency_evidence_missing")[state])
        return doc

    def test_inventory_coverage_matrix_oracle(self):
        for states in itertools.product(range(3), repeat=3):
            with self.subTest(states=states):
                doc = self.matrix_document(states)
                result = self.consume(doc)
                self.assertEqual(result["report_state"], "metadata_ready")
                self.assertEqual(result["datasets"], doc["datasets"])
                self.assertFalse(result["pilot_authorized"])

    def assert_boden_triage_matrix(self, raw, states):
        result = project_boden_inventory_triage(raw, NOW)
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["source_report_state"], "metadata_ready")
        self.assertEqual(result["source_observed_at_utc"], "2026-12-21T07:00:00.1234567Z")
        self.assertEqual(result["source_reason"], "fresh_complete_declared_scope")
        for flag in ("physical_residency_verified", "file_read_authorized", "pilot_authorized"):
            self.assertIs(result[flag], False)
        self.assertEqual([p["phase"] for p in result["phases"]], ["P0a", "P0b"])
        for phase, indices in zip(result["phases"], ((0, 1), (0, 2))):
            self.assertEqual(phase["decision"], "HOLD")
            self.assertEqual(phase["required_datasets"], [ALIASES[i] for i in indices])
            self.assertEqual(phase["unassessed"], [])
            self.assertEqual(phase["scope_not_covered"], [ALIASES[i] for i in indices if states[i] == 0])
            self.assertEqual(phase["candidate_not_observed"], [ALIASES[i] for i in indices if states[i] == 1])
            self.assertEqual(phase["observed_candidates"], [
                dict(dataset_alias=ALIASES[i], status="unknown", reason="residency_evidence_missing")
                for i in indices if states[i] == 2])
            self.assertEqual(phase["next_evidence"],
                             "physical_residency_and_custody_unverified" if all(states[i] == 2 for i in indices)
                             else "scope_or_candidate_metadata_required")

    def test_boden_triage_27_coverage_states(self):
        for states in itertools.product(range(3), repeat=3):
            with self.subTest(states=states):
                doc = self.matrix_document(states)
                self.assert_boden_triage_matrix(json.dumps(doc).encode(), states)

    def test_boden_triage_hints_never_authorize(self):
        doc = sample()
        result = project_boden_inventory_triage(json.dumps(doc).encode(), NOW)
        for phase, indices in zip(result["phases"], ((0, 1), (0, 2))):
            self.assertEqual(phase["decision"], "HOLD")
            self.assertEqual(phase["next_evidence"], "physical_residency_and_custody_unverified")
            self.assertEqual(phase["observed_candidates"], [
                {field: doc["datasets"][i][field] for field in ("dataset_alias", "status", "reason")}
                for i in indices])
        for flag in ("physical_residency_verified", "file_read_authorized", "pilot_authorized"):
            self.assertIs(result[flag], False)
        # Reordering input cannot change phase requirements or interpretation.
        doc["datasets"].reverse()
        self.assertEqual(project_boden_inventory_triage(json.dumps(doc).encode(), NOW), result)

    def test_boden_triage_unknown_is_not_uncovered_or_absent(self):
        doc = sample()
        raw = json.dumps(doc).encode()
        forged = copy.deepcopy(doc)
        forged["datasets"][0]["private_path"] = "private-canary"
        unknown = copy.deepcopy(doc)
        unknown.update(report_state="unknown", reason="adapter_disabled", observed_at_utc=None)
        for row in unknown["datasets"]:
            row.update(status="unknown", reason="adapter_disabled", candidate_count=None, scope_covered=False)
        cases = ((None, NOW, "handoff_unavailable"),
                 (raw, "2026-12-22T08:00:00.0000001Z", "handoff_stale_report"),
                 (raw, "2026-12-20T19:59:59.9999999Z", "handoff_future_report"),
                 (raw, "bad-clock", "handoff_invalid_reference_time"),
                 (json.dumps(forged).encode(), NOW, "handoff_invalid_payload"),
                 (json.dumps(unknown).encode(), NOW, "adapter_disabled"),
                 (b" " * 8193, NOW, "handoff_invalid_payload"))
        for payload, clock, reason in cases:
            with self.subTest(reason=reason):
                result = project_boden_inventory_triage(payload, clock)
                self.assertEqual(result["source_reason"], reason)
                self.assertIsNone(result["source_observed_at_utc"])
                self.assertEqual(result["source_report_state"], "unknown")
                self.assertEqual(result["decision"], "HOLD")
                self.assertNotIn("private-canary", json.dumps(result))
                for phase in result["phases"]:
                    self.assertEqual(phase["decision"], "HOLD")
                    self.assertEqual(phase["unassessed"], phase["required_datasets"])
                    self.assertEqual(phase["scope_not_covered"], [])
                    self.assertEqual(phase["candidate_not_observed"], [])
                    self.assertEqual(phase["observed_candidates"], [])
                    self.assertEqual(phase["next_evidence"], "valid_fresh_inventory_status_required")
                for flag in ("physical_residency_verified", "file_read_authorized", "pilot_authorized"):
                    self.assertIs(result[flag], False)

    @unittest.skipUnless(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true",
                         "hosted Windows synthetic matrix only")
    def test_inventory_coverage_matrix_actual_producer(self):
        self._assert_actual_matrix("-EmitParityMatrix", file_parity=False)

    @unittest.skipUnless(os.name == "nt" and os.environ.get("GITHUB_ACTIONS") == "true",
                         "hosted Windows synthetic read matrix only")
    def test_inventory_coverage_matrix_exact_owned_reads(self):
        self._assert_actual_matrix("-EmitReadParityMatrix", file_parity=True)

    def _assert_actual_matrix(self, mode, *, file_parity):
        shell = (Path(os.environ["SystemRoot"]) /
                 "System32/WindowsPowerShell/v1.0/powershell.exe")
        script = Path(__file__).resolve().parents[1] / "scripts" / "test_inventory_owner_status_fixture.ps1"
        process = subprocess.run([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive",
                                  "-File", str(script), mode],
                                 capture_output=True, timeout=60, check=True)
        self.assertEqual(process.stderr, b"")
        self.assertLessEqual(len(process.stdout), 131072)
        matrix = json.loads(process.stdout)
        states_list = list(itertools.product(range(3), repeat=3))
        self.assertEqual(len(matrix), len(states_list))
        for states, case in zip(states_list, matrix):
            with self.subTest(states=states):
                keys = {"states", "receipt", "file_parity"} if file_parity else {"states", "receipt"}
                self.assertEqual(set(case), keys)
                if file_parity:
                    self.assertIs(case["file_parity"], True)
                self.assertEqual(tuple(case["states"]), states)
                receipt = case["receipt"]
                self.assertEqual(set(receipt), {"decision", "byte_count", "sha256", "base64"})
                self.assertEqual(receipt["decision"], "candidate")
                raw = base64.b64decode(receipt["base64"], validate=True)
                self.assertTrue(0 < len(raw) <= 8192)
                self.assertEqual(len(raw), receipt["byte_count"])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), receipt["sha256"])
                expected = self.matrix_document(states)
                self.assertEqual(json.loads(raw), expected)
                for sentinel in (b"synthetic-fixture", b".zip", b"root_id", b"relative_path"):
                    self.assertNotIn(sentinel, raw)
                result = consume_status(raw, NOW)
                self.assertEqual(result["report_state"], "metadata_ready")
                self.assertEqual(result["datasets"], expected["datasets"])
                self.assertEqual(result["observed_at_utc"], expected["observed_at_utc"])
                self.assertFalse(result["pilot_authorized"])
                self.assert_boden_triage_matrix(raw, states)
                self.hold(consume_status(raw, "2026-12-22T19:00:00.1234568Z"),
                          "handoff_stale_report")

    def test_order_is_canonical(self):
        doc = sample()
        doc["datasets"].reverse()
        self.assertEqual([d["dataset_alias"] for d in self.consume(doc)["datasets"]], list(ALIASES))


if __name__ == "__main__":
    unittest.main()
