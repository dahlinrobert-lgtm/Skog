import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts import skogssikt_synthetic_recovery_rehearsal as r
from scripts import skogssikt_documented_storage_register as b

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json").read_bytes()
EXT = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_EXTENSION_V1.json").read_bytes()
PLAN = (DOCS / "SKOGSSIKT_GD9_5_RECOVERY_PRIORITY_V1.json").read_bytes()

# Independent expected scenario outcomes, not calculated by reducer.
# scenario: complete, complete logical domains, verified, missing, prefix hour, latest hour, gap, pointer.
ORACLE = {
    "clean": (True, 2, ["v1", "v2", "v3"], [], 48, 48, 0, "exact"),
    "lost_pointer": (True, 2, ["v1", "v2", "v3"], [], 48, 48, 0, "missing"),
    "stale_pointer": (True, 2, ["v1", "v2", "v3"], [], 48, 48, 0, "stale"),
    "corrupt_pointer": (True, 2, ["v1", "v2", "v3"], [], 48, 48, 0, "invalid"),
    "corrupt_payload": (True, 1, ["v1", "v2", "v3"], [], 48, 48, 0, "exact"),
    "wrong_version": (True, 1, ["v1", "v2", "v3"], [], 48, 48, 0, "exact"),
    "stale_backup": (False, 0, ["v1", "v2"], ["v3"], 24, 24, 24, "exact"),
    "interior_gap": (False, 0, ["v1", "v3"], ["v2"], 0, 48, 48, "exact"),
    "both_unavailable": (False, 0, [], ["v1", "v2", "v3"], None, None, None, "exact"),
    "backup_unavailable": (True, 1, ["v1", "v2", "v3"], [], 48, 48, 0, "exact"),
    "mixed_copies": (True, 0, ["v1", "v2", "v3"], [], 48, 48, 0, "exact"),
}


class SyntheticRecovery(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertTrue(result["fixture_only"])
        self.assertFalse(any(result[k] for k in b.AUTHORITY))
        self.assertIs(result["owner_approval"], False)
        self.assertIs(result["operation_allowed"], False)
        self.assertEqual([result[k] for k in ("actual_rpo", "actual_rto",
                           "independent_backup", "current_availability")], ["unknown"] * 4)

    def test_exact_anchor(self):
        expected = (
            (43, "8daa222aaef522f4f9c030c640aeaa8889358289bfe923ebede63f2b51eea886"),
            (46, "b88fb5d1c6d0ecb6a2da8c0d3a7aefe24c14d23a3c95e55062ef0527b8359d2a"),
            (48, "2a21e14c4dbc5f5f85046248c1166ccf7effec11533043337904eec6d11a1b0a"))
        self.assertEqual([(len(p), hashlib.sha256(p).hexdigest()) for p in r.PAYLOADS],
                         list(expected))
        self.assertEqual(tuple(a[2:] for a in r.ANCHOR), expected)

    def test_all_named_scenarios(self):
        self.assertEqual(set(r.SCENARIOS), set(ORACLE))
        for name, expected in ORACLE.items():
            with self.subTest(name=name):
                result = r.rehearse(BASE, EXT, PLAN, name)
                self.assert_hold(result)
                observed = tuple(result[k] for k in ("fixture_history_complete", "domain_complete_count",
                    "verified_versions", "missing_versions", "contiguous_verified_hour",
                    "latest_verified_hour", "fixture_tail_gap_hours", "pointer_state"))
                self.assertEqual(observed, expected)
                self.assertEqual(result["materialized_versions"], ["v1", "v2", "v3"] if expected[0] else [])
                self.assertEqual(result["materialized_bytes"], 137 if expected[0] else 0)

    def test_no_partial_output_even_inside_target(self):
        for name in ("stale_backup", "interior_gap", "both_unavailable"):
            domains, pointer = r._scenario(name)
            receipt, restored = r._recover(domains, pointer)
            self.assertEqual(receipt["classification"], "fixture_incomplete_quarantine")
            self.assertEqual(restored, {})
        self.assertEqual(r.rehearse(BASE, EXT, PLAN, "stale_backup")["fixture_tail_gap_hours"], 24)
        self.assertEqual(r.rehearse(BASE, EXT, PLAN, "interior_gap")["latest_verified_hour"], 48)

    def test_independent_domain_not_inferred(self):
        for name, label in (("clean", "fixture_complete_two_logical_domains"),
                            ("backup_unavailable", "fixture_complete_one_logical_domain"),
                            ("mixed_copies", "fixture_complete_union_only")):
            result = r.rehearse(BASE, EXT, PLAN, name)
            self.assertEqual(result["classification"], label)
            self.assertEqual(result["independent_backup"], "unknown")
            self.assert_hold(result)

    def test_originals_unchanged_all_scenarios(self):
        for name in ORACLE:
            domains, pointer = r._scenario(name)
            copy_before = copy.deepcopy(domains)
            first, materialized = r._recover(domains, pointer)
            second, other = r._recover(domains, pointer)
            self.assertEqual(domains, copy_before)
            self.assertEqual((first, materialized), (second, other))
            if first["fixture_history_complete"]:
                self.assertEqual(tuple(materialized.values()), r.PAYLOADS)

    def test_actual_create_only_temp_restore_and_exact_readback(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source, restored = root / "synthetic_originals", root / "synthetic_restore"
            source.mkdir()
            restored.mkdir()
            for v, raw in zip(("v1", "v2", "v3"), r.PAYLOADS):
                with (source / v).open("xb") as f:
                    f.write(raw)
            before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir()}
            domains, pointer = r._scenario("corrupt_payload")
            receipt, rebuilt = r._recover(domains, pointer)
            self.assertTrue(receipt["fixture_history_complete"])
            for v, raw in rebuilt.items():
                with (restored / v).open("xb") as f:
                    f.write(raw)
            self.assertEqual({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in restored.iterdir()}, before)
            with self.assertRaises(FileExistsError):
                with (restored / "v1").open("xb"):
                    pass
            self.assertEqual({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in source.iterdir()}, before)

    def test_same_length_corruption_in_both_domains(self):
        domains, pointer = r._scenario("corrupt_payload")
        domains["backup"]["v3"] = b"Y" + r.PAYLOADS[2][1:]
        receipt, restored = r._recover(domains, pointer)
        self.assertEqual(receipt["missing_versions"], ["v3"])
        self.assertEqual(restored, {})
        self.assert_hold(receipt)

    def test_bad_trio_and_unknown_scenario(self):
        for a, b_, c in ((BASE+b"\n", EXT, PLAN), (BASE, EXT+b"\n", PLAN),
                         (BASE, EXT, PLAN+b"\n")):
            result = r.rehearse(a, b_, c, "clean")
            self.assertEqual(result["classification"], "invalid_proposal_trio")
            self.assert_hold(result)
        for name in ("PRIVATE_PATH", None, True, []):
            result = r.rehearse(BASE, EXT, PLAN, name)
            self.assertEqual(result["classification"], "invalid_scenario")
            self.assertNotIn("PRIVATE_PATH", repr(result))
            self.assert_hold(result)

    def test_bad_domain_shape(self):
        for domains, pointer in (({}, "v3"), ({"primary": {}, "backup": {}, "extra": {}}, "v3"),
                                 ({"primary": {"private": b"x"}, "backup": None}, "v3"),
                                 ({"primary": {}, "backup": None}, True)):
            receipt, materialized = r._recover(domains, pointer)
            self.assertEqual(receipt["classification"], "invalid_fixture")
            self.assertEqual(materialized, {})
            self.assert_hold(receipt)
