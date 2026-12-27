import copy
import hashlib
import json
from pathlib import Path
import unittest

from scripts import skogssikt_recovery_priority as r
from scripts import skogssikt_documented_storage_register as b
from scripts import skogssikt_documented_storage_extension as e

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json").read_bytes()
EXT = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_EXTENSION_V1.json").read_bytes()
PLAN = (DOCS / "SKOGSSIKT_GD9_5_RECOVERY_PRIORITY_V1.json").read_bytes()
DATA = json.loads(PLAN)
PRIOR = e.inspect_extended_register(BASE, EXT)


class RecoveryProposal(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(any(result[k] for k in b.AUTHORITY))
        self.assertIs(result["owner_approval"], False)
        self.assertIs(result["operation_allowed"], False)
        self.assertEqual((result["actual_rpo"], result["actual_rto"]), ("unknown", "unknown"))

    def assert_invalid(self, raw, prior=BASE, ext=EXT):
        result = r.inspect_recovery_proposal(prior, ext, raw)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "invalid_proposal_trio")
        self.assertIsNone(result["priority_counts"])

    def test_exact_trio_and_independent_priority_counts(self):
        self.assertEqual(hashlib.sha256(PLAN).hexdigest(),
                         "f9dbfd72e0c4f973ef53234e9f7a82561b3943fd534b065bb2747cdcee13476e")
        result = r.inspect_recovery_proposal(BASE, EXT, PLAN)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "documentary_recovery_proposal_for_review")
        self.assertEqual(result["priority_counts"], {"P1": 10, "P2": 7, "HOLD": 3, "TEST_ONLY": 1})
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(len(DATA["rows"]), 21)

    def test_independent_recovery_oracle(self):
        rows = {x["alias"]: x for x in DATA["rows"]}
        p1 = {"national-harvest", "completed-harvest", "life2taiga", "lansstyrelsen-diary",
              "samrad", "nvr", "algdata", "rovbase-four-species", "skogsstyrelsen-burned-areas",
              "police-events-raw-archive"}
        self.assertEqual({a for a, x in rows.items() if x["priority"] == "P1"}, p1)
        self.assertEqual({a for a, x in rows.items() if x["priority"] == "HOLD"},
                         {"lm-property", "sentinel-laser", "viltdata-kill-statistics"})
        self.assertEqual({a: x["historical_restore_scope"] for a, x in rows.items()
                          if x["historical_restore_scope"] is not None},
                         {"national-harvest": "git_five_snapshots", "nvr": "usb_20261113_restore",
                          "police-events-raw-archive": "azure_restore_20261111"})
        for a, x in rows.items():
            self.assertEqual([x[k] for k in ("actual_rpo", "actual_rto", "current_availability",
                                             "independent_backup")], ["unknown"] * 4)
            self.assertEqual((x["owner_approval"], x["operation_allowed"]), (False, False))
            if a in p1:
                self.assertEqual(x["proposed_rpo_hours"], 24)
                self.assertIn(x["proposed_rto_hours"], (48, 72))
            elif x["priority"] == "P2":
                self.assertEqual((x["proposed_rpo_hours"], x["proposed_rto_hours"]), (168, 168))
            else:
                self.assertIsNone(x["proposed_rpo_hours"])
                self.assertIsNone(x["proposed_rto_hours"])

    def test_invalid_framing_and_duplicates(self):
        for raw in (None, True, "", bytearray(PLAN), b"", b" " * (r.MAX_PLAN_BYTES + 1),
                    b"\xff", b"[]", b"NaN", b'{"a":1,"a":2}', b"[" * 1500,
                    PLAN.replace(b'"alias": "national-harvest",',
                                 b'"alias":"national-harvest","alias":"national-harvest",', 1)):
            self.assert_invalid(raw)

    def test_invalid_input_registers(self):
        self.assert_invalid(PLAN, prior=BASE + b"\n")
        self.assert_invalid(PLAN, ext=EXT + b"\n")
        self.assert_invalid(PLAN, prior=EXT, ext=BASE)

    def test_valid_shape_changed_policy_not_accepted(self):
        doc = copy.deepcopy(DATA)
        doc["rows"][0]["proposed_rto_hours"] = 72
        r._validate(doc, PRIOR)
        self.assert_invalid(json.dumps(doc).encode())
        self.assert_invalid(PLAN + b"\n")

    def test_semantic_mutations(self):
        mutations = [
            lambda d: d.update(schema_version=True),
            lambda d: d.update(coverage="complete"),
            lambda d: d.update(status="approved"),
            lambda d: d["register_pins"].update(base="0"*64),
            lambda d: d["rows"].pop(),
            lambda d: d["rows"].reverse(),
            lambda d: d["rows"][1].update(alias="national-harvest"),
            lambda d: d["rows"][0].update(priority="urgent"),
            lambda d: d["rows"][0].update(scope="synthetic_only"),
            lambda d: d["rows"][0].update(next_review="unknown_code"),
            lambda d: d["rows"][0].update(proposed_rpo_hours=0),
            lambda d: d["rows"][0].update(proposed_rpo_hours=24.0),
            lambda d: d["rows"][0].update(proposed_rto_hours=True),
            lambda d: d["rows"][1].update(proposed_rto_hours=48),
            lambda d: d["rows"][2].update(proposed_rto_hours=168),
            lambda d: d["rows"][0].update(historical_restore_scope=None),
            lambda d: d["rows"][1].update(historical_restore_scope="git_five_snapshots"),
            lambda d: d["rows"][7].update(historical_restore_scope="google_drive_20261110_readback"),
            lambda d: d["rows"][0].update(actual_rpo=24),
            lambda d: d["rows"][0].update(actual_rto=48),
            lambda d: d["rows"][0].update(independent_backup="verified"),
            lambda d: d["rows"][0].update(current_availability="absent"),
            lambda d: d["rows"][0].update(owner_approval=True),
            lambda d: d["rows"][0].update(operation_allowed=True),
            lambda d: d["rows"][0].update(operation_allowed=0),
            lambda d: d["rows"][0].update(private_path="DO_NOT_RETURN"),
        ]
        for n, mutate in enumerate(mutations):
            with self.subTest(n=n):
                doc = copy.deepcopy(DATA)
                mutate(doc)
                with self.assertRaises((ValueError, TypeError)):
                    r._validate(doc, PRIOR)
                self.assert_invalid(json.dumps(doc).encode())

    def test_no_private_content_echo(self):
        raw = PLAN.replace(b"national-harvest", b"PRIVATE_ID_123456", 1)
        self.assert_invalid(raw)
        self.assertNotIn("PRIVATE_ID_123456", repr(r.inspect_recovery_proposal(BASE, EXT, raw)))
