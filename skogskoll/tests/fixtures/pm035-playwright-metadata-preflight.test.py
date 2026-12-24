"""Synthetic-only tests: no vendor metadata or network."""
import base64
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("preflight", Path(__file__).with_name(
    "pm035-playwright-metadata-preflight.py"))
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


def encode(value):
    return json.dumps(value, separators=(",", ":")).encode()


class MetadataTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = {"schemaVersion": 2, "mediaType": "application/vnd.oci.image.manifest.v1+json",
                         "config": {"mediaType": "application/vnd.oci.image.config.v1+json",
                                    "digest": "sha256:" + "1"*64, "size": 1},
                         "layers": [{"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
                                     "digest": "sha256:" + "2"*64, "size": 2}]}
        self.index = {"schemaVersion": 2, "mediaType": "application/vnd.oci.image.index.v1+json",
                      "manifests": [{"platform": {"os": "linux", "architecture": "amd64"},
                                     "mediaType": self.manifest["mediaType"]}]}
        self.refresh()
        for name in ["playwright", "playwright-core"]:
            self.write(name+".json", {"name": name, "version": P.VERSION,
                       "dist": {"tarball": f"https://registry.npmjs.org/{name}/-/{name}-{P.VERSION}.tgz",
                                "integrity": "sha512-"+base64.b64encode(bytes(64)).decode()},
                       "dependencies": {"playwright-core": P.VERSION} if name == "playwright" else {}})
        self.write("release.json", {"tag_name": "v"+P.VERSION, "draft": False, "prerelease": False,
                  "html_url": f"https://github.com/microsoft/playwright/releases/tag/v{P.VERSION}"})

    def write(self, name, data):
        (self.root/name).write_bytes(encode(data))

    def refresh(self):
        self.write("manifest.json", self.manifest)
        self.index["manifests"][0].update(digest=P.digest(encode(self.manifest)), size=len(encode(self.manifest)))
        self.write("index.json", self.index)
        self.write("tag-receipt.json", {"tag": f"mcr.microsoft.com/playwright:v{P.VERSION}-noble",
                                      "observed_content_digest": P.digest(encode(self.index))})

    def mutate(self, name, fn):
        path = self.root/name
        value = json.loads(path.read_bytes())
        fn(value)
        self.write(name, value)

    def rejected(self):
        with self.assertRaises((ValueError, OSError, TypeError)):
            P.evaluate(self.root)

    def test_consistent_metadata_not_authorization(self):
        a = P.evaluate(self.root)
        self.assertEqual(a, P.evaluate(self.root))
        self.assertEqual(a["decision"], "CONSISTENT_METADATA_ONLY")
        for field in ("source_authenticity_verified", "signature_verified", "support_status_verified",
                      "package_bytes_verified", "dependency_closure_verified", "runtime_isolation_verified",
                      "acquisition_authorized", "browser_authorized"):
            self.assertIs(a[field], False)

    def test_tag_digest_mismatch(self):
        self.mutate("tag-receipt.json", lambda d: d.update(observed_content_digest="sha256:"+"0"*64))
        self.rejected()

    def test_manifest_bytes_mismatch(self):
        (self.root/"manifest.json").write_bytes(encode(self.manifest)+b" ")
        self.rejected()

    def test_duplicate_platform(self):
        self.index["manifests"].append(dict(self.index["manifests"][0]))
        self.refresh()
        self.rejected()

    def test_wrong_platform(self):
        self.index["manifests"][0]["platform"]["architecture"] = "arm64"
        self.refresh()
        self.rejected()

    def test_wrong_layer_type(self):
        self.manifest["layers"][0]["mediaType"] = "text/html"
        self.refresh()
        self.rejected()

    def test_wrong_package_version(self):
        self.mutate("playwright-core.json", lambda d: d.update(version="0.0.0"))
        self.rejected()

    def test_bad_tarball_locator(self):
        self.mutate("playwright.json", lambda d: d["dist"].update(tarball="https://invalid.example/file"))
        self.rejected()

    def test_bad_sri(self):
        self.mutate("playwright.json", lambda d: d["dist"].update(integrity="sha512-bm90NjRieXRlcw=="))
        self.rejected()

    def test_core_dependency_mismatch(self):
        self.mutate("playwright.json", lambda d: d["dependencies"].update({"playwright-core": "^1.66.0"}))
        self.rejected()

    def test_prerelease(self):
        self.mutate("release.json", lambda d: d.update(prerelease=True))
        self.rejected()

    def test_duplicate_json_key(self):
        (self.root/"release.json").write_bytes(b'{"draft":false,"draft":true}')
        self.rejected()

    def test_oversized_file(self):
        (self.root/"release.json").write_bytes(b" "* (P.MAX_BYTES+1))
        self.rejected()

    def test_missing_file(self):
        (self.root/"release.json").unlink()
        self.rejected()

    def test_symlink(self):
        (self.root/"release.json").rename(self.root/"other.json")
        (self.root/"release.json").symlink_to(self.root/"other.json")
        self.rejected()


if __name__ == "__main__":
    unittest.main(verbosity=2)
