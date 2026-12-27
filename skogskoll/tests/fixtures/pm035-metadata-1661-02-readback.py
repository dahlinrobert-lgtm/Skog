"""Inert synthetic rehearsal of the *new* sealed 1.66.1 original ZIP.

No CLI, network, artifact download, archive extraction, workflow or real
receipt processing. A synthetic label is not authenticated custody. The
semantic replay uses only validated fixed names in a fresh private temporary
directory for synthetic fixtures; real custody needs a separately approved
input/identity/storage route. Nothing here authorizes runtime or publication.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import tempfile
import types
import zipfile

VERSION = "1.66.1"
GATE_PIN = "3d87a8730083a3f54c8ccdd8d3cb193d7d4eada2afbf958a6d960bfed548766a"
RUNNER_PIN = "d41c1d4b15a659703b5fa4b70e1af3321bd3cb1455cdf14d29c5855f406a198a"
WORKFLOW = ".github/workflows/pm035-consolidated-metadata-1661-02.yml"
ARCHIVE = "pm035-private-metadata-1661-02.zip"
SCHEMA = "pm035-private-metadata-custody-1661-02"
ENVELOPE = "pm035-synthetic-metadata-readback-1661-02-v1"
PREFIX = ("attempt-started.json", "index.json", "tag-receipt.json",
          "manifest.json", "playwright.json", "playwright-core.json", "release.json")
SUMMARY = "summary.json"
MANIFEST = "custody-manifest.json"
MAX_RAW = 2 * 1024 * 1024
MAX_GENERATED = 4096
MAX_TOTAL = 5 * MAX_RAW + 3 * MAX_GENERATED
MAX_ZIP = MAX_TOTAL + MAX_GENERATED + 65536
LIMITS = {n: MAX_GENERATED if n in (PREFIX[0], PREFIX[2], SUMMARY)
          else MAX_RAW for n in (*PREFIX, SUMMARY)}
MARKER = {"scope": "PM035-METADATA-ONLY-1.66.1", "max_gets": 5,
          "max_bytes_each": MAX_RAW, "outer_deadline_seconds": 120}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def object_value(raw):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                       parse_constant=lambda _: require(False, "non-finite"))
    require(type(value) is dict, "JSON object")
    return value


def module(raw, pin, name):
    require(type(raw) is bytes and sha(raw) == pin, "source pin")
    mod = types.ModuleType(name)
    mod.__file__ = name + ".py"  # inert functions only; no main entry point
    exec(compile(raw, mod.__file__, "exec"), mod.__dict__)
    return mod


def inspect_envelope(raw, statement):
    require(type(raw) is bytes and 22 <= len(raw) <= MAX_ZIP, "archive size")
    expected = {"schema": ENVELOPE, "kind": "SYNTHETIC_ONLY",
                "visibility": "PRIVATE_DECLARED", "version": VERSION,
                "workflow_path": WORKFLOW, "artifact_name": ARCHIVE,
                "run_id": "SYNTHETIC-RUN-1661-02",
                "artifact_id": "SYNTHETIC-ARTIFACT-1661-02",
                "archive_bytes": len(raw), "archive_sha256": "sha256:" + sha(raw)}
    require(type(statement) is dict and statement == expected
            and type(statement["archive_bytes"]) is int, "fixture envelope")


def members(raw):
    # Bound central directory, count, roster and each member before reading any
    # member payload. Exact canonical re-pack later denies hidden/extra bytes.
    require(raw[:4] == b"PK\x03\x04" and raw[-22:-18] == b"PK\x05\x06",
            "canonical ZIP framing")
    sig, disk, start_disk, disk_count, count, central_size, central_offset, comment = \
        struct.unpack("<4s4H2LH", raw[-22:])
    require(disk == start_disk == comment == 0 and disk_count == count
            and 2 <= count <= len(LIMITS) + 1
            and 0 < central_offset < len(raw) - 22
            and central_offset + central_size == len(raw) - 22
            and central_size <= count * (46 + max(map(len, (*LIMITS, MANIFEST)))),
            "central directory bounds")
    data = {}
    with zipfile.ZipFile(io.BytesIO(raw), "r") as z:
        infos = z.infolist()
        require(len(infos) == count and not z.comment, "member count")
        names = [x.filename for x in infos]
        require(len(set(names)) == len(names) and names[-1] == MANIFEST,
                "member uniqueness/order")
        originals = set(names[:-1])
        body = originals - {SUMMARY}
        require(bool(body) and originals <= set(LIMITS)
                and body == set(PREFIX[:len(body)])
                and names[:-1] == [n for n in LIMITS if n in originals],
                "original prefix")
        offsets = set()
        for item in infos:
            name = item.filename
            limit = MAX_GENERATED if name == MANIFEST else LIMITS[name]
            require(item.orig_filename == name and not item.is_dir()
                    and item.compress_type == zipfile.ZIP_STORED
                    and item.flag_bits == 0 and not item.extra and not item.comment
                    and item.create_system == 3
                    and item.external_attr == (stat.S_IFREG | 0o600) << 16
                    and item.date_time == (2020, 1, 1, 0, 0, 0)
                    and 0 < item.file_size == item.compress_size <= limit
                    and 0 <= item.header_offset < central_offset
                    and item.header_offset not in offsets, "member shape")
            offsets.add(item.header_offset)
        require(min(offsets) == 0 and sum(i.file_size for i in infos[:-1]) <= MAX_TOTAL,
                "member bounds")
        for item in infos:
            with z.open(item, "r") as stream:
                raw_member = stream.read(item.file_size + 1)
            require(len(raw_member) == item.file_size, "member readback")
            data[item.filename] = raw_member
    return data


def scope_matches(data):
    try:
        actual = object_value(data[PREFIX[0]])
        return actual == MARKER and all(type(actual[k]) is int for k in MARKER if k != "scope")
    except (ValueError, KeyError, TypeError, RecursionError):
        return False


def replay_full(data, gate):
    # No extract/extractall: only exact, pre-validated fixed names, in an
    # exclusive synthetic temp. No raw bytes or underlying exceptions returned.
    require(set(data) == set(LIMITS), "full scope")
    with tempfile.TemporaryDirectory(prefix="pm035-synthetic-replay-") as directory:
        root = Path(directory)
        require(stat.S_IMODE(root.stat().st_mode) == 0o700, "temp mode")
        for name, raw in data.items():
            fd = os.open(root / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(raw)
        result = gate.evaluate(root)
        summary = object_value(data[SUMMARY])
        require(result["decision"] == "CONSISTENT_METADATA_ONLY"
                and result["version"] == VERSION
                and all(result[k] == summary[k] for k in
                        ("index_digest", "manifest_digest", "release_tag"))
                and all(result[k] is False for k in
                        ("source_authenticity_verified", "signature_verified",
                         "support_status_verified", "package_bytes_verified",
                         "dependency_closure_verified", "runtime_isolation_verified",
                         "acquisition_authorized", "browser_authorized")), "semantic replay")


def result(state="SYNTHETIC_REJECTED", count=0, matched=False, marker=False, replay=False):
    return {"decision": "HOLD", "state": state, "original_member_count": count,
            "synthetic_format_and_byte_match": matched,
            "scope_marker_matches": marker, "synthetic_metadata_replay_consistent": replay,
            "actual_artifact_readback_verified": False, "source_authenticity_verified": False,
            "support_status_verified": False, "execution_authorized": False,
            "metadata_authorized": False, "acquisition_authorized": False,
            "browser_authorized": False, "hosting_authorized": False,
            "publication_authorized": False}


def review_fixture(raw, envelope, gate_bytes, runner_bytes):
    """Return sanitized HOLD for every outcome; only synthetic fixtures."""
    try:
        inspect_envelope(raw, envelope)
        gate = module(gate_bytes, GATE_PIN, "pm035_pinned_1661_02_gate")
        runner = module(runner_bytes, RUNNER_PIN, "pm035_pinned_1661_02_runner")
        require(gate.VERSION == VERSION and runner.WORKFLOW == WORKFLOW
                and runner.ARCHIVE == ARCHIVE and runner.LIMITS == LIMITS
                and runner.MAX_ZIP == MAX_ZIP and runner.MAX_TOTAL == MAX_TOTAL,
                "candidate identities")
        data = members(raw)
        manifest = object_value(data.pop(MANIFEST))
        require(set(manifest) == {"schema", "transport_result", "decision",
                                 "source_authenticity_verified", "custody_readback_verified",
                                 "acquisition_authorized", "browser_authorized", "files"}
                and manifest["schema"] == SCHEMA and manifest["decision"] == "HOLD"
                and all(manifest[k] is False for k in
                        ("source_authenticity_verified", "custody_readback_verified",
                         "acquisition_authorized", "browser_authorized"))
                and type(manifest["files"]) is dict and set(manifest["files"]) == set(data),
                "manifest shape")
        for name, body in data.items():
            declared = manifest["files"][name]
            require(type(declared) is dict and set(declared) == {"bytes", "sha256"}
                    and type(declared["bytes"]) is int and declared["bytes"] == len(body)
                    and declared["sha256"] == sha(body), "manifest member mismatch")
        state = manifest["transport_result"]
        require(state in ("HOLD", "CONSISTENT_METADATA_ONLY"), "transport result")
        # Exact byte reproduction binds local/central headers, order, manifest
        # canonicalization and payload. The pinned writer is not independent
        # evidence of the original upload or the true exit status.
        packed, replay_state = runner.pack(data, 0 if state == "CONSISTENT_METADATA_ONLY" else 2)
        require(packed == raw and replay_state == state, "canonical byte replay")
        marker = scope_matches(data)
        if state == "CONSISTENT_METADATA_ONLY":
            require(marker, "versioned marker")
            replay_full(data, gate)
            return result("SYNTHETIC_COMPLETE_CONSISTENT", len(data), True, True, True)
        return result("SYNTHETIC_PARTIAL_OR_FAILED", len(data), True, marker, False)
    except Exception:
        # Fixed sanitized rejection; no raw metadata, IDs, SHA or exception detail.
        return result()
