"""Offline checks for the modular handover. No network or real data."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STREAMS = ROOT / "docs" / "handover"


def git(root, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=check, capture_output=True, text=True,
    )


def write(root, path, data):
    p = root / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


class HandoverRoutingTests(unittest.TestCase):
    def test_exact_unique_stream_routes(self):
        index = (ROOT / "docs/AI_HANDOVER.md").read_text(encoding="utf-8")
        registry = (STREAMS / "README.md").read_text(encoding="utf-8")
        routes = re.findall(r"\]\(handover/([a-z-]+\.md)\)", index)
        registry_routes = re.findall(r"\]\(([a-z-]+\.md)\)", registry)
        registered = {p.name for p in STREAMS.glob("*.md")
                      if p.name not in {"README.md", "MIGRATION.md"}}
        self.assertEqual(len(routes), len(set(routes)))
        self.assertEqual(set(routes), registered)
        self.assertEqual(set(registry_routes), registered)
        self.assertEqual(len(registry_routes), len(registered))
        self.assertLess(len(index.encode("utf-8")), 8192)

    def test_each_stream_has_pinned_evidence_and_next_revision_contract(self):
        for p in STREAMS.glob("*.md"):
            if p.name in {"README.md", "MIGRATION.md"}:
                continue
            with self.subTest(path=p.name):
                s = p.read_text(encoding="utf-8")
                self.assertRegex(s, r"/blob/[0-9a-f]{40}/docs/AI_HANDOVER\.md#L\d+-L\d+")
                self.assertIn("nästa konkreta steg", s)
                self.assertIn("bevara tidigare revisioner", s)


class GitHandoverRehearsalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        git(self.root, "init", "-b", "main")
        git(self.root, "config", "user.name", "Handover fixture")
        git(self.root, "config", "user.email", "fixture@example.invalid")
        git(self.root, "config", "commit.gpgsign", "false")
        self.original = b"# Original\r\n[Runbook](runbook.md)\nEvidence \xc3\xa5\n"
        write(self.root, "docs/AI_HANDOVER.md", self.original)
        write(self.root, "docs/runbook.md", b"# Runbook\n")
        self.commit("legacy")
        self.legacy = git(self.root, "rev-parse", "HEAD").stdout.strip()
        self.digest = self.blob("docs/AI_HANDOVER.md")

    def commit(self, msg):
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", msg)

    def blob(self, path, rev="HEAD"):
        return git(self.root, "rev-parse", f"{rev}:{path}").stdout.strip()

    def cutover(self):
        write(self.root, "docs/AI_HANDOVER_HISTORY.md", self.original)
        write(self.root, "docs/AI_HANDOVER.md",
              b"[A](handover/a.md)\n[B](handover/b.md)\n")
        write(self.root, "docs/handover/a.md", b"# A\noriginal\n")
        write(self.root, "docs/handover/b.md", b"# B\noriginal\n")
        self.commit("cutover")

    def test_archive_is_identical_blob_and_relative_link_survives(self):
        self.cutover()
        self.assertEqual(self.digest, self.blob("docs/AI_HANDOVER_HISTORY.md"))
        self.assertEqual(self.original,
                         (self.root / "docs/AI_HANDOVER_HISTORY.md").read_bytes())
        self.assertTrue((self.root / "docs/runbook.md").is_file())

    def test_parallel_disjoint_workstreams_merge_and_keep_history(self):
        self.cutover()
        index_blob = self.blob("docs/AI_HANDOVER.md")
        git(self.root, "checkout", "-b", "a")
        write(self.root, "docs/handover/a.md", b"# A\noriginal\nnew A\n")
        self.commit("a")
        git(self.root, "checkout", "main")
        git(self.root, "checkout", "-b", "b")
        write(self.root, "docs/handover/b.md", b"# B\noriginal\nnew B\n")
        self.commit("b")
        git(self.root, "checkout", "main")
        git(self.root, "merge", "--no-ff", "a", "-m", "merge a")
        git(self.root, "merge", "--no-ff", "b", "-m", "merge b")
        self.assertEqual(index_blob, self.blob("docs/AI_HANDOVER.md"))
        self.assertEqual(self.digest, self.blob("docs/AI_HANDOVER_HISTORY.md"))
        self.assertIn(b"new A", (self.root / "docs/handover/a.md").read_bytes())
        self.assertIn(b"new B", (self.root / "docs/handover/b.md").read_bytes())

    def test_old_simultaneous_prepends_conflict(self):
        git(self.root, "checkout", "-b", "old-a")
        write(self.root, "docs/AI_HANDOVER.md", b"A\n" + self.original)
        self.commit("a")
        git(self.root, "checkout", "main")
        git(self.root, "checkout", "-b", "old-b")
        write(self.root, "docs/AI_HANDOVER.md", b"B\n" + self.original)
        self.commit("b")
        git(self.root, "checkout", "old-a")
        result = git(self.root, "merge", "--no-ff", "old-b", "-m", "conflict", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("docs/AI_HANDOVER.md",
                      git(self.root, "diff", "--name-only", "--diff-filter=U").stdout)

    def test_stale_legacy_write_conflicts_with_cutover(self):
        git(self.root, "checkout", "-b", "legacy-writer")
        write(self.root, "docs/AI_HANDOVER.md", b"Legacy new\n" + self.original)
        self.commit("legacy update")
        git(self.root, "checkout", "main")
        self.cutover()
        result = git(self.root, "merge", "--no-ff", "legacy-writer", "-m", "hold", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("docs/AI_HANDOVER.md",
                      git(self.root, "diff", "--name-only", "--diff-filter=U").stdout)
        self.assertEqual(self.digest, self.blob("docs/AI_HANDOVER_HISTORY.md"))

    def test_same_stream_overlap_still_conflicts(self):
        self.cutover()
        git(self.root, "checkout", "-b", "a1")
        write(self.root, "docs/handover/a.md", b"# A\nA1\noriginal\n")
        self.commit("a1")
        git(self.root, "checkout", "main")
        git(self.root, "checkout", "-b", "a2")
        write(self.root, "docs/handover/a.md", b"# A\nA2\noriginal\n")
        self.commit("a2")
        git(self.root, "checkout", "a1")
        result = git(self.root, "merge", "--no-ff", "a2", "-m", "hold", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("docs/handover/a.md",
                      git(self.root, "diff", "--name-only", "--diff-filter=U").stdout)


if __name__ == "__main__":
    unittest.main()
