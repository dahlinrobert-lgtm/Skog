"""Plan and apply an immutable Samråd archive union in a local Git repository.

No remote calls, branch mutation, push, source fetch or latest-state changes.
Caller must independently qualify the source commits and protected remote ref.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import os

PREFIX = "data/samrad_snapshots/"
NAME = re.compile(r"samrad_(\d{8}T\d{6}Z)\.json\.gz")
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")


def git(repo, *args, env=None, data=None):
    return subprocess.run(
        ["git", "-C", str(repo), *args], input=data, capture_output=True,
        check=True, env=env,
    ).stdout


def identity(value):
    if not isinstance(value, str) or not OID.fullmatch(value):
        raise ValueError("exact object ID required")
    return value


def valid_path(path):
    if not path.startswith(PREFIX):
        raise ValueError("unexpected archive path")
    name = path[len(PREFIX):]
    match = NAME.fullmatch(name)
    if not match:
        raise ValueError("unexpected archive filename")
    datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ")
    return path


def archive_entries(repo, treeish):
    """Read exact tree metadata; nested paths, symlinks and gitlinks fail."""
    treeish = identity(treeish)
    raw = git(repo, "ls-tree", "-r", "-t", "-z", treeish, "--", PREFIX.rstrip("/"))
    result = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split(" ")
        path = name.decode("ascii")
        if path in ("data", PREFIX.rstrip("/")) and mode == "040000" and kind == "tree":
            continue
        valid_path(path)
        if mode != "100644" or kind != "blob" or path in result:
            raise ValueError("invalid archive entry")
        result[path] = identity(oid)
    return result


def union(base, *sources):
    """Same filename/same bytes is idempotent; same filename/new bytes stops."""
    result = {}
    for source in (base, *sources):
        for path, oid in source.items():
            valid_path(path)
            identity(oid)
            if path in result and result[path] != oid:
                raise ValueError(f"immutable archive collision: {path}")
            result[path] = oid
    return dict(sorted(result.items()))


def tree_union(repo, base, sources):
    """Create a local detached tree, never changing HEAD, index or remote refs."""
    base = identity(base)
    before = archive_entries(repo, base)
    expected = union(before, *(archive_entries(repo, s) for s in sources))
    with TemporaryDirectory(prefix="samrad-index-") as directory:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(directory) / "index"))
        git(repo, "read-tree", base, env=env)
        for path, oid in expected.items():
            if path not in before:
                git(repo, "update-index", "--add", "--cacheinfo", "100644", oid, path, env=env)
        tree = git(repo, "write-tree", env=env).decode("ascii").strip()
    if archive_entries(repo, tree) != expected:
        raise ValueError("archive tree readback mismatch")
    # Prove no other path changed, including latest, manifests and bundles.
    changed = git(repo, "diff-tree", "--no-commit-id", "--name-status", "-r", "-z", base, tree)
    parts = changed.split(b"\0")
    if parts[-1] != b"":
        raise ValueError("invalid diff framing")
    pairs = list(zip(parts[:-1:2], parts[1:-1:2], strict=True))
    additions = set(expected) - set(before)
    if len(pairs) != len(additions) or any(
        status != b"A" or path.decode("ascii") not in additions for status, path in pairs
    ):
        raise ValueError("unexpected tree diff")
    return {"tree": tree, "before": len(before), "after": len(expected),
            "added": sorted(additions), "status": "local_tree_only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--base", required=True, help="exact existing commit/tree object ID")
    parser.add_argument("--source", action="append", required=True, help="exact source commit/tree IDs")
    a = parser.parse_args()
    print(json.dumps(tree_union(a.repo, a.base, a.source), sort_keys=True))


if __name__ == "__main__":
    main()
