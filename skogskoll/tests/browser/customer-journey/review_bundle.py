"""Offline-only review of the frozen synthetic browser bundle; never authorizes execution."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat

HERE = Path(__file__).resolve().parent
PREFIX = "skogskoll/tests/browser/customer-journey/"
PATHS = tuple(PREFIX + name for name in (
    "index.html", "journey.css", "ui.mjs", "model.mjs", "workspace.mjs",
    "property-fixture.mjs", "inbox-fixture.mjs", "release-client.mjs",
)) + ("skogskoll/tests/browser/supabase-fixture.mjs",) + tuple(
    "skogskoll/src/" + name + ".mjs" for name in (
        "watch-area-repository", "watch-area-preview", "geometry-match",
        "snapshot-envelope-adapter", "change-feed-contract",
    )
) + (PREFIX + "offline_journey.py",)
SOURCE_REVISION = "b9d83be56bb6ad199ee07577bf295f110637061d"
MAX_FILE_BYTES = 64 * 1024
MAX_BUNDLE_BYTES = 256 * 1024


def validate_manifest(manifest):
    if (type(manifest) is not dict or set(manifest) != {"schema", "source_revision", "entries"}
            or manifest["schema"] != "skogssikt-v1-browser-asset-manifest-1"
            or manifest["source_revision"] != SOURCE_REVISION
            or type(manifest["entries"]) is not list or len(manifest["entries"]) != len(PATHS)):
        return False
    total = 0
    for path, row in zip(PATHS, manifest["entries"]):
        if (type(row) is not dict or set(row) != {"path", "bytes", "git_blob", "sha256"}
                or row["path"] != path or type(row["bytes"]) is not int
                or not 1 <= row["bytes"] <= MAX_FILE_BYTES
                or type(row["git_blob"]) is not str or not re.fullmatch("[0-9a-f]{40}", row["git_blob"])
                or type(row["sha256"]) is not str or not re.fullmatch("[0-9a-f]{64}", row["sha256"])):
            return False
        total += row["bytes"]
    return total <= MAX_BUNDLE_BYTES


def exact_tree(root):
    """Enumerate only expected directories, refusing unknown entries without descending."""
    expected = {}
    for rel in map(Path, PATHS):
        for parent in rel.parents:
            expected.setdefault(parent, set())
        for part in (rel, *rel.parents):
            if part != Path("."):
                expected[part.parent].add(part.name)
    if root.is_symlink() or not root.is_dir():
        return False
    for rel, names in expected.items():
        directory = root / rel
        if directory.is_symlink() or not directory.is_dir():
            return False
        # Stop on first extra or symlink; no recursive walk of unknown directories.
        observed = set()
        for entry in directory.iterdir():
            if entry.name not in names or entry.is_symlink():
                return False
            observed.add(entry.name)
        if observed != names:
            return False
    return True


def review_bundle(stage, manifest):
    report = {"schema": "skogssikt-v1-browser-asset-review-1", "status": "hold",
              "asset_status": "unverified", "verified_files": 0, "required_files": len(PATHS),
              "execution_authorized": False, "reason": "invalid_manifest"}
    if not validate_manifest(manifest):
        return report
    try:
        root = Path(stage)
        if not exact_tree(root):
            report["reason"] = "bundle_scope_mismatch"
            return report
        for row in manifest["entries"]:
            path = root / row["path"]
            metadata = path.lstat()
            if (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                    or metadata.st_size != row["bytes"]):
                report["reason"] = "file_type_or_size_mismatch"
                return report
            with path.open("rb") as stream:
                data = stream.read(row["bytes"] + 1)
            git_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            if (len(data) != row["bytes"] or git_blob != row["git_blob"]
                    or hashlib.sha256(data).hexdigest() != row["sha256"]):
                report["reason"] = "file_digest_mismatch"
                return report
            report["verified_files"] += 1
    except (OSError, ValueError):
        report["reason"] = "bundle_unreadable"
        return report
    report.update(asset_status="verified", reason="runtime_isolation_and_owner_decision_pending")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True,
                        help="Explicit disposable directory containing only the 15 reviewed files")
    args = parser.parse_args()
    manifest = json.loads((HERE / "reviewed_asset_manifest.json").read_text(encoding="utf-8"))
    report = review_bundle(args.stage, manifest)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["asset_status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
