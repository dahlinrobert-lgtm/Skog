import copy
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.samrad_archive_custody import archive_entries, git, tree_union
from scripts.samrad_archive_writer import (
    REF, qualify_ruleset, verify_transition, verify_history, prepare_append,
)

P = "data/samrad_snapshots/"
A = P + "samrad_20261222T142450Z.json.gz"
B = P + "samrad_20261223T140529Z.json.gz"
C = P + "samrad_20261224T120000Z.json.gz"
RULE = {"id": 30519055, "name": "Protect-samrad-monitor-history", "target": "branch",
        "source_type": "Repository", "source": "dahlinrobert-lgtm/Skog",
        "enforcement": "active", "conditions": {"ref_name": {"include": [REF], "exclude": []}},
        "bypass_actors": [], "current_user_can_bypass": "never",
        "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}]}


class WriterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Synthetic")
        git(self.repo, "config", "user.email", "synthetic@example.invalid")
        self.seed = self.commit(A, b"seed")
        self.s1 = self.commit(B, b"one")
        git(self.repo, "checkout", "--detach", self.seed)
        self.s2 = self.commit(C, b"two")
        self.approve1 = {B: archive_entries(self.repo, self.s1)[B]}
        self.approve2 = {C: archive_entries(self.repo, self.s2)[C]}

    def commit(self, path, body):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "synthetic")
        return git(self.repo, "rev-parse", "HEAD").decode().strip()

    def prepare(self, head, source, approved, rule=RULE):
        return prepare_append(self.repo, self.seed, head, source, approved, rule)

    def test_exact_ruleset(self):
        qualify_ruleset(RULE)
        for key, value in [("id", 1), ("enforcement", "disabled"),
                           ("source", "other/repo"), ("target", "tag"),
                           ("current_user_can_bypass", "always"), ("bypass_actors", [{}]),
                           ("conditions", {"ref_name": {"include": ["~ALL"], "exclude": []}}),
                           ("rules", [{"type": "deletion"}])]:
            rule = copy.deepcopy(RULE); rule[key] = value
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    qualify_ruleset(rule)

    def test_prepared_append_does_not_change_refs_or_index(self):
        refs = git(self.repo, "show-ref")
        index = git(self.repo, "write-tree")
        first = self.prepare(self.seed, self.s1, self.approve1)
        self.assertEqual(first["status"], "detached_commit_only")
        self.assertEqual(first["added"], [B])
        self.assertEqual(verify_history(self.repo, self.seed, first["commit"]),
                         {"transitions": 1, "entries": 2})
        self.assertEqual(git(self.repo, "show-ref"), refs)
        self.assertEqual(git(self.repo, "write-tree"), index)

    def test_idempotent_retry(self):
        first = self.prepare(self.seed, self.s1, self.approve1)
        second = self.prepare(first["commit"], self.s1, self.approve1)
        self.assertEqual(second["status"], "already_retained")
        self.assertEqual(second["commit"], first["commit"])

    def test_unapproved_or_mismatched_blob_stops(self):
        with self.assertRaisesRegex(ValueError, "missing or different"):
            self.prepare(self.seed, self.s1, self.approve2)
        with self.assertRaisesRegex(ValueError, "unapproved additions"):
            self.prepare(self.seed, self.s1, {A: archive_entries(self.repo, self.seed)[A]})
        with self.assertRaises(ValueError):
            self.prepare(self.seed, self.s1, {})

    def test_ordinary_fast_forward_deletion_and_rewrite_rejected(self):
        good = self.prepare(self.seed, self.s1, self.approve1)["commit"]
        git(self.repo, "checkout", "--detach", good)
        (self.repo / A).unlink()
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "ordinary deletion")
        deletion = git(self.repo, "rev-parse", "HEAD").decode().strip()
        with self.assertRaisesRegex(ValueError, "archive prefix changed"):
            verify_history(self.repo, self.seed, deletion)
        # Re-adding identical seed bytes does not hide the intervening deletion.
        readded = self.commit(A, b"seed")
        with self.assertRaisesRegex(ValueError, "archive prefix changed"):
            verify_history(self.repo, self.seed, readded)
        git(self.repo, "checkout", "--detach", good)
        rewritten = self.commit(A, b"overwritten")
        with self.assertRaisesRegex(ValueError, "archive prefix changed"):
            verify_transition(self.repo, good, rewritten)

    def test_foreign_paths_empty_and_merge_rejected(self):
        git(self.repo, "checkout", "--detach", self.seed)
        extra = self.commit("README.md", b"unrelated")
        with self.assertRaisesRegex(ValueError, "unexpected paths"):
            verify_transition(self.repo, self.seed, extra)
        tree = git(self.repo, "rev-parse", self.seed + "^{tree}").decode().strip()
        empty = git(self.repo, "commit-tree", tree, "-p", self.seed, "-m", "empty").decode().strip()
        with self.assertRaisesRegex(ValueError, "empty append"):
            verify_transition(self.repo, self.seed, empty)
        merged = git(self.repo, "commit-tree", tree, "-p", self.s1, "-p", self.s2,
                     "-m", "merge").decode().strip()
        with self.assertRaisesRegex(ValueError, "single-parent"):
            verify_history(self.repo, self.seed, merged)

    def test_two_writers_local_compare_and_swap_then_bounded_replan(self):
        first = self.prepare(self.seed, self.s1, self.approve1)
        second = self.prepare(self.seed, self.s2, self.approve2)
        git(self.repo, "update-ref", REF, self.seed)
        git(self.repo, "update-ref", REF, first["commit"], self.seed)
        with self.assertRaises(subprocess.CalledProcessError):
            git(self.repo, "update-ref", REF, second["commit"], self.seed)
        actual = git(self.repo, "rev-parse", REF).decode().strip()
        retry = self.prepare(actual, self.s2, self.approve2)
        git(self.repo, "update-ref", REF, retry["commit"], actual)
        self.assertEqual(verify_history(self.repo, self.seed, retry["commit"]),
                         {"transitions": 2, "entries": 3})
        self.assertEqual(archive_entries(self.repo, retry["commit"]),
                         {**archive_entries(self.repo, self.seed), **self.approve1, **self.approve2})


if __name__ == "__main__":
    unittest.main()
