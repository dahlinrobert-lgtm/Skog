"""Offline byte verifier; never extracts, serves, launches, or publishes."""
import hashlib
import io
import json
import pathlib
import stat
import sys
import zipfile

MANIFEST_SHA = "2d1c98521ad94fbfc16514a3808a86dca3af02ac8d3358156c79ce599fa6faa5"
PREVIEW_SHA = "809718079b89fab69d5b02c7bf75650aecd3a06df49a912c582a327cef10a274"
PREVIEW_BYTES = 141129
ARCHIVE_LIMIT = 128 * 1024
README_LIMIT = 4096


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest_from_bytes(data):
    if sha(data) != MANIFEST_SHA:
        raise ValueError("manifest pin mismatch")
    rows = json.loads(data)
    if len(rows) != 18:
        raise ValueError("manifest roster mismatch")
    return rows


def verify_preview(data):
    if len(data) != PREVIEW_BYTES or sha(data) != PREVIEW_SHA:
        raise ValueError("preview pin mismatch")
    return {"preview_bytes": len(data), "browser_verified": False, "published": False}


def _verify_archive(data, rows):
    if len(data) > ARCHIVE_LIMIT:
        raise ValueError("archive size limit")
    expected = {r["path"]: r for r in rows}
    if len(expected) != len(rows) or "LAS-MIG.txt" in expected:
        raise ValueError("duplicate expected name")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        names = [x.filename for x in infos]
        if len(names) != len(set(names)) or set(names) != set(expected) | {"LAS-MIG.txt"}:
            raise ValueError("archive roster mismatch")
        for member in infos:
            name = member.filename
            mode = member.external_attr >> 16
            if (member.is_dir() or stat.S_ISLNK(mode) or member.flag_bits & 1
                    or member.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise ValueError("unsupported archive entry")
            if name == "LAS-MIG.txt":
                if not 0 < member.file_size <= README_LIMIT:
                    raise ValueError("readme size")
                archive.read(member).decode("utf-8")
                continue
            row = expected[name]
            if member.file_size != row["bytes"]:
                raise ValueError("asset size mismatch")
            payload = archive.read(member)
            if sha(payload) != row["sha256"]:
                raise ValueError("asset digest mismatch")
            git_blob = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
            if git_blob != row["blob"]:
                raise ValueError("asset blob mismatch")
    return {"asset_count": len(expected), "readme_present": True,
            "browser_verified": False, "published": False}


def verify_archive(data, manifest):
    return _verify_archive(data, manifest_from_bytes(manifest))


def bounded_read(path, limit):
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("input size limit")
    return data


def main(args):
    if len(args) != 2 or args[0] not in ("--verify-preview", "--verify-portal"):
        raise ValueError("verification-only CLI")
    if args[0] == "--verify-preview":
        return verify_preview(bounded_read(args[1], PREVIEW_BYTES))
    manifest = pathlib.Path(__file__).with_name("pm035-entry-acceptance-assets.json")
    return verify_archive(bounded_read(args[1], ARCHIVE_LIMIT), bounded_read(manifest, 8192))


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]), sort_keys=True))
    except (ValueError, OSError, UnicodeError, zipfile.BadZipFile, RuntimeError):
        print("HOLD: offline delivery verification failed", file=sys.stderr)
        sys.exit(2)
