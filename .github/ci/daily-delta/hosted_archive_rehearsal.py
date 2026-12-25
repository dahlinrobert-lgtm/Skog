"""Disposable file:// Git transport rehearsal; no GitHub archive or provider access."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.samrad_archive_custody import archive_entries, git
from scripts.samrad_archive_writer import prepare_append, verify_history

REF = "refs/heads/synthetic-history"
PREFIX = "data/samrad_snapshots/"
# Deliberately synthetic metadata exercises the same pure production guard;
# it is NOT evidence of a real GitHub ruleset or Actions identity.
RULE = {
    "id": 30519055, "name": "Protect-samrad-monitor-history", "target": "branch",
    "source_type": "Repository", "source": "dahlinrobert-lgtm/Skog",
    "enforcement": "active",
    "conditions": {"ref_name": {"include": ["refs/heads/samrad-monitor-history"], "exclude": []}},
    "bypass_actors": [], "current_user_can_bypass": "never",
    "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}],
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def configure(repo):
    git(repo, "config", "user.name", "Synthetic rehearsal")
    git(repo, "config", "user.email", "synthetic@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")


def make_snapshot(repo, day, value):
    path = PREFIX + f"samrad_200001{day:02d}T000000Z.json.gz"
    body = json.dumps({"synthetic": True, "value": value}, sort_keys=True).encode()
    payload = gzip.compress(body, mtime=0)
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    git(repo, "add", "--", path)
    git(repo, "commit", "-qm", "synthetic snapshot")
    commit = git(repo, "rev-parse", "HEAD").decode().strip()
    blob = git(repo, "hash-object", "--", path).decode().strip()
    require(archive_entries(repo, commit).get(path) == blob, "source blob mismatch")
    require(gzip.decompress(git(repo, "cat-file", "blob", blob)) == body, "source gzip mismatch")
    return commit, path, blob, payload


def ref(repo):
    return git(repo, "rev-parse", REF).decode().strip()


def clone(root, remote, name):
    dest = root / name
    git(root, "clone", "-q", "--no-local", "--no-hardlinks", "--branch",
        "synthetic-history", remote, str(dest))
    configure(dest)
    return dest


def main():
    require(os.environ.get("GIT_ALLOW_PROTOCOL") == "file", "file-only protocol required")
    require(os.environ.get("GIT_CONFIG_NOSYSTEM") == "1", "system git config not disabled")
    require(os.environ.get("GIT_CONFIG_GLOBAL") == os.devnull, "global git config not disabled")
    require(os.environ.get("GIT_TERMINAL_PROMPT") == "0", "terminal prompt disabled required")
    with tempfile.TemporaryDirectory(prefix="samrad-fictional-") as directory:
        root = Path(directory)
        bare = root / "bare.git"
        seedrepo = root / "seed"
        git(root, "init", "--bare", "-q", str(bare))
        git(bare, "config", "receive.denyNonFastForwards", "true")
        git(bare, "config", "receive.denyDeletes", "true")
        git(root, "init", "-q", str(seedrepo))
        configure(seedrepo)
        seed, a, ab, ap = make_snapshot(seedrepo, 1, "seed")
        remote = bare.as_uri()
        git(seedrepo, "push", remote, seed + ":" + REF)
        require(ref(bare) == seed, "seed readback")
        one = clone(root, remote, "writer-one")
        two = clone(root, remote, "writer-two")
        src1, b, bb, bp = make_snapshot(one, 2, "one")
        src2, c, cb, cp = make_snapshot(two, 3, "two")
        first = prepare_append(one, seed, seed, src1, {b: bb}, RULE)
        stale = prepare_append(two, seed, seed, src2, {c: cb}, RULE)
        require(first["status"] == stale["status"] == "detached_commit_only", "detached plans")
        git(one, "push", remote, first["commit"] + ":" + REF)
        require(ref(bare) == first["commit"], "first push readback")
        try:
            git(two, "push", remote, stale["commit"] + ":" + REF)
        except subprocess.CalledProcessError:
            require(ref(bare) == first["commit"], "rejected push mutated remote")
        else:
            raise RuntimeError("stale writer unexpectedly accepted")
        # Exactly one bounded retry with independent observed head comparison.
        git(two, "fetch", "--no-tags", remote, REF)
        observed = git(two, "rev-parse", "FETCH_HEAD").decode().strip()
        require(observed == first["commit"] == ref(bare), "retry head mismatch")
        retry = prepare_append(two, seed, observed, src2, {c: cb}, RULE)
        git(two, "push", remote, retry["commit"] + ":" + REF)
        expected = retry["commit"]
        require(ref(bare) == expected, "second push readback")
        # Fresh reader transports data into an independent object database.
        reader = clone(root, remote, "reader")
        require(git(reader, "rev-parse", "HEAD").decode().strip() == expected, "reader head")
        require(verify_history(reader, seed, expected) == {"transitions": 2, "entries": 3},
                "history replay mismatch")
        require(archive_entries(reader, expected) == {a: ab, b: bb, c: cb}, "union mismatch")
        for path, oid, payload in [(a, ab, ap), (b, bb, bp), (c, cb, cp)]:
            actual = git(reader, "cat-file", "blob", oid)
            require(actual == payload and (reader / path).read_bytes() == payload,
                    "restored bytes mismatch")
        # Retry an already-retained observation; no new commit or push.
        repeat = prepare_append(two, seed, expected, src2, {c: cb}, RULE)
        require(repeat["status"] == "already_retained" and repeat["commit"] == expected,
                "idempotency mismatch")
        # An ordinary deletion would be a fast-forward: application guard rejects
        # it even though a non-fast-forward ruleset alone would not protect it.
        (reader / a).unlink()
        git(reader, "add", "-A")
        git(reader, "commit", "-qm", "synthetic deletion (not pushed)")
        deletion = git(reader, "rev-parse", "HEAD").decode().strip()
        try:
            verify_history(reader, seed, deletion)
        except ValueError as error:
            require("archive prefix changed" in str(error), "wrong deletion rejection")
        else:
            raise RuntimeError("deletion accepted")
        require(ref(bare) == expected, "remote changed by diagnostic")
        print(json.dumps({"status": "PASS", "synthetic_only": True, "transport": "file",
                          "snapshot_count": 3, "transitions": 2, "stale_push_rejected": True,
                          "bounded_replans": 1, "independent_readback": True,
                          "exact_gzip_bytes": True, "idempotent_retry": True,
                          "ordinary_deletion_rejected": True, "remote_github_qualified": False},
                         sort_keys=True))


if __name__ == "__main__":
    main()
