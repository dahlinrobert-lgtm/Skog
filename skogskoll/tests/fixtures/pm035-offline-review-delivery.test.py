import hashlib
import importlib.util
import io
import pathlib
import stat
import unittest
import warnings
import zipfile

here = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("delivery", here / "pm035-offline-review-delivery.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


def row(name, body):
    return {"path": name, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
            "blob": hashlib.sha1(f"blob {len(body)}\0".encode() + body).hexdigest()}


def build(entries):
    data = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with zipfile.ZipFile(data, "w") as archive:
            for name, body in entries:
                archive.writestr(name, body)
    return data.getvalue()


class OfflineDelivery(unittest.TestCase):
    def setUp(self):
        self.items = [("portal.html", b"sample"), ("LAS-MIG.txt", b"read")]
        self.rows = [row("portal.html", b"sample")]

    def test_exact_manifest(self):
        self.assertEqual(len(q.manifest_from_bytes((here/"pm035-entry-acceptance-assets.json").read_bytes())), 18)

    def test_manifest_mutation(self):
        with self.assertRaises(ValueError):
            q.manifest_from_bytes(b"[]")

    def test_complete_rehearsal(self):
        self.assertEqual(q._verify_archive(build(self.items), self.rows),
                         {"asset_count": 1, "readme_present": True, "browser_verified": False, "published": False})

    def test_duplicate_unknown_missing(self):
        for entries in [self.items+[self.items[0]], self.items+[("../x", b"x")], self.items[:1]]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                q._verify_archive(build(entries), self.rows)

    def test_digest_and_size(self):
        for body in [b"damage", b"x"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                q._verify_archive(build([("portal.html", body), self.items[1]]), self.rows)

    def test_readme_bound(self):
        with self.assertRaises(ValueError):
            q._verify_archive(build([self.items[0], ("LAS-MIG.txt", b"x"*(q.README_LIMIT+1))]), self.rows)

    def test_symlink(self):
        entry = zipfile.ZipInfo("portal.html")
        entry.create_system = 3
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        with self.assertRaises(ValueError):
            q._verify_archive(build([(entry, b"sample"), self.items[1]]), self.rows)

    def test_input_bound(self):
        with self.assertRaises(ValueError):
            q._verify_archive(b"x"*(q.ARCHIVE_LIMIT+1), self.rows)

    def test_preview_mutation(self):
        with self.assertRaises(ValueError):
            q.verify_preview(b"x"*q.PREVIEW_BYTES)

    def test_cli_no_activation(self):
        with self.assertRaises(ValueError):
            q.main(["--serve", "unused"])


if __name__ == "__main__":
    unittest.main()
