"""Synthetic-only integration of rewetting staging, report validation and local Git CAS.

The repository is always created inside a fresh TemporaryDirectory, without a
remote or working checkout. No authority calls or production publication are
implemented here. This tests the transaction boundary of a Git-based source
publication, not GH branch protection, remote push, or live source completeness.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from scripts import collect_skogsstyrelsen_rewetting as collector
from scripts import rewetting_publication_contract as contract

PREFIX = "data/skogsstyrelsen-atervatning/"
PATHS = (contract.SNAPSHOT, contract.HISTORY, contract.REPORT)
BRANCH = "refs/heads/main"
SYNTHETIC_LAYER = "Synthetic rewetting layer"


@dataclass(frozen=True)
class PreparedPublication:
    base: str
    commit: str


class SyntheticRepository:
    """Owns its isolated bare repository and never accepts an external repo path."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="rewetting-synthetic-")
        self.root = Path(self._tmp.name)
        self.repo = self.root / "bare.git"
        # Do not inherit Git configuration, working tree, credentials or hooks.
        self.env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.root),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "Synthetic test",
            "GIT_AUTHOR_EMAIL": "synthetic@example.invalid",
            "GIT_COMMITTER_NAME": "Synthetic test",
            "GIT_COMMITTER_EMAIL": "synthetic@example.invalid",
            "LC_ALL": "C",
        }
        self._prepared = {}
        try:
            self._git("init", "--bare", "--template=", "--initial-branch=main")
            # An unrelated file tests that a source publication does not erase
            # other project contents.
            with tempfile.TemporaryDirectory(dir=self.root) as scratch:
                index = Path(scratch) / "index"
                tree = self._tree(None, {"sentinel.txt": b"unrelated project data\n"}, index)
            root_commit = self._commit(tree, None)
            self._git("update-ref", BRANCH, root_commit, "0" * len(root_commit))
        except BaseException:
            self.close()
            raise

    def close(self):
        self._tmp.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _git(self, *args, data=None, index=None):
        env = dict(self.env)
        if index is not None:
            env["GIT_INDEX_FILE"] = str(index)
        return subprocess.run(
            ["git", "--git-dir", str(self.repo), *args], input=data, env=env,
            cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=True, timeout=15,
        ).stdout

    def head(self):
        return self._git("rev-parse", BRANCH).decode("ascii").strip()

    def _read_at(self, commit, path):
        if not self._git("ls-tree", "-z", commit, "--", path):
            return None
        return self._git("show", f"{commit}:{path}")

    def files_at(self, commit):
        return {name: self._read_at(commit, PREFIX + name) for name in PATHS}

    def _tree(self, base, files, index):
        if base is not None:
            self._git("read-tree", base, index=index)
        for path, payload in files.items():
            sha = self._git("hash-object", "-w", "--stdin", data=payload).decode("ascii").strip()
            self._git("update-index", "--add", "--cacheinfo", f"100644,{sha},{path}", index=index)
        return self._git("write-tree", index=index).decode("ascii").strip()

    def _commit(self, tree, base):
        args = ["commit-tree", tree, "-m", "Synthetic rewetting publication"]
        if base is not None:
            args.extend(["-p", base])
        return self._git(*args).decode("ascii").strip()

    def stage(self, *, features, before_ids, after_ids, observed_at,
              query_endpoint=contract.QUERY_URL, query_where="1=1", spatial_filter=False,
              layer_name=SYNTHETIC_LAYER):
        """Generate candidate using existing collector helpers, then validate it.

        Both ID inventories and all features are injected synthetic inputs.
        Nothing mutates main until publish() accepts this exact staged commit.
        """
        base = self.head()
        old_files = self.files_at(base)
        with tempfile.TemporaryDirectory(dir=self.root) as scratch:
            folder = Path(scratch)
            previous, candidate = folder / "previous", folder / "candidate"
            previous.mkdir()
            candidate.mkdir()
            for name, raw in old_files.items():
                if raw is not None:
                    path = previous / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(raw)
                    if name != contract.REPORT:
                        path = candidate / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(raw)

            old_snapshot = collector.read_snapshot(previous / contract.SNAPSHOT)
            changes = collector.detect_changes(old_snapshot, features, observed_at)
            # Do not turn the first observation into historical added events.
            if not old_snapshot:
                changes = []
            if not old_snapshot or changes:
                collector.write_snapshot(candidate / contract.SNAPSHOT, {
                    "schema_version": 1, "source": contract.LAYER_URL,
                    "query_endpoint": query_endpoint, "layer_name": layer_name,
                    "spatial_reference": 3006, "observed_at": observed_at,
                    "feature_count": len(features), "features": features,
                })
            if changes:
                history = candidate / contract.HISTORY
                history.parent.mkdir(parents=True, exist_ok=True)
                with history.open("a", encoding="utf-8", newline="\n") as stream:
                    for event in changes:
                        stream.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")

            report = contract.build_report(
                previous_dir=previous, candidate_dir=candidate,
                observed_features=features, expected_object_ids=before_ids,
                final_object_ids=after_ids, observed_at=observed_at,
                query_endpoint=query_endpoint, layer_name=layer_name,
                query_where=query_where, spatial_filter=spatial_filter,
            )
            # Write only in the isolated candidate after validation.
            (candidate / contract.REPORT).write_text(
                json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            expected = {name: ((candidate / name).read_bytes() if (candidate / name).exists() else None)
                        for name in PATHS}
            tree = self._tree(base, {PREFIX + name: raw for name, raw in expected.items() if raw is not None},
                              folder / "index")
            commit = self._commit(tree, base)
            # Read back the candidate commit before advancing the public ref.
            if self.files_at(commit) != expected:
                raise ValueError("Staged Git object readback mismatch")
            self._prepared[commit] = (base, expected)
            return PreparedPublication(base, commit)

    def publish(self, prepared):
        """Advance the local ref atomically only from the staged base."""
        if not isinstance(prepared, PreparedPublication):
            raise ValueError("Invalid prepared publication")
        data = self._prepared.get(prepared.commit)
        if data is None or data[0] != prepared.base:
            raise ValueError("Unknown staged publication")
        if self.files_at(prepared.commit) != data[1]:
            raise ValueError("Prepared Git object readback mismatch")
        if self.head() != prepared.base:
            raise ValueError("Stale publication base")
        # Expected old SHA is the real CAS guard even if the ref moves between
        # the previous read and this command. No force update or rollback.
        self._git("update-ref", BRANCH, prepared.commit, prepared.base)
        self._prepared.pop(prepared.commit)
        return prepared.commit
