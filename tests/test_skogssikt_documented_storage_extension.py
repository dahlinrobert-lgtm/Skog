import copy
import hashlib
import json
from pathlib import Path
import unittest

from scripts import skogssikt_documented_storage_extension as e
from scripts import skogssikt_documented_storage_register as b

DOCS = Path(__file__).resolve().parents[1] / "docs"
BASE = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json").read_bytes()
EXT = (DOCS / "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_EXTENSION_V1.json").read_bytes()
DATA = json.loads(EXT)


class DocumentaryExtension(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertFalse(any(result[k] for k in b.AUTHORITY))

    def assert_invalid(self, prior, ext):
        result = e.inspect_extended_register(prior, ext)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "invalid_register_pair")
        self.assertEqual(result["historical_scoped_restore_aliases"], [])
        self.assertIsNone(result["source_analysis_count"])

    def test_exact_paired_pin_and_counts(self):
        self.assertEqual(hashlib.sha256(EXT).hexdigest(),
                         "91c287d89d094ed5db567a7f0884e3bdbe08337500fcee94754e27b523cb6abd")
        result = e.inspect_extended_register(BASE, EXT)
        self.assert_hold(result)
        self.assertEqual(result["classification"], "documentary_register_pair_for_review")
        self.assertEqual((result["source_analysis_count"], result["synthetic_count"],
                          result["supplemental_scope_count"]), (20, 1, 1))
        self.assertEqual(len(result["current_unknown_aliases"]), 21)
        self.assertEqual(len(set(result["current_unknown_aliases"])), 21)
        self.assertEqual(result["current_unknown_aliases"].count("nvr"), 1)
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(result["historical_scoped_restore_aliases"],
                         ["national-harvest", "police-events-raw-archive", "nvr"])

    def test_existing_base_remains_unchanged(self):
        prior = b.inspect_register(BASE)
        self.assertEqual(prior["source_analysis_count"], 11)
        self.assertEqual(prior["historical_scoped_restore_aliases"], ["national-harvest"])
        self.assert_invalid(BASE + b"\n", EXT)
        self.assert_invalid(EXT, BASE)

    def test_independent_scope_and_code_oracle(self):
        self.assertEqual([x["alias"] for x in DATA["rows"]], [
            "completed-harvest", "trafikverket-miljowebb", "trafikverket-nvdb-wildlife-frequency",
            "trafikverket-nvdb-lastkajen", "lm-ortnamn", "rovbase-four-species",
            "viltdata-kill-statistics", "skogsstyrelsen-burned-areas",
            "police-events-raw-archive", "nvr"])
        self.assertEqual(["".join(sorted({c for o in row["observations"] for c in o["codes"]}))
                          for row in DATA["rows"]],
                         ["BMQ", "MQ", "MQ", "MQ", "BMQ", "MQ", "BS", "MQ", "BR", "BR"])
        for row in DATA["rows"]:
            self.assertTrue(all(row[k] == "unknown" for k in b.NOW_FIELDS))
        self.assertEqual(DATA["rows"][-1]["kind"], "supplement")
        self.assertEqual(DATA["rows"][6]["observations"][0]["scope"], "azure_synthetic_payload")

    def test_independent_metrics(self):
        rows = {r["alias"]: r for r in DATA["rows"]}
        lookup = lambda alias, scope, unit: next(
            m["value"] for m in rows[alias]["metrics"] if
            (m["scope"], m["unit"]) == (scope, unit))
        self.assertEqual(lookup("completed-harvest", "national_zip_owner_readback", "bytes"), 2690834814)
        self.assertEqual(lookup("completed-harvest", "national_zip_owner_readback", "records"), 1385498)
        self.assertEqual(lookup("trafikverket-nvdb-lastkajen", "county_zip_metadata", "bytes"), 10677114317)
        self.assertEqual(lookup("trafikverket-nvdb-lastkajen", "county_geometry_sample", "sample_records"), 10500)
        self.assertEqual(lookup("lm-ortnamn", "lulea_test_partition_readback", "records"), 6239)
        self.assertEqual(lookup("nvr", "usb_20261113_restore", "files"), 44)
        self.assertEqual(lookup("nvr", "usb_20261113_restore", "bytes"), 909928362)
        self.assertEqual(lookup("nvr", "google_drive_20261110_readback", "bytes"), 712774943)
        self.assertEqual(lookup("police-events-raw-archive", "azure_restore_20261111", "archive_objects"), 4)
        self.assertEqual(lookup("viltdata-kill-statistics", "azure_synthetic_payload", "bytes"), 235)

    def test_invalid_framing(self):
        for raw in (None, True, "", bytearray(EXT), b"", b" " * (e.MAX_EXTENSION_BYTES + 1),
                    b"\xff", b"[]", b"NaN", b'{"a":1,"a":2}', b"[" * 1500):
            self.assert_invalid(BASE, raw)

    def test_exact_pin_rejects_reencoding_and_changed_metric(self):
        self.assert_invalid(BASE, EXT + b"\n")
        doc = copy.deepcopy(DATA)
        doc["rows"][0]["metrics"][0]["value"] += 1
        e._validate(doc)
        self.assert_invalid(BASE, json.dumps(doc).encode())

    def test_duplicate_nested_keys(self):
        self.assert_invalid(BASE, EXT.replace(b'"alias": "completed-harvest",',
                            b'"alias":"completed-harvest","alias":"completed-harvest",', 1))

    def test_semantic_mutations(self):
        mutations = [
            lambda d: d.update(schema_version=True),
            lambda d: d.update(coverage="complete"),
            lambda d: d.update(base_register_sha256="0" * 64),
            lambda d: d["source_doc_blobs"].update(storage="a" * 40),
            lambda d: d["rows"].pop(),
            lambda d: d["rows"].reverse(),
            lambda d: d["rows"][1].update(alias="nvr"),
            lambda d: d["rows"][-1].update(kind="source"),
            lambda d: d["rows"][0]["custody"].append("unknown_role"),
            lambda d: d["rows"][0].update(current_availability="absent"),
            lambda d: d["rows"][0].update(current_freshness="fresh"),
            lambda d: d["rows"][0].update(absence="confirmed"),
            lambda d: d["rows"][0].update(independent_backup="verified"),
            lambda d: d["rows"][0].update(historical_restore="scoped_historical"),
            lambda d: d["rows"][0]["observations"][0].update(codes=["R", "B"]),
            lambda d: d["rows"][6]["observations"][0].update(codes=["R", "B"]),
            lambda d: d["rows"][-1]["observations"][0].update(codes=["M"]),
            lambda d: d["rows"][-1]["observations"][0].update(scope="google_drive_20261110_readback"),
            lambda d: d["rows"][8]["observations"][0].update(source="storage"),
            lambda d: d["rows"][8]["observations"][0].update(observed_on="2027-01-01"),
            lambda d: d["rows"][0]["observations"][0].update(observed_on="2026-02-30"),
            lambda d: d["rows"][0]["observations"][0].update(codes=["B", "B"]),
            lambda d: d["rows"][0]["observations"][0].update(scope="unknown_scope"),
            lambda d: d["rows"][0]["observations"].append(d["rows"][0]["observations"][0]),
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
                    e._validate(doc)
                self.assert_invalid(BASE, json.dumps(doc).encode())

    def test_no_private_content_echo(self):
        raw = EXT.replace(b"completed-harvest", b"PRIVATE_ID_123456", 1)
        result = e.inspect_extended_register(BASE, raw)
        self.assert_invalid(BASE, raw)
        self.assertNotIn("PRIVATE_ID_123456", repr(result))
