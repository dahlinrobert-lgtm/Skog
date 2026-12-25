"""Offline qualification for a future protected Samråd archive writer.

No network, ref update, credential access, push, or source collection.
The caller supplies independently observed ruleset metadata, pinned object
identities and an explicit allowlist of already-qualified new archive blobs.
"""
from __future__ import annotations

from .samrad_archive_custody import (
    PREFIX, archive_entries, git, identity, tree_union, valid_path,
)

REPOSITORY = "dahlinrobert-lgtm/Skog"
RULE_ID = 30519055
RULE_NAME = "Protect-samrad-monitor-history"
REF = "refs/heads/samrad-monitor-history"
MAX_TRANSITIONS = 4096


def qualify_ruleset(metadata):
    """Exact known rule, not a proof of remote enforcement or identity."""
    expected = {
        "id": RULE_ID, "name": RULE_NAME, "target": "branch",
        "source_type": "Repository", "source": REPOSITORY, "enforcement": "active",
        "conditions": {"ref_name": {"include": [REF], "exclude": []}},
        "bypass_actors": [], "current_user_can_bypass": "never",
    }
    if not isinstance(metadata, dict) or any(metadata.get(k) != v for k, v in expected.items()):
        raise ValueError("unqualified history ruleset")
    rules = metadata.get("rules")
    if not isinstance(rules, list) or len(rules) != 2 or not all(
        isinstance(r, dict) and set(r) == {"type"} for r in rules
    ) or {r["type"] for r in rules} != {"deletion", "non_fast_forward"}:
        raise ValueError("unexpected ruleset rules")


def archive_only(repo, commit):
    """Archive-only tree, no silent metadata, files or sibling paths."""
    entries = archive_entries(repo, commit)
    if not entries:
        raise ValueError("empty history")
    raw = git(repo, "ls-tree", "-r", "-t", "-z", identity(commit))
    paths = {part.split(b"\t", 1)[1].decode("ascii") for part in raw.split(b"\0") if part}
    if paths != {"data", PREFIX.rstrip("/"), *entries}:
        raise ValueError("history tree has unexpected paths")
    return entries


def parents(repo, commit):
    if git(repo, "cat-file", "-t", identity(commit)).strip() != b"commit":
        raise ValueError("expected commit")
    line = git(repo, "rev-list", "--parents", "--max-count=1", commit).decode("ascii").split()
    if not line or line[0] != commit:
        raise ValueError("unexpected commit identity")
    return [identity(p) for p in line[1:]]


def verify_transition(repo, before, after):
    """Refuse ordinary fast-forward deletion, rewrite, empty or merge commits."""
    if parents(repo, after) != [identity(before)]:
        raise ValueError("not a single-parent append")
    prior = archive_only(repo, before)
    current = archive_only(repo, after)
    if any(current.get(path) != oid for path, oid in prior.items()):
        raise ValueError("archive prefix changed")
    if len(current) <= len(prior):
        raise ValueError("empty append commit")
    return current


def verify_history(repo, seed, head):
    """Verify every post-seed transition, not just endpoint equality.

    Bounded replay fails closed; future trusted checkpoints need independent
    retention before increasing this bound. Seed's earlier provenance is not
    part of the archive-only history.
    """
    seed, head = identity(seed), identity(head)
    archive_only(repo, seed)
    current = head
    n = 0
    while current != seed:
        if n >= MAX_TRANSITIONS:
            raise ValueError("history replay bound reached")
        p = parents(repo, current)
        if len(p) != 1:
            raise ValueError("seed not reached by single-parent chain")
        verify_transition(repo, p[0], current)
        current = p[0]
        n += 1
    return {"transitions": n, "entries": len(archive_only(repo, head))}


def prepare_append(repo, seed, head, source, approved, ruleset):
    """Create a detached single-parent commit only for explicitly approved blobs.

    Same approved filename/blob already present is an idempotent no-op.
    No push/ref writes. Precondition: approved is independently validated,
    not merely a producer's claim. Receipt persistence is a later gate.
    """
    qualify_ruleset(ruleset)
    verify_history(repo, seed, head)
    if not isinstance(approved, dict) or not approved:
        raise ValueError("nonempty approved blob map required")
    for path, oid in approved.items():
        valid_path(path)
        identity(oid)
    supplied = archive_entries(repo, source)
    if any(supplied.get(path) != oid for path, oid in approved.items()):
        raise ValueError("approved blob missing or different in source")
    prior = archive_only(repo, head)
    plan = tree_union(repo, head, [source])
    expected = {path: oid for path, oid in approved.items() if path not in prior}
    if set(plan["added"]) != set(expected):
        raise ValueError("unapproved additions")
    if any(prior.get(path, oid) != oid for path, oid in approved.items()):
        raise ValueError("approved path conflicts with retained archive")
    if not expected:
        return {"status": "already_retained", "head": head, "commit": head, "added": []}
    commit = git(repo, "commit-tree", plan["tree"], "-p", head,
                 "-m", "data(samrad): append qualified archive objects").decode("ascii").strip()
    result = verify_transition(repo, head, commit)
    if any(result.get(path) != oid for path, oid in approved.items()):
        raise ValueError("commit readback differs")
    if set(result) - set(prior) != set(expected):
        raise ValueError("commit additions differ")
    return {"status": "detached_commit_only", "head": head,
            "commit": commit, "added": sorted(expected)}
