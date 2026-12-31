"""Small bounded synthetic installed-file fingerprint tests, no GIS dependency."""
import base64
import hashlib
from importlib.metadata import PackagePath, FileHash
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.samrad_combined_runtime import fingerprint_distribution, file_digest


class Dist:
    def __init__(self, root, entries):
        self.root, self.files = root, entries
    def locate_file(self, p):
        return self.root / str(p)


def row(path, raw):
    p = PackagePath(path)
    p.size = len(raw)
    p.hash = FileHash("sha256=" + base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("="))
    return p


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "pkg").mkdir()
        (self.root / "pkg/a.so").write_bytes(b"synthetic A")
        (self.root / "pkg/b.py").write_bytes(b"synthetic B")
        self.rows = [row("pkg/a.so", b"synthetic A"), row("pkg/b.py", b"synthetic B")]
    def fingerprint(self, rows=None):
        return fingerprint_distribution(Dist(self.root, self.rows if rows is None else rows), {"bytes":0,"files":0})
    def test_exact_and_order_independent_fingerprint(self):
        first = self.fingerprint()
        self.assertEqual(first, self.fingerprint(list(reversed(self.rows))))
        self.assertEqual(first["verified_files"], 2)
        self.assertNotIn("pkg", str(first))
    def test_mutated_bytes_or_sizes_hold(self):
        (self.root / "pkg/a.so").write_bytes(b"synthetic X")
        with self.assertRaises(ValueError): self.fingerprint()
        with self.assertRaises(ValueError): file_digest(self.root/"pkg/a.so", 1, {"bytes":0})
    def test_duplicate_symlink_and_budget_hold(self):
        with self.assertRaises(ValueError): self.fingerprint(self.rows+self.rows[:1])
        (self.root/"pkg/link.so").symlink_to(self.root/"pkg/a.so")
        with self.assertRaises(ValueError): self.fingerprint(self.rows+[row("pkg/link.so",b"synthetic A")])
        with patch("scripts.samrad_combined_runtime.MAX_TOTAL", 1), self.assertRaises(ValueError): self.fingerprint()
    def test_outside_and_unhashed_counted_not_read(self):
        un = PackagePath("pkg/unhashed.pyc"); un.hash=None; un.size=None
        report = self.fingerprint(self.rows+[un,row("../outside",b"never read")])
        self.assertEqual((report["unhashed_entries"],report["outside_root_entries"]),(1,1))


if __name__ == "__main__":
    unittest.main()
