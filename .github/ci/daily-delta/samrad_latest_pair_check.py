"""Read-only qualification of a Samråd latest pair against a pinned archive blob.

Caller must independently authenticate the expected Git blob identities.
Does not read source APIs, advance latest, qualify a new receipt or publish.
"""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

from scripts.samrad_archive_receipt import (
    MAX_MANIFEST, MAX_COMPRESSED, MAX_EXPANDED, decode, require, sha,
    utc, validate_payload,
)

SHA1 = re.compile(r"[0-9a-f]{40}")


def blob_id(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def read_bounded(path, limit, expected):
    require(isinstance(expected, str) and SHA1.fullmatch(expected), "invalid expected Git blob")
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit,
            "unexpected local path/size")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit and blob_id(raw) == expected, "pinned Git blob mismatch")
    return raw


def check(manifest_path, archive_dir, manifest_blob, snapshot_blob, latest_blob):
    require(isinstance(latest_blob, str) and SHA1.fullmatch(latest_blob), "invalid latest Git blob")
    manifest = decode(read_bounded(manifest_path, MAX_MANIFEST, manifest_blob))
    checked = utc(manifest.get("checked_at"))
    name = checked.strftime("samrad_%Y%m%dT%H%M%SZ.json.gz")
    info = manifest.get("snapshot")
    require(isinstance(info, dict) and set(info) == {"path", "bytes", "sha256"}
            and info["path"] == "data/samrad_snapshots/" + name, "manifest path/date mismatch")
    snapshot = read_bounded(archive_dir / name, MAX_COMPRESSED, snapshot_blob)
    require(type(info["bytes"]) is int and info["bytes"] == len(snapshot)
            and info["sha256"] == sha(snapshot), "manifest snapshot digest mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(snapshot)) as stream:
        expanded = stream.read(MAX_EXPANDED + 1)
    require(len(expanded) <= MAX_EXPANDED, "expanded size limit")
    payload = decode(expanded)
    validate_payload(manifest, payload, {"checked_at": manifest["checked_at"],
                                         "scope_hash": manifest.get("scope_hash")})
    # Match the existing collector's atomic_write_json encoding exactly.
    rendered = (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    derived_blob = blob_id(rendered)
    consistent = derived_blob == latest_blob
    return {"status": "PASS" if consistent else "HOLD",
            "checked_at": manifest["checked_at"], "scope_hash": manifest["scope_hash"],
            "manifest_blob": manifest_blob, "snapshot_blob": snapshot_blob,
            "expected_latest_blob": latest_blob, "rendered_latest_blob": derived_blob,
            "manifest_payload_validated": True, "latest_byte_identity_matches": consistent,
            "records_in_scope": sum(x["records_in_scope"] for x in manifest["layers"].values()),
            "source_total_reconciled": False, "publication_authorized": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--manifest-blob", required=True)
    parser.add_argument("--snapshot-blob", required=True)
    parser.add_argument("--latest-blob", required=True)
    a = parser.parse_args()
    result = check(a.manifest, a.archive_dir, a.manifest_blob, a.snapshot_blob, a.latest_blob)
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["status"] == "PASS" else 1)
