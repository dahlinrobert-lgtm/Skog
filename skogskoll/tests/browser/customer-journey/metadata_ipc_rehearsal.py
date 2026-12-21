"""Integrate the fixed artificial worker with the inert sequential collector.

No real connection, TLS context, provider, executable or CLI. Positive
fixture evidence cannot authorize actual acquisition or execution.
"""
import base64
import binascii
import hashlib
import json
import secrets
import time

from metadata_supervisor_rehearsal import IPC_MAX_OUTPUT, IPC_MODES, rehearse_ipc
from metadata_transport_candidate import collect, request_parts
from review_runtime_metadata import Hold, need, unique_object

MAX_FIXTURE_MS = 1000
SESSION_MS = 3000


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def request_binding(request, stage, nonce):
    request_parts(request)
    return hashlib.sha256(canonical(dict(schema="fixture-request-1", stage=stage, nonce=nonce,
        method="GET", url=request.url, media_types=request.media_types,
        expected_bytes=request.expected_bytes, remaining_bytes=request.remaining_bytes,
        timeout_ns=request.timeout_ns))).hexdigest()


def decode_frame(frame, request, stage, binding):
    need(type(frame) is bytes and 4 < len(frame) <= IPC_MAX_OUTPUT, "ipc_frame_bound")
    need(int.from_bytes(frame[:4], "big") == len(frame)-4, "ipc_frame_length")
    try:
        row = json.loads(frame[4:].decode("ascii"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError):
        raise Hold("ipc_json") from None
    need(type(row) is dict and set(row) == {"schema", "stage", "binding", "status",
        "media_type", "content_digest", "body_b64", "body_sha256"}, "ipc_fields")
    need(row["schema"] == "fixture-ipc-1" and type(row["stage"]) is int
         and row["stage"] == stage and row["binding"] == binding, "ipc_binding")
    need(canonical(row) == frame[4:], "ipc_noncanonical")
    need(type(row["body_b64"]) is str and type(row["body_sha256"]) is str, "ipc_body_type")
    try:
        body = base64.b64decode(row["body_b64"], validate=True)
    except (ValueError, binascii.Error):
        raise Hold("ipc_body_encoding") from None
    need(base64.b64encode(body).decode("ascii") == row["body_b64"]
         and hashlib.sha256(body).hexdigest() == row["body_sha256"], "ipc_body_digest")
    need(0 < len(body) <= request.remaining_bytes and
         (request.expected_bytes is None or request.expected_bytes == len(body)), "ipc_body_bound")
    return dict(status=row["status"], media_type=row["media_type"],
                content_digest=row["content_digest"], body=body)


def rehearse_session(failure_stage=None, mode="ok"):
    result = dict(schema="skogssikt-v1-metadata-ipc-fixture-1", status="hold",
                  fixture_status="unverified", reason="invalid_scope",
                  exchanges=0, children=[], reviewed_responses=0,
                  hard_deadline_verified=False, network_bytes_verified=False,
                  transport_verified=False, provenance_verified=False,
                  acquisition_authorized=False, execution_authorized=False)
    if type(mode) is not str or mode not in IPC_MODES:
        return result
    if mode == "ok":
        if failure_stage is not None:
            return result
    elif type(failure_stage) is not int or failure_stage not in range(3):
        return result
    origin = time.monotonic_ns()
    nonce = secrets.token_hex(16)
    evidence = result["children"]

    def exchange(request):
        stage = len(evidence)
        remaining_ms = (SESSION_MS * 1_000_000 - (time.monotonic_ns() - origin)) // 1_000_000
        timeout = min(MAX_FIXTURE_MS, remaining_ms, request.timeout_ns // 1_000_000)
        need(timeout >= 1, "fixture_session_deadline")
        binding = request_binding(request, stage, nonce)
        report, frame = rehearse_ipc(stage, binding, mode if stage == failure_stage else "ok", timeout)
        witness = {k: report[k] for k in ("reason", "child_started", "child_reaped",
                    "kill_requested", "stdout_bytes_read", "stderr_bytes_read", "exit_zero")}
        witness.update(stage=stage, frame_verified=False)
        evidence.append(witness)
        need(report["fixture_status"] == "passed" and report["child_reaped"]
             and report["exit_zero"] and report["stderr_bytes_read"] == 0, "ipc_child_failed")
        need(time.monotonic_ns()-origin <= SESSION_MS * 1_000_000, "fixture_session_deadline")
        try:
            reply = decode_frame(frame, request, stage, binding)
        except Hold as exc:
            witness["reason"] = str(exc)
            raise
        witness["frame_verified"] = True
        return reply

    review = collect(exchange, time.monotonic_ns)
    result.update(exchanges=review["exchange_calls"], reviewed_responses=review["reviewed_responses"],
                  reason=review["reason"])
    if (review["metadata_status"] == "consistent" and len(evidence) == 3
            and all(row["frame_verified"] and row["child_reaped"] for row in evidence)
            and time.monotonic_ns()-origin <= SESSION_MS*1_000_000):
        result.update(fixture_status="passed", reason="fixture_session_pass")
    return result
