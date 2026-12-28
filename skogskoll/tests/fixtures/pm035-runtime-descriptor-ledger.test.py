"""Synthetic archives only; derive exact sealed 02 source, no external access."""
import hashlib
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).parent
L = runpy.run_path(str(ROOT / "pm035-runtime-descriptor-ledger.py"))
R = runpy.run_path(str(ROOT / "pm035-metadata-1661-02-rebind.test.py"))
SOURCES = {"readback": R["RB02"], "review": (ROOT / "pm035-metadata-1661-02-review.py").read_bytes(),
           "workflow": R["WF02"]}
RUNNER = R["namespace"](R["ADAPTER02"], "ledger-fixture-runner")
VALID = R["F02"]["valid"]
ENCODE = R["F02"]["encode"]


def pack(data, rc=0):
    return RUNNER["pack"](data, rc)[0]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def project(raw, sources=SOURCES, size=None, sha=None):
    return L["project_archive"](raw, len(raw) if size is None else size,
                                digest(raw) if sha is None else sha, sources)


def mutate_manifest(data, edit):
    manifest = json.loads(data["manifest.json"])
    edit(manifest)
    data["manifest.json"] = ENCODE(manifest)
    index = json.loads(data["index.json"])
    selected = index["manifests"][0]
    selected.update(digest="sha256:" + digest(data["manifest.json"]),
                    size=len(data["manifest.json"]))
    data["index.json"] = ENCODE(index)
    tag = json.loads(data["tag-receipt.json"])
    tag["observed_content_digest"] = "sha256:" + digest(data["index.json"])
    data["tag-receipt.json"] = ENCODE(tag)
    summ = json.loads(data["summary.json"])
    summ.update(index_digest=tag["observed_content_digest"], manifest_digest=selected["digest"])
    data["summary.json"] = ENCODE(summ)


class TestLedger(unittest.TestCase):
    def test_control(self):
        ledger = project(pack(VALID()))
        self.assertEqual(ledger["decision"], "HOLD")
        self.assertEqual(ledger["oci"]["unique_declared_config_layer_bytes"], 3)
        self.assertEqual(ledger["oci"]["ordered_layers"][0]["ordinal"], 0)
        self.assertEqual([x["archive_bytes"] for x in ledger["npm"]], [None, None])
        self.assertTrue(ledger["semantic_replay_consistent"])
        for name in ("source_authenticity_verified", "runtime_qualified",
                     "custody_authenticated_by_ledger", "acquisition_authorized",
                     "browser_authorized", "hosting_authorized", "publication_authorized"):
            self.assertIs(ledger[name], False)
        safe = L["sanitized"](ledger)
        self.assertEqual(safe["oci_ordered_layers"], 1)
        self.assertEqual(safe["npm_archive_sizes_unknown"], 2)
        for token in ("sha256:", "sha512-", "mcr.microsoft.com", "declared_bytes"):
            self.assertNotIn(token, json.dumps(safe))

    def test_exact_byte_binding(self):
        raw = pack(VALID())
        for size, sha in ((len(raw)+1, digest(raw)), (len(raw), "0"*64), (True, digest(raw))):
            with self.subTest(size=size), self.assertRaises(ValueError):
                project(raw, size=size, sha=sha)

    def test_sources_drift(self):
        raw = pack(VALID())
        for key in SOURCES:
            with self.subTest(key=key), self.assertRaises(ValueError):
                project(raw, {**SOURCES, key: SOURCES[key]+b" "})

    def test_partial_failed_and_noncanonical(self):
        data = VALID()
        raw = pack(data)
        for candidate in (raw+b" ", pack({"attempt-started.json": data["attempt-started.json"]}, 2),
                          pack(data, 2)):
            with self.assertRaises(ValueError):
                project(candidate)

    def test_previous_identity_rejected(self):
        adapter, _ = R["REVIEW"]["bootstrap"](R["WF01"])
        previous = R["namespace"](adapter, "ledger-old-runner")["pack"](VALID(), 0)[0]
        with self.assertRaises(ValueError):
            project(previous)

    def test_order_and_duplicate_identity(self):
        data = VALID()
        def edit(m):
            first = dict(m["layers"][0])
            second = {**first, "digest": "sha256:"+"3"*64, "size": 7}
            m["layers"] = [first, second, first]
        mutate_manifest(data, edit)
        oci = project(pack(data))["oci"]
        self.assertEqual([x["declared_bytes"] for x in oci["ordered_layers"]], [2, 7, 2])
        self.assertEqual([x["ordinal"] for x in oci["ordered_layers"]], [0, 1, 2])
        self.assertEqual(oci["unique_config_layer_objects"], 3)
        self.assertEqual(oci["unique_declared_config_layer_bytes"], 10)

    def test_conflicting_descriptor(self):
        data = VALID()
        mutate_manifest(data, lambda m: m["layers"].append({**m["layers"][0], "size": 3}))
        with self.assertRaises(ValueError):
            project(pack(data))

    def test_foreign_and_inline_locators(self):
        for key, value in (("urls", ["https://example.invalid/blob"]), ("data", "AAAA")):
            data = VALID()
            mutate_manifest(data, lambda m: m["layers"][0].update({key: value}))
            with self.assertRaises(ValueError):
                project(pack(data))

    def test_size_bound(self):
        data = VALID()
        mutate_manifest(data, lambda m: m["layers"][0].update(size=1 << 53))
        with self.assertRaises(ValueError):
            project(pack(data))
        data = VALID()
        mutate_manifest(data, lambda m: m["layers"][0].update(size=(1 << 53)-1))
        with self.assertRaises(ValueError):
            project(pack(data))

    def test_npm_archive_size_never_inferred(self):
        data = VALID()
        p = json.loads(data["playwright.json"])
        p["dist"]["unpackedSize"] = 123456
        p["engines"] = {"node": ">=20"}
        data["playwright.json"] = ENCODE(p)
        out = project(pack(data))["npm"][0]
        self.assertIsNone(out["archive_bytes"])
        self.assertEqual(out["declared_engines"], {"node": ">=20"})
        self.assertFalse(out["dependency_closure_verified"])

    def test_attempt_scope(self):
        data = VALID()
        summary = json.loads(data["summary.json"])
        summary["attempts"] = 4
        data["summary.json"] = ENCODE(summary)
        with self.assertRaises(ValueError):
            project(pack(data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
