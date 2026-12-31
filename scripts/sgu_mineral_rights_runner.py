"""MRR-002b: pinned, explicitly approved metadata-only host entry point."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import types

OWNER = "dahlinrobert-lgtm"
REPO = OWNER + "/Skog"
SOURCE_SHA256 = "88e0883e659339065d7e15f0ea97c374d888d8e611f5bcf4549912fd5390cc41"
FIXED = {
    "MRR_EVENT": "workflow_dispatch", "MRR_REF": "refs/heads/main",
    "MRR_REPO": REPO, "MRR_ACTOR": OWNER, "MRR_TRIGGERING_ACTOR": OWNER,
    "MRR_ATTEMPT": "1", "MRR_CONFIRM": "true",
}
REASONS = frozenset({
    "http_status", "duplicate_json_key", "invalid_json", "unexpected_shape",
    "landing_schema", "collections_schema", "collection_scope_mismatch",
    "conformance_schema", "core_not_declared", "queryables_schema",
    "required_field_type", "required_date_format", "content_type",
    "content_encoding", "content_length", "body_cap", "deadline",
    "body_length_mismatch", "transport_or_json",
})
DATES = (
    ("appl_date", "export_date"),
    ("appl_date", "dec_date", "validfrom", "validto", "export_date"),
    ("validfrom", "validto", "export_date"),
    ("validfrom", "validto", "export_date"),
)


def approved(env):
    sha = env.get("MRR_SHA", "")
    return all(env.get(k) == v for k, v in FIXED.items()) and bool(
        re.fullmatch(r"[a-f0-9]{40}", sha)
    ) and env.get("MRR_APPROVED_SHA") == sha


def read_pinned_source(path):
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != SOURCE_SHA256:
        raise ValueError("source_pin_mismatch")
    # Execute the exact in-memory bytes verified above; no ambient import path.
    module = types.ModuleType("mrr_pinned_source")
    exec(compile(body, "<pinned-mrr-source>", "exec"), module.__dict__)
    return module


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def safe_row(index, raw):
    """Strict allowlist, no upstream strings or unknown values on stdout."""
    if type(raw) is not dict:
        raise ValueError("report_shape")
    result = raw.get("result")
    row = {"request_index": index, "result": result}
    if result == "HOLD":
        reason = raw.get("reason")
        if type(reason) is not str or reason not in REASONS:
            raise ValueError("report_reason")
        row["reason"] = reason
        expected = {"result", "reason"}
        if reason == "http_status":
            status = raw.get("http_status")
            if not integer(status, 100, 599) or status == 200:
                raise ValueError("report_status")
            row["http_status"] = status
            expected.add("http_status")
        if set(raw) != expected:
            raise ValueError("report_keys")
        return row
    if result != "PASS":
        raise ValueError("report_result")
    base = {"result", "http_status", "content_type", "body_bytes"}
    if (type(raw.get("http_status")) is not int or raw["http_status"] != 200
            or raw.get("content_type") not in ("application/json", "application/schema+json")
            or not integer(raw.get("body_bytes"), 1, 512 * 1024 - 1)):
        raise ValueError("report_envelope")
    row.update(http_status=200, content_type=raw["content_type"], body_bytes=raw["body_bytes"])
    if index == 0:
        details = {"landing_links_present": True}
    elif index == 1:
        count = raw.get("collection_count")
        if not integer(count, 4, 524288):
            raise ValueError("report_count")
        details = {"required_collections_present": True, "collection_count": count}
    elif index == 2:
        count = raw.get("conformance_count")
        if not integer(count, 1, 524288):
            raise ValueError("report_count")
        details = {"core_declared": True, "conformance_count": count}
    else:
        details = {"permitid_string": True, "date_fields_verified": list(DATES[index - 3])}
    if set(raw) != base | set(details) or any(
        type(raw.get(k)) is not type(v) or raw[k] != v for k, v in details.items()
    ):
        raise ValueError("report_details")
    row.update(details)
    return row


def execute(env, load_source, emit):
    """No load or requests before approval; stop at first invalid result."""
    if not approved(env):
        emit({"result": "HOLD", "reason": "approval_gate", "source_activation": False})
        return 2
    count = 0
    passed = 0
    try:
        source = load_source()
        if len(source.PATHS) != 7:
            raise ValueError("scope")
        def observed(index, deadline):
            nonlocal count, passed
            if index != count or count >= 7:
                raise ValueError("request_sequence")
            count += 1
            row = safe_row(index, source.fetch(index, deadline))
            emit(row)
            passed += row["result"] == "PASS"
            return {k: v for k, v in row.items() if k != "request_index"}
        summary = source.probe(fetcher=observed)
        ok = summary.get("result") == "PASS" and count == passed == 7
    except Exception:
        emit({"result": "HOLD", "reason": "runner_or_report_gate",
              "attempted_indices": count, "passed": passed, "source_activation": False})
        return 2
    emit({"result": "PASS" if ok else "HOLD", "attempted_indices": count,
          "passed": passed, "source_activation": False})
    return 0 if ok else 2


def main():
    def emit(row):
        print(json.dumps(row, sort_keys=True, separators=(",", ":")), flush=True)
    return execute(os.environ, lambda: read_pinned_source(
        Path(__file__).resolve().with_name("sgu_mineral_rights_metadata.py")), emit)


if __name__ == "__main__":
    sys.exit(main())
