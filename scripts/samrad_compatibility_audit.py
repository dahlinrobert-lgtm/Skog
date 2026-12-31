"""One-shot aggregate-only audit of pinned retained Samråd Git objects.

No source requests, local archive writes, checkout of source payloads, notification
or publication. Real GitHub blob GETs require explicit approved exact pins.
"""
import argparse
import base64
from collections import Counter
import gzip
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import ssl

from .samrad_archive_receipt import decode, digest, sha, validate_payload
from .samrad_archive_custody import PREFIX, valid_path
from .samrad_snapshot_reader import timestamp_name, validate_complete_payload
from .samrad_completeness import assess, COUNTS, LAYERS

REPOSITORY = "dahlinrobert-lgtm/Skog"
MAX_ARCHIVES = 45
MAX_ARCHIVE_BYTES = 18_038_753
MAX_PAYLOAD_BYTES = 21_250_240
MAX_EXPANDED = 256 * 1024 * 1024
MAX_BLOB = 4 * 1024 * 1024
OID = re.compile(r"[0-9a-f]{40}")


class Hold(ValueError):
    """Fixed diagnostic codes only."""


def need(ok, code):
    if not ok:
        raise Hold(code)


def git_blob_id(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def validate_pins(pins):
    need(isinstance(pins, dict) and set(pins) == {
        "schema_version", "repository", "main", "protected_seed", "scope_hash",
        "archives", "legacy", "seed_tip_sha256"}, "pins_shape")
    need(type(pins["schema_version"]) is int and pins["schema_version"] == 1
         and pins["repository"] == REPOSITORY, "pins_repository")
    for key in ("main", "protected_seed"):
        need(isinstance(pins[key], str) and OID.fullmatch(pins[key]), "pins_commit")
    digest(pins["scope_hash"])
    digest(pins["seed_tip_sha256"])
    archives, legacy = pins["archives"], pins["legacy"]
    need(isinstance(archives, list) and 0 < len(archives) <= MAX_ARCHIVES
         and isinstance(legacy, list) and len(legacy) == 2, "pins_count")
    for entry in archives + legacy:
        need(isinstance(entry, dict) and set(entry) == {"path", "blob", "bytes"}
             and isinstance(entry["path"], str)
             and isinstance(entry["blob"], str) and OID.fullmatch(entry["blob"])
             and type(entry["bytes"]) is int and 0 < entry["bytes"] <= MAX_BLOB, "pins_entry")
    paths = [entry["path"] for entry in archives]
    for path in paths:
        valid_path(path)
    need(paths == sorted(set(paths)), "pins_archive_order")
    need({x["path"] for x in legacy} == {"data/samrad_latest.json", "data/samrad_latest_manifest.json"},
         "pins_legacy_paths")
    need(sum(e["bytes"] for e in archives) <= MAX_ARCHIVE_BYTES and
         sum(e["bytes"] for e in archives + legacy) <= MAX_PAYLOAD_BYTES, "pins_byte_bound")


def get_verified(entry, reader):
    raw = reader(entry)
    need(isinstance(raw, bytes) and len(raw) == entry["bytes"]
         and git_blob_id(raw) == entry["blob"], "git_blob_identity")
    return raw


# Only these fixed labels may leave the process. Never emit exception text,
# payload values, paths, dates, per-archive results or unknown reason strings.
_RECEIPT_REJECTIONS = {
    "source/schema/status not qualified": "receipt_source_schema_status",
    "scope or observation identity mismatch": "receipt_scope_identity",
    "scope mismatch": "receipt_scope_identity",
    "not qualified configured-scope observation": "receipt_completeness_claim",
    "missing or foreign layer": "receipt_layer_shape",
    "invalid layer": "receipt_layer_shape",
    "partial layer": "receipt_layer_status",
    "layer counts mismatch": "receipt_layer_counts",
    "unreconciled layer counts": "receipt_layer_counts",
    "nonempty layer with no pages": "receipt_layer_counts",
    "feature count or geometry mismatch": "receipt_feature_geometry",
}
_COMPLETENESS_REJECTIONS = {
    "snapshot_type": "completeness_shape", "source": "completeness_source_status",
    "status": "completeness_source_status", "checked_at": "completeness_time_scope",
    "scope_hash": "completeness_time_scope", "layers": "completeness_shape",
    "counts": "completeness_shape",
}
for _layer in LAYERS:
    for _suffix, _group in {
        "shape": "completeness_shape", "status": "completeness_source_status",
        "features": "completeness_feature_shape", "feature_type": "completeness_feature_shape",
        "feature_count": "completeness_feature_count",
        "reconciliation": "completeness_reconciliation",
        "zero_pages": "completeness_reconciliation", "geometry": "completeness_geometry",
    }.items():
        _COMPLETENESS_REJECTIONS[f"{_layer}:{_suffix}"] = _group
    for _key in COUNTS:
        _COMPLETENESS_REJECTIONS[f"{_layer}:counter:{_key}"] = "completeness_counter"


def archive_rejection_groups(stage, payload, exc):
    """Classify a rejection, never turn an incompatible observation into PASS.

    The diagnostic is best-effort only; unknown/failed classification stays
    explicitly unknown and does not change the original gate or reader.
    """
    if stage != "strict_payload":
        return {stage} if stage in ("json_decode", "utc_or_filename") else {"unknown"}
    try:
        problems = assess(payload)
        if problems:
            return {_COMPLETENESS_REJECTIONS.get(code, "unknown") for code in problems}
        return {_RECEIPT_REJECTIONS.get(str(exc), "unknown")}
    except Exception:
        return {"unknown"}


def aggregate_audit(pins, reader):
    """Pure strict orchestration with an injected exact-blob reader."""
    return _aggregate_audit(pins, reader)


def _aggregate_audit(pins, reader, *, observe_profile=None):
    """Internal shared traversal; observer cannot select or replace the strict gate.

    Observer is only for a separately pinned diagnostic, after object identity,
    bounded decompression and the existing strict verdict. Never a fallback.
    """
    report = {"status": "HOLD", "archive_expected": 0, "archive_read": 0,
              "archive_compatible": 0, "archive_incompatible": 0,
              "payload_bytes_read": 0, "expanded_archive_bytes": 0,
              "legacy_pair": "NOT_CHECKED", "reason_counts": {},
              "archive_rejection_group_counts": {},
              "publication_authorized": False, "source_total_reconciled": False}
    reasons = Counter()
    rejection_groups = Counter()
    try:
        validate_pins(pins)
        report["archive_expected"] = len(pins["archives"])
        tip_payload = None
        for entry in pins["archives"]:
            raw = get_verified(entry, reader)
            report["archive_read"] += 1
            report["payload_bytes_read"] += len(raw)
            remaining = MAX_EXPANDED - report["expanded_archive_bytes"]
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                    expanded = stream.read(remaining + 1)
            except (OSError, EOFError) as exc:
                raise Hold("archive_gzip") from exc
            need(len(expanded) <= remaining, "expanded_bound")
            report["expanded_archive_bytes"] += len(expanded)
            payload = None
            stage = "json_decode"
            try:
                payload = decode(expanded)
                stage = "utc_or_filename"
                checked = payload.get("checked_at")
                need(entry["path"] == PREFIX + timestamp_name(checked), "archive_time")
                stage = "strict_payload"
                validate_complete_payload(payload, checked, pins["scope_hash"])
            except (ValueError, KeyError, TypeError, OverflowError) as exc:
                report["archive_incompatible"] += 1
                reasons["strict_payload_or_time"] += 1
                groups = archive_rejection_groups(stage, payload, exc)
                rejection_groups.update(groups)
                if observe_profile is not None:
                    observe_profile(entry, payload, False, groups)
                continue
            report["archive_compatible"] += 1
            if observe_profile is not None:
                observe_profile(entry, payload, True, set())
            if entry is pins["archives"][-1]:
                need(sha(raw) == pins["seed_tip_sha256"], "seed_tip_digest")
                tip_payload = payload
        if tip_payload is None:
            raise Hold("seed_tip_incompatible")
        legacy = {}
        for entry in pins["legacy"]:
            raw = get_verified(entry, reader)
            report["payload_bytes_read"] += len(raw)
            legacy[entry["path"]] = raw
        try:
            manifest = decode(legacy["data/samrad_latest_manifest.json"])
            tip = pins["archives"][-1]
            need(manifest.get("snapshot") == {"path": tip["path"], "bytes": tip["bytes"],
                                             "sha256": pins["seed_tip_sha256"]}, "legacy_manifest_identity")
            validate_payload(manifest, tip_payload, {"checked_at": tip_payload["checked_at"],
                                                    "scope_hash": pins["scope_hash"]})
            expected = (json.dumps(tip_payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
            need(expected == legacy["data/samrad_latest.json"], "legacy_latest_identity")
            report["legacy_pair"] = "MATCH"
        except (ValueError, KeyError, TypeError, OverflowError):
            report["legacy_pair"] = "HOLD"
            reasons["legacy_pair_mismatch"] += 1
        if not reasons and report["archive_compatible"] == report["archive_expected"]:
            report["status"] = "PASS_COMPATIBILITY_ONLY"
    except Hold as exc:
        reasons[str(exc)] += 1
    except Exception:
        # Never output exception details, paths, response bodies, ids or secrets.
        reasons["audit_input_or_transport_failure"] += 1
    report["reason_counts"] = dict(sorted(reasons.items()))
    report["archive_rejection_group_counts"] = dict(sorted(rejection_groups.items()))
    return report


def github_reader(token):
    """Only allowlisted exact GitHub repository blob paths, no retry/redirect."""
    need(isinstance(token, str) and bool(token), "missing_read_only_token")
    def read(entry):
        need(isinstance(entry, dict) and isinstance(entry.get("blob"), str)
             and OID.fullmatch(entry["blob"]) and type(entry.get("bytes")) is int
             and 0 < entry["bytes"] <= MAX_BLOB, "github_blob_pin")
        conn = http.client.HTTPSConnection("api.github.com", timeout=8, context=ssl.create_default_context())
        try:
            conn.request("GET", "/repos/" + REPOSITORY + "/git/blobs/" + entry["blob"], headers={
                "Accept": "application/vnd.github+json", "Accept-Encoding": "identity",
                "Authorization": "Bearer " + token, "User-Agent": "Skogssikt-S3d-audit/1.0",
                "Connection": "close"})
            response = conn.getresponse()
            need(response.status == 200, "github_blob_http_hold")
            # Base64/JSON envelope bound, not a network transfer guarantee.
            limit = 2 * entry["bytes"] + 8192
            body = response.read(limit + 1)
            need(len(body) <= limit, "github_response_bound")
            value = decode(body)
            need(value.get("sha") == entry["blob"] and value.get("encoding") == "base64"
                 and type(value.get("size")) is int and value["size"] == entry["bytes"]
                 and isinstance(value.get("content"), str), "github_blob_envelope")
            return base64.b64decode(value["content"].replace("\n", ""), validate=True)
        finally:
            conn.close()
    return read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pins", type=Path, required=True)
    parser.add_argument("--confirm-pins-sha256", required=True)
    args = parser.parse_args()
    try:
        raw = args.pins.read_bytes()
        need(len(raw) <= 64 * 1024 and sha(raw) == args.confirm_pins_sha256, "approval_pin_mismatch")
        pins = decode(raw)
        validate_pins(pins)
        report = aggregate_audit(pins, github_reader(os.environ.get("GITHUB_TOKEN")))
    except Exception:
        report = {"status": "HOLD", "reason_counts": {"approval_or_setup_failure": 1},
                  "publication_authorized": False}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS_COMPATIBILITY_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
