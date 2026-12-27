import copy
import hashlib
import json
from pathlib import Path
import unittest

from scripts import skogssikt_documented_storage_register as r

RAW = (Path(__file__).resolve().parents[1] / "docs" /
       "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json").read_bytes()
DATA = json.loads(RAW)


class DocumentedStorageRegister(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(any(result[k] for k in r.AUTHORITY))

    def assert_invalid(self, raw):
        result = r.inspect_register(raw)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "invalid_register")
        self.assertEqual(result["current_unknown_aliases"], [])
        self.assertIsNone(result["source_analysis_count"])

    def test_exact_document_pin_and_coverage(self):
        self.assertEqual(hashlib.sha256(RAW).hexdigest(),
                         "a84fa6eebf9501de5b294d5e07b1247139ca57b90e336b6b0789d5bce28a9fe0")
        self.assertEqual(DATA["source_doc_blob"], "44715dd8832eca89e316b9df3fecc6492747dc44")
        result = r.inspect_register(RAW)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "documentary_register_for_review")
        self.assertEqual((result["source_analysis_count"], result["synthetic_count"]), (11, 1))
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(result["historical_scoped_restore_aliases"], ["national-harvest"])
        self.assertEqual(result["current_unknown_aliases"],
                         ["national-harvest", "scb-municipality", "lm-property",
                          "lm-municipality-county-country", "life2taiga", "lansstyrelsen-diary",
                          "samrad", "nvr", "algdata", "satmosaik", "sentinel-laser",
                          "ai-workspace-synthetic"])

    def test_independent_historical_metrics(self):
        rows = {x["alias"]: x for x in DATA["rows"]}
        lookup = lambda alias, scope, unit: next(
            m["value"] for m in rows[alias]["metrics"] if
            (m["scope"], m["unit"]) == (scope, unit))
        self.assertEqual(lookup("national-harvest", "git_five_snapshots", "records"), 133809)
        for unit, total in (("commits", 47), ("entries", 141), ("distinct_blobs", 139),
                            ("logical_metadata_bytes", 713180259),
                            ("unique_metadata_bytes", 712819169)):
            self.assertEqual(sum(lookup(a, "output_tree_census", unit)
                                 for a in ("life2taiga", "lansstyrelsen-diary")), total)
        self.assertEqual(lookup("ai-workspace-synthetic", "five_exact_fixture_roundtrips", "bytes"), 13696)

    def test_independent_evidence_oracle(self):
        expected = ["BMR", "BMQ", "MQS", "BQ", "M", "MS", "MQ", "Q", "MQ", "BQ", "S", "BS"]
        self.assertEqual(["".join(sorted({c for o in row["observations"] for c in o["codes"]}))
                          for row in DATA["rows"]], expected)
        for row in DATA["rows"]:
            self.assertEqual([row[k] for k in r.NOW_FIELDS], ["unknown"] * 4)
        self.assertEqual([row["alias"] for row in DATA["rows"] if
                          "github_authoritative_original" in row["custody"]], ["national-harvest"])

    def test_invalid_framing(self):
        for raw in (None, True, "", bytearray(RAW), b"", b" " * (r.MAX_BYTES + 1),
                    b"\xff", b"[]", b"NaN", b'{"a":1,"a":2}', b"[" * 1500):
            with self.subTest(raw_type=type(raw).__name__):
                self.assert_invalid(raw)

    def test_pin_refuses_even_valid_reencoding(self):
        self.assert_invalid(json.dumps(DATA, separators=(",", ":")).encode())
        self.assert_invalid(RAW + b"\n")

    def test_duplicate_keys_at_nested_level(self):
        self.assert_invalid(RAW.replace(b'"alias": "national-harvest",',
                                        b'"alias":"national-harvest","alias":"national-harvest",', 1))

    def test_schema_mutation_rejection(self):
        mutations = [
            lambda d: d.update(schema_version=True),
            lambda d: d.update(coverage="complete"),
            lambda d: d.update(source_doc_blob="a" * 40),
            lambda d: d["rows"].pop(),
            lambda d: d["rows"].reverse(),
            lambda d: d["rows"][1].update(alias="national-harvest"),
            lambda d: d["rows"][1].update(kind="synthetic"),
            lambda d: d["rows"][1]["custody"].append("github_authoritative_original"),
            lambda d: d["rows"][1]["custody"].append("unknown_role"),
            lambda d: d["rows"][1].update(current_availability="absent"),
            lambda d: d["rows"][1].update(current_freshness="fresh"),
            lambda d: d["rows"][1].update(absence="confirmed"),
            lambda d: d["rows"][1].update(independent_backup="verified"),
            lambda d: d["rows"][4].update(historical_restore="scoped_historical"),
            lambda d: d["rows"][4]["observations"][0].update(codes=["R"]),
            lambda d: d["rows"][0]["observations"][0].update(codes=["M"]),
            lambda d: d["rows"][0]["observations"][0].update(observed_on="2027-01-01"),
            lambda d: d["rows"][0]["observations"][0].update(observed_on="2026-02-30"),
            lambda d: d["rows"][4]["observations"][0].update(codes=["M", "M"]),
            lambda d: d["rows"][4]["observations"][0].update(scope="unknown_scope"),
            lambda d: d["rows"][4]["observations"].append(d["rows"][4]["observations"][0]),
            lambda d: d["rows"][0]["metrics"][0].update(value=True),
            lambda d: d["rows"][0]["metrics"][0].update(value=-1),
            lambda d: d["rows"][0]["metrics"][0].update(value=1.5),
            lambda d: d["rows"][0]["metrics"].append(d["rows"][0]["metrics"][0]),
            lambda d: d["rows"][0].update(private_path="DO_NOT_RETURN"),
        ]
        for n, mutate in enumerate(mutations):
            with self.subTest(n=n):
                doc = copy.deepcopy(DATA)
                mutate(doc)
                with self.assertRaises((ValueError, TypeError)):
                    r._validate(doc)
                self.assert_invalid(json.dumps(doc).encode())

    def test_valid_shape_changed_evidence_still_refused(self):
        doc = copy.deepcopy(DATA)
        doc["rows"][4]["metrics"][0]["value"] = 28
        r._validate(doc)  # Shape is not evidence; exact pin still required.
        self.assert_invalid(json.dumps(doc).encode())

    def test_no_private_content_echo(self):
        raw = RAW.replace(b"national-harvest", b"PRIVATE_ID_123456", 1)
        result = r.inspect_register(raw)
        self.assert_invalid(raw)
        self.assertNotIn("PRIVATE_ID_123456", repr(result))
