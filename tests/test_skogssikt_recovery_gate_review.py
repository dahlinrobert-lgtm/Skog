import copy
import hashlib
import json
from pathlib import Path
import unittest

from scripts import skogssikt_recovery_gate_review as g
from scripts import skogssikt_documented_storage_register as b

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json").read_bytes()
EXT = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_EXTENSION_V1.json").read_bytes()
PLAN = (DOCS / "SKOGSSIKT_GD9_5_RECOVERY_PRIORITY_V1.json").read_bytes()
MATRIX = (DOCS / "SKOGSSIKT_GD9_5_RECOVERY_GATES_V1.json").read_bytes()
DATA = json.loads(MATRIX)
ROUTES = ["private_pc", "onedrive", "google_drive", "azure", "github", "cross_environment"]
GATES = set("""exact_source_destination_scope authenticated_anchor_and_manifest atomic_version_identity
complete_history_verified independent_failure_and_admin_domain retention_and_immutability
freshness_and_replay_defense least_privilege create_only_isolated_destination
independent_readback_and_original_parity hard_resource_limits no_retry_fallback_cleanup
rights_privacy_purpose cost_cap_and_capacity independent_review single_use_owner_disposition""".split())


class RecoveryGateReview(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(any(result[k] for k in b.AUTHORITY))
        self.assertIs(result["owner_approval"], False)
        self.assertIs(result["operation_allowed"], False)
        for key in ("actual_rpo", "actual_rto", "current_availability", "independent_backup"):
            self.assertEqual(result[key], "unknown")

    def assert_invalid(self, raw, base=BASE, ext=EXT, plan=PLAN):
        result = g.inspect_recovery_gates(base, ext, plan, raw)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "invalid_gate_quadruple")
        self.assertIsNone(result["unresolved_total"])
        self.assertEqual(result["routes"], [])

    def test_exact_documentary_quadruple(self):
        self.assertEqual(hashlib.sha256(MATRIX).hexdigest(),
                         "bb53a41a52e32bb3585b34b87fe7cf8d58bf03a61ab9f35d532bacd26b8514f1")
        result = g.inspect_recovery_gates(BASE, EXT, PLAN, MATRIX)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "documentary_recovery_gate_review")
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual((result["route_count"], result["gate_count_per_route"],
                          result["unresolved_total"], result["current_gate_pass_count"]), (6, 16, 96, 0))

    def test_independent_gate_and_route_oracle(self):
        self.assertEqual(set(DATA["gates"]), GATES)
        self.assertEqual(len(DATA["gates"]), 16)
        result = g.inspect_recovery_gates(BASE, EXT, PLAN, MATRIX)
        self.assertEqual([row["route"] for row in result["routes"]], ROUTES)
        for row, original in zip(result["routes"], DATA["routes"]):
            self.assertEqual(set(original["current_gates"]), GATES)
            self.assertEqual((row["unknown_count"], row["not_granted_count"]), (15, 1))
            self.assertEqual(row["decision"], "HOLD")
            self.assertIs(row["owner_approval"], False)
            self.assertIs(row["operation_allowed"], False)

    def test_evidence_is_not_current_control(self):
        rows = {r["route"]: r for r in DATA["routes"]}
        self.assertEqual(rows["google_drive"]["scope"], "synthetic_workspace_only")
        self.assertIn("five_tiny_synthetic_roundtrips", rows["google_drive"]["historical_evidence"])
        self.assertIn("historical_police_scoped_restore", rows["azure"]["historical_evidence"])
        self.assertIn("historical_national_git_restore", rows["github"]["historical_evidence"])
        self.assertEqual(rows["cross_environment"]["scope"], "possible_future_route_not_selected")
        for r in rows.values():
            self.assertNotIn("pass", r["current_gates"].values())
            self.assertEqual(r["independent_backup"], "unknown")

    def test_wrong_predecessors(self):
        self.assert_invalid(MATRIX, base=BASE+b" ")
        self.assert_invalid(MATRIX, ext=EXT+b" ")
        self.assert_invalid(MATRIX, plan=PLAN+b" ")
        self.assert_invalid(MATRIX, base=EXT, ext=BASE)

    def test_invalid_framing(self):
        for raw in (None, True, "", bytearray(MATRIX), b"", b" "*(g.MAX_MATRIX_BYTES+1),
                    b"\xff", b"[]", b"NaN", b'{"a":1,"a":2}', b"["*1500,
                    MATRIX.replace(b'"route": "private_pc",', b'"route":"private_pc","route":"private_pc",', 1)):
            self.assert_invalid(raw)

    def test_semantically_equal_bytes_not_pinned(self):
        self.assert_invalid(MATRIX+b"\n")
        self.assert_invalid(json.dumps(DATA, separators=(",", ":")).encode())

    def test_schema_mutations_rejected_even_without_pin(self):
        mutations = [
            lambda d: d.update(schema_version=True),
            lambda d: d.update(coverage="complete"),
            lambda d: d["routes"][0].update(owner_approval=True),
            lambda d: d["routes"][0].update(operation_allowed=0),
            lambda d: d["routes"][0]["current_gates"].update(atomic_version_identity="pass"),
            lambda d: d["routes"][0]["current_gates"].pop("least_privilege"),
            lambda d: d["gates"].append(d["gates"][0]),
            lambda d: d["routes"].reverse(),
            lambda d: d["routes"][0].update(scope="production"),
            lambda d: d["routes"][0].update(historical_evidence=["private-secret"]),
            lambda d: d["routes"][0].update(actual_rpo=24),
            lambda d: d["routes"][0].update(independent_backup="verified"),
            lambda d: d["source_doc_blobs"].update(STORAGE_INVENTORY="0"*40),
        ]
        for change in mutations:
            d = copy.deepcopy(DATA)
            change(d)
            with self.assertRaises(ValueError):
                g._validate(d)
            self.assert_invalid(json.dumps(d).encode())

    def test_no_untrusted_content_echo(self):
        d = copy.deepcopy(DATA)
        d["routes"][0]["historical_evidence"] = ["private-secret"]
        result = g.inspect_recovery_gates(BASE, EXT, PLAN, json.dumps(d).encode())
        self.assertNotIn("private-secret", repr(result))
