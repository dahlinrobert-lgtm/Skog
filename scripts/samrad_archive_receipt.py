"""Offline-only validation of independently pinned Samråd archive receipts.

No trust acquisition, signatures, persistent ledger, fetch, push or publication.
Caller must independently authenticate the pins and readback observation.
"""
from datetime import datetime
import gzip
import hashlib
import io
import json
import re

from .samrad_archive_custody import archive_entries, git, identity, valid_path
from .samrad_archive_writer import archive_only, verify_history, verify_transition

SOURCE = "skogsstyrelsen.samrad"
MANIFEST = "data/samrad_latest_manifest.json"
LAYERS = ("points", "lines", "areas")
COUNTS = ("pages", "records_fetched_in_envelope", "records_in_scope",
          "records_outside_scope", "records_missing_geometry", "records_geometry_error")
MAX_MANIFEST = 1024 * 1024
MAX_COMPRESSED = 64 * 1024 * 1024
MAX_EXPANDED = 256 * 1024 * 1024
PINS = {"seed", "parent", "commit", "readback_head", "source_commit",
        "scope_hash", "checked_at", "manifest_sha256", "snapshot_sha256",
        "path", "previous_receipt_sha256"}
RECEIPT_FIELDS = PINS | {"schema_version", "status", "source_id", "blob", "bytes",
                         "source_total_reconciled"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value),
            "expected SHA-256")
    return value


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def decode(raw):
    def invalid(_value):
        raise ValueError("nonfinite JSON value")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)
    require(isinstance(value, dict), "expected JSON object")
    return value


def utc(value):
    require(isinstance(value, str) and
            re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value),
            "expected explicit UTC timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def number(value):
    return type(value) is int and value >= 0


def read_blob(repo, oid, limit):
    identity(oid)
    require(git(repo, "cat-file", "-t", oid).strip() == b"blob", "not a blob")
    size = int(git(repo, "cat-file", "-s", oid))
    require(0 < size <= limit, "blob size outside bound")
    data = git(repo, "cat-file", "blob", oid)
    require(len(data) == size, "blob size changed")
    return data


def tree_blob(repo, commit, path):
    identity(commit)
    require(git(repo, "cat-file", "-t", commit).strip() == b"commit", "source not commit")
    line = git(repo, "ls-tree", "-z", commit, "--", path)
    entries = line.split(b"\0")
    require(len(entries) == 2 and entries[1] == b"", "missing or ambiguous manifest")
    meta, actual = entries[0].split(b"\t", 1)
    mode, kind, oid = meta.decode("ascii").split(" ")
    require(mode == "100644" and kind == "blob" and actual.decode("ascii") == path,
            "unexpected manifest mode or path")
    return identity(oid)


def validate_payload(manifest, payload, pins):
    for obj in (manifest, payload):
        require(type(obj.get("schema_version")) is int and obj["schema_version"] == 1
                and obj.get("source_id") == SOURCE and obj.get("status") == "success",
                "source/schema/status not qualified")
        require(obj.get("checked_at") == pins["checked_at"] and
                obj.get("scope_hash") == pins["scope_hash"] and
                isinstance(obj.get("scope"), dict) and sha(canonical(obj["scope"])) == pins["scope_hash"],
                "scope or observation identity mismatch")
    require(manifest["scope"] == payload["scope"], "scope mismatch")
    require(manifest.get("completeness_status") == "complete_for_configured_scope"
            and manifest.get("source_total_reconciled") is False,
            "not qualified configured-scope observation")
    for obj in (manifest.get("layers"), payload.get("layers"), payload.get("counts")):
        require(isinstance(obj, dict) and set(obj) == set(LAYERS), "missing or foreign layer")
    for name in LAYERS:
        report = manifest["layers"][name]
        layer = payload["layers"][name]
        counts = payload["counts"][name]
        require(all(isinstance(x, dict) for x in (report, layer, counts)), "invalid layer")
        require(report.get("status") == "complete_for_configured_scope" and
                report.get("pagination_status") == "exhausted" and layer.get("status") == "success",
                "partial layer")
        for key in COUNTS:
            value = report.get(key)
            native = "records_fetched" if key == "records_fetched_in_envelope" else key
            require(number(value) and number(counts.get(key)) and number(layer.get(native))
                    and value == counts[key] == layer[native], "layer counts mismatch")
        require(report["records_missing_geometry"] == report["records_geometry_error"] == 0
                and report["records_fetched_in_envelope"] ==
                report["records_in_scope"] + report["records_outside_scope"], "unreconciled layer counts")
        require(report["records_fetched_in_envelope"] == 0 or report["pages"] > 0,
                "nonempty layer with no pages")
        features = layer.get("features")
        require(isinstance(features, list) and len(features) == report["records_in_scope"]
                and all(isinstance(f, dict) and isinstance(f.get("geometry"), dict)
                        and bool(f["geometry"]) for f in features), "feature count or geometry mismatch")


def qualify_receipt(source_repo, reader_repo, pins, previous_receipt=None):
    """Return canonical receipt only after exact source, archive and anchor replay.

    Pins are independently trusted inputs, NOT proof of provenance. Reader must
    be a separate object database populated by the caller. No I/O except local
    Git reads, no time-based freshness claim, no production authorization.
    """
    require(isinstance(pins, dict) and set(pins) == PINS, "invalid pins")
    for key in ("seed", "parent", "commit", "readback_head", "source_commit"):
        identity(pins[key])
    for key in ("scope_hash", "manifest_sha256", "snapshot_sha256"):
        digest(pins[key])
    path = valid_path(pins["path"])
    checked = utc(pins["checked_at"])
    require(path.endswith(checked.strftime("samrad_%Y%m%dT%H%M%SZ.json.gz")), "filename timestamp mismatch")
    require(pins["commit"] == pins["readback_head"], "independent head mismatch")
    require(source_repo.resolve() != reader_repo.resolve(), "separate reader required")
    require(git(source_repo, "rev-parse", "--path-format=absolute", "--git-common-dir") !=
            git(reader_repo, "rev-parse", "--path-format=absolute", "--git-common-dir"),
            "shared Git directory")
    require(git(reader_repo, "rev-parse", "HEAD").decode("ascii").strip() == pins["readback_head"],
            "reader HEAD mismatch")
    prior = archive_only(reader_repo, pins["parent"])
    require(path not in prior and path > max(prior), "replayed or out-of-order observation")
    if pins["previous_receipt_sha256"] is None:
        require(previous_receipt is None and pins["parent"] == pins["seed"], "missing previous receipt")
    else:
        digest(pins["previous_receipt_sha256"])
        require(isinstance(previous_receipt, bytes) and len(previous_receipt) <= MAX_MANIFEST
                and sha(previous_receipt) == pins["previous_receipt_sha256"], "previous receipt digest mismatch")
        previous = decode(previous_receipt)
        require(set(previous) == RECEIPT_FIELDS and canonical(previous) == previous_receipt and
                previous.get("status") == "qualified_offline_only" and previous.get("schema_version") == 1
                and previous.get("source_id") == SOURCE and previous.get("source_total_reconciled") is False
                and previous.get("seed") == pins["seed"] and previous.get("commit") == pins["parent"]
                and previous.get("readback_head") == pins["parent"]
                and previous.get("scope_hash") == pins["scope_hash"]
                and previous.get("path") == max(prior)
                and prior.get(previous["path"]) == previous.get("blob")
                and utc(previous["checked_at"]) < checked, "previous receipt continuity mismatch")
    verify_history(reader_repo, pins["seed"], pins["commit"])
    current = verify_transition(reader_repo, pins["parent"], pins["commit"])
    require(set(current) - set(prior) == {path}, "not an exact one-observation append")
    source = archive_entries(source_repo, pins["source_commit"])
    blob = current[path]
    require(source.get(path) == blob, "source/archive object mismatch")
    manifest_raw = read_blob(source_repo, tree_blob(source_repo, pins["source_commit"], MANIFEST), MAX_MANIFEST)
    require(sha(manifest_raw) == pins["manifest_sha256"], "manifest digest mismatch")
    manifest = decode(manifest_raw)
    snapshot = read_blob(source_repo, blob, MAX_COMPRESSED)
    restored = read_blob(reader_repo, blob, MAX_COMPRESSED)
    require(snapshot == restored and sha(snapshot) == pins["snapshot_sha256"], "snapshot byte/digest mismatch")
    expected = manifest.get("snapshot")
    require(isinstance(expected, dict) and set(expected) == {"path", "bytes", "sha256"}
            and expected["path"] == path and type(expected["bytes"]) is int
            and expected["bytes"] == len(snapshot) and expected["sha256"] == pins["snapshot_sha256"],
            "manifest snapshot identity mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(snapshot)) as stream:
        expanded = stream.read(MAX_EXPANDED + 1)
    require(len(expanded) <= MAX_EXPANDED, "expanded snapshot outside bound")
    validate_payload(manifest, decode(expanded), pins)
    return canonical({**pins, "schema_version": 1, "status": "qualified_offline_only",
                      "source_id": SOURCE, "blob": blob, "bytes": len(snapshot),
                      "source_total_reconciled": False})
