import gzip
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.samrad_archive_custody import archive_entries, git, tree_union, union

P = "data/samrad_snapshots/"
A = P + "samrad_20261222T142450Z.json.gz"
B = P + "samrad_20261223T140529Z.json.gz"
C = P + "samrad_20261224T120000Z.json.gz"


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / "work"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Synthetic")
        git(self.repo, "config", "user.email", "synthetic@example.invalid")
        self.base = self.commit({A: "original"}, "base")
        self.day1 = self.commit({B: "day1"}, "day1")
        git(self.repo, "checkout", "--detach", self.base)
        self.day2 = self.commit({C: "day2"}, "day2 stale main")

    def commit(self, files, msg):
        for name, value in files.items():
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(gzip.compress(json.dumps({"synthetic": value}).encode(), mtime=0))
        (self.repo / "data/latest.json").write_text(json.dumps({"marker": msg}))
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", msg)
        return git(self.repo, "rev-parse", "HEAD").decode().strip()

    def test_cumulative_union_after_review_rebuild(self):
        prev_head = git(self.repo, "rev-parse", "HEAD")
        prev_index = git(self.repo, "write-tree")
        first = tree_union(self.repo, self.base, [self.day1])
        second = tree_union(self.repo, first["tree"], [self.day2])
        self.assertEqual(second["after"], 3)
        self.assertEqual(second["added"], [C])
        self.assertEqual(archive_entries(self.repo, second["tree"]), union(
            archive_entries(self.repo, self.day1), archive_entries(self.repo, self.day2)))
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), prev_head)
        self.assertEqual(git(self.repo, "write-tree"), prev_index)
        self.assertEqual(git(self.repo, "show", second["tree"] + ":data/latest.json"),
                         git(self.repo, "show", self.base + ":data/latest.json"))

    def test_reverse_source_order_and_repeat(self):
        a = tree_union(self.repo, self.base, [self.day1, self.day2])
        b = tree_union(self.repo, self.base, [self.day2, self.day1])
        self.assertEqual(a["tree"], b["tree"])
        self.assertEqual(tree_union(self.repo, a["tree"], [self.day1, self.day2])["added"], [])

    def test_same_name_different_blob_stops(self):
        conflicting = self.commit({A: "collision"}, "conflict")
        with self.assertRaisesRegex(ValueError, "immutable archive collision"):
            tree_union(self.repo, self.day1, [conflicting])

    def test_symlink_nested_and_unexpected_file_rejected(self):
        for name, kind in [(P + "samrad_20261225T120000Z.json.gz", "symlink"),
                           (P + "unexpected.json", "file"),
                           (P + "sub/samrad_20261225T120000Z.json.gz", "file")]:
            git(self.repo, "checkout", "--detach", self.base)
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            if kind == "symlink":
                p.symlink_to("../latest.json")
            else:
                p.write_text("synthetic")
            git(self.repo, "add", ".")
            git(self.repo, "commit", "-qm", kind)
            with self.assertRaises(ValueError):
                archive_entries(self.repo, git(self.repo, "rev-parse", "HEAD").decode().strip())

    def test_exact_ref_and_invalid_date(self):
        with self.assertRaises(ValueError):
            tree_union(self.repo, "HEAD", [self.day1])
        with self.assertRaises(ValueError):
            union({P + "samrad_20261399T120000Z.json.gz": "a" * 40})
        with self.assertRaises(subprocess.CalledProcessError):
            tree_union(self.repo, self.base, ["a" * 40])

    def test_two_writers_non_fast_forward_rejected_actual_local_git(self):
        remote = Path(self.temp.name) / "bare.git"
        git(self.repo, "init", "--bare", str(remote))
        one = tree_union(self.repo, self.base, [self.day1])
        two = tree_union(self.repo, self.base, [self.day2])
        def commit_tree(tree, parent):
            return git(self.repo, "commit-tree", tree, "-p", parent, "-m", "synthetic append").decode().strip()
        head1, head2 = commit_tree(one["tree"], self.base), commit_tree(two["tree"], self.base)
        git(self.repo, "push", str(remote), self.base + ":refs/heads/history")
        git(self.repo, "push", str(remote), head1 + ":refs/heads/history")
        with self.assertRaises(subprocess.CalledProcessError):
            git(self.repo, "push", str(remote), head2 + ":refs/heads/history")
        combined = tree_union(self.repo, head1, [head2])
        accepted = commit_tree(combined["tree"], head1)
        git(self.repo, "push", str(remote), accepted + ":refs/heads/history")
        self.assertEqual(archive_entries(remote, accepted), archive_entries(self.repo, combined["tree"]))
        self.assertEqual(combined["after"], 3)


if __name__ == "__main__":
    unittest.main()
