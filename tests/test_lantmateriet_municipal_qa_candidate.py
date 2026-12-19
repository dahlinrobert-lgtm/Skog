import copy
import hashlib
import io
import unittest
import zipfile

from scripts.lantmateriet_municipal_qa_candidate import (
    GEOMETRY_LAYERS, municipal_qa_candidate,
)


def fixture():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("fixture.gpkg", b"synthetic stub, not a real GPKG")
    return buffer.getvalue()


def report():
    layers = {name: {"data_type": "features", "feature_count": 2}
              for name in GEOMETRY_LAYERS}
    layers["attribute_fixture"] = {"data_type": "attributes", "feature_count": 1}
    geo = {name: {"feature_count": 2, "null_or_empty_geometry": 0,
                  "decode_errors": 0, "invalid_geometry_count": 0,
                  "geometry_type_mismatch_count": 0, "non_simple_line_count": 0}
           for name in GEOMETRY_LAYERS}
    return {"structural_validation": {"status": "complete", "sqlite_integrity": "ok",
            "import_performed": False, "publication_performed": False,
            "layers": layers, "layer_count": 7, "total_layer_rows": 13},
            "geometry_qa": {"status": "complete", "geometry_audit_read_only": True,
                             "source_geometry_modified": False,
                             "repair_union_simplification_or_deduplication_performed": False,
                             "layers": geo}}


class MunicipalQaCandidateTests(unittest.TestCase):
    def setUp(self):
        self.raw = fixture()
        self.args = dict(municipality_code="2582", delivery_id="fixture-1",
                         archive_bytes=self.raw, expected_bytes=len(self.raw),
                         expected_sha256=hashlib.sha256(self.raw).hexdigest())

    def build(self, auditor=lambda path: report(), **changes):
        return municipal_qa_candidate(**(self.args | changes), auditor=auditor)

    def test_exact_package_candidate_inert(self):
        def audit(path):
            self.assertEqual(path.read_bytes(), self.raw)
            self.assertEqual(path.name, "2582.zip")
            return report()
        result = self.build(audit)
        manifest = result["delivery_manifest_candidate"]
        self.assertEqual(manifest["packages"][0]["sha256"], self.args["expected_sha256"])
        self.assertFalse(manifest["complete"])
        self.assertFalse(result["pointer_activation_authorized"])
        self.assertFalse(result["azure_write_authorized"])

    def test_wrong_hash_or_size_never_reaches_auditor(self):
        for changes in ({"expected_sha256": "0"*64}, {"expected_bytes": True},
                        {"expected_bytes": len(self.raw)+1}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "pin"):
                self.build(lambda path: self.fail("auditor called"), **changes)

    def test_incomplete_or_mutating_qa_rejected(self):
        for section, key, value in (("structural_validation", "status", "partial"),
                ("structural_validation", "publication_performed", True),
                ("geometry_qa", "source_geometry_modified", True),
                ("geometry_qa", "geometry_audit_read_only", None)):
            r = report()
            r[section][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.build(lambda path: r)

    def test_geometry_coverage_or_count_mismatch(self):
        for mutation in ("missing", "extra", "count", "bool", "invalid", "decode"):
            r = report()
            geo = r["geometry_qa"]["layers"]
            name = sorted(geo)[0]
            if mutation == "missing":
                del geo[name]
            elif mutation == "extra":
                geo["extra"] = copy.deepcopy(geo[name])
            else:
                key, value = {"count": ("feature_count", 3), "bool": ("feature_count", True),
                              "invalid": ("invalid_geometry_count", 1),
                              "decode": ("decode_errors", 1)}[mutation]
                geo[name][key] = value
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.build(lambda path: r)

    def test_changed_qa_copy_rejected(self):
        def audit(path):
            path.write_bytes(b"x" * len(self.raw))
            return report()
        with self.assertRaisesRegex(ValueError, "copy changed"):
            self.build(audit)

    def test_non_simple_line_is_diagnostic(self):
        r = report()
        r["geometry_qa"]["layers"]["registerenhetsomradesgrans"]["non_simple_line_count"] = 1
        self.assertEqual(self.build(lambda path: r)["qa"]["geometry_layers"]
                         ["registerenhetsomradesgrans"]["non_simple_line_count"], 1)

    def test_ambiguous_gpkg_stops_before_auditor(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr("a.gpkg", "a")
            z.writestr("b.gpkg", "b")
        raw = buffer.getvalue()
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.build(lambda path: self.fail("auditor called"), archive_bytes=raw,
                       expected_bytes=len(raw), expected_sha256=hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    unittest.main()
