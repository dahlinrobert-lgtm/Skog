"""Offline integrity envelope for V2 synthetic controls; not an attestation."""
import json
import re
from scripts.sentinel_v2_control import compare, timestamp
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256

def build(get_pages, post_pages, *, known_id, known_acquired_at, run_id, run_attempt,
          commit_sha, frozen_report_sha256, polygon_index, captured_at):
    if any(type(x) is not int or x < 1 for x in (run_id, run_attempt)):
        raise ValueError("invalid run identity")
    if not isinstance(commit_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", commit_sha):
        raise ValueError("invalid commit")
    if frozen_report_sha256 != "4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96":
        raise ValueError("unexpected historical source")
    if type(polygon_index) is not int or not 1 <= polygon_index <= 5:
        raise ValueError("invalid polygon index")
    result = compare(get_pages, post_pages, known_id, known_acquired_at)
    payload = {"schema_version": 2, "status": "offline_contract_only",
               "provenance": {"run_id": run_id, "run_attempt": run_attempt,
                              "commit_sha": commit_sha, "frozen_report_sha256": frozen_report_sha256,
                              "polygon_index": polygon_index, "captured_at": timestamp(captured_at),
                              "known_id": known_id, "known_acquired_at": timestamp(known_acquired_at)},
               "control": result}
    return {"payload": payload, "payload_sha256": canonical_sha256(payload)}

def verify(envelope, expected_sha256):
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "payload_sha256"}:
        raise ValueError("invalid envelope")
    digest = canonical_sha256(envelope["payload"])
    if digest != envelope["payload_sha256"] or digest != expected_sha256:
        raise ValueError("integrity mismatch")
    if envelope["payload"].get("status") != "offline_contract_only":
        raise ValueError("unexpected status")
    return digest

def write_create_only(path, envelope):
    verify(envelope, envelope["payload_sha256"])
    raw = json.dumps(envelope, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(raw)
