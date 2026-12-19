"""One-shot offline direct-child supervision of an actual synthetic durable CAS.

Only freshly created fixture directories, publicly known synthetic keys and
fixed fault cases. No network, runtime integration, retry or release authority.
A reaped direct child is not proof of remote quiescence. Evidence is volatile
and diagnostic even when both durable journals contain an accepted receipt.
"""
from contextlib import ExitStack
from dataclasses import dataclass
import multiprocessing as mp
import os
from pathlib import Path
import signal
import sys
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_reader_head_anchor import HeadAnchor, provision_anchor, witness_genesis
from scripts.lantmateriet_pinned_worker_supervisor import _reap, _block
from scripts.lantmateriet_durable_remote_anchor import (
    DurableAnchorClient, DurableSyntheticAnchorService, provision_remote_journal,
)
from scripts.lantmateriet_remote_head_anchor import (
    MAX_FRAME, MAX_WINDOW, REQUEST, RESPONSE, _frame, _open, _own, _pub,
)

# Public fixture keys only; they convey no real-world authority.
_CLIENT = Ed25519PrivateKey.from_private_bytes(b"\x51"*32)
_SERVICE = Ed25519PrivateKey.from_private_bytes(b"\x52"*32)
_SUPERVISOR = Ed25519PrivateKey.from_private_bytes(b"\x53"*32)
EVIDENCE = b"skog/synthetic-remote-anchor/direct-child/v1\x00"
_NOW = 1797638400
_CASES = frozenset({"ok", "client-before", "service-before", "service-after",
                    "client-after", "after-result", "ignore-term", "crash-result",
                    "partial-result", "wrong-result", "missing-result"})
_PHASES = ("STARTING", "PROVISION", "CLIENT_REQUEST", "SERVICE_REQUEST",
           "ANCHOR_COMMITTED", "SERVICE_RECEIPT", "CLIENT_RECEIPT", "RESULT")


def _fixture(nonce):
    binding = _canonical({"head_anchor_id": _hash(b"anchor"+nonce.encode()),
                          "registry_id": _hash(b"registry"+nonce.encode())})
    scope = _hash(binding)
    cid, sid = _hash(b"client"+nonce.encode()), _hash(b"service"+nonce.encode())
    before = (0, witness_genesis(binding))
    after = (1, _hash(b"target"+nonce.encode()))
    issuer, audience = _hash(_own(_CLIENT)), _hash(_own(_SERVICE))
    raw = _frame({"scope": scope, "issuer": issuer, "audience": audience,
                  "op": "CAS", "nonce": nonce, "issued": _NOW,
                  "expires": _NOW+MAX_WINDOW, "before": list(before),
                  "after": list(after)}, _CLIENT, REQUEST)
    reply = _frame({"scope":scope, "issuer":audience, "audience":issuer,
                    "request_sha256":_hash(raw), "nonce":nonce, "op":"CAS",
                    "result":"APPLIED", "state":list(after), "issued":_NOW},
                   _SERVICE, RESPONSE)
    return binding, scope, cid, sid, before, after, raw, reply


def _worker(root, nonce, case, phase, packet):
    binding, scope, cid, sid, before, after, raw, reply = _fixture(nonce)
    if case == "ignore-term":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    root = Path(root)
    phase.value = 1
    try:
        provision_anchor(root/"anchor.sqlite", binding)
        common = dict(scope=scope, client_key=_own(_CLIENT), server_key=_own(_SERVICE))
        provision_remote_journal(root/"client.sqlite", role="CLIENT", journal_id=cid, **common)
        provision_remote_journal(root/"service.sqlite", role="SERVICE", journal_id=sid, **common)
        with ExitStack() as stack:
            backend = HeadAnchor(root/"anchor.sqlite", binding)
            stack.callback(backend.close)
            service = DurableSyntheticAnchorService(
                backend, journal_path=root/"service.sqlite", journal_id=sid,
                client_key=_own(_CLIENT), server_key=_SERVICE, clock=lambda:_NOW)
            stack.callback(service.close)
            reserve, finish = service._before_action, service._after_action

            def before_action(request, now):
                reserve(request, now)
                phase.value = 3
                if case in ("service-before", "ignore-term"):
                    _block()

            def after_action(receipt, now):
                phase.value = 4
                if case == "service-after":
                    _block()
                finish(receipt, now)

            service._before_action, service._after_action = before_action, after_action
            returned = []

            def transport(request):
                if request != raw:
                    raise ActivationRejected("unexpected fixture request")
                phase.value = 2
                if case == "client-before":
                    _block()
                response = service.dispatch(request)
                phase.value = 5
                if case == "client-after":
                    _block()
                returned.append(response)
                return response

            client = DurableAnchorClient(
                journal_path=root/"client.sqlite", journal_id=cid, scope=scope,
                client_key=_CLIENT, server_key=_own(_SERVICE), clock=lambda:_NOW,
                nonce=lambda:nonce, transport=transport)
            stack.callback(client.close)
            client.advance(before, after)
            phase.value = 6
            if returned != [reply]:
                raise ActivationRejected("unexpected fixture receipt")
        if case == "missing-result":
            return
        record = reply + bytes(MAX_FRAME-len(reply))
        if case == "partial-result":
            packet[:16] = record[:16]
            return
        if case == "wrong-result":
            record = record[:-1] + b"\x01"
        packet[:] = record
        phase.value = 7
        if case == "crash-result":
            os._exit(76)
        if case == "after-result":
            _block()
    except Exception:
        os._exit(77)


@dataclass(frozen=True)
class Result:
    status: str
    phase: str
    exit_code: int | None
    elapsed_ms: int
    receipt: bytes | None
    evidence: bytes | None
    hold: bool = True


def rehearse(root: Path, nonce: str, case: str, *, deadline_ms: int = 2000) -> Result:
    """Fresh path only: one spawn, parent deadline includes startup/provisioning.

    No blocking receive; inspect bounded shared bytes only after reaping.
    Terminate/kill escalation has separate grace periods. Start, join, signals
    and scheduling are OS operations, not hard-real-time guarantees.
    """
    if (sys.platform != "linux" or not _hex(nonce, 32) or type(case) is not str
            or case not in _CASES or type(deadline_ms) is not int
            or not 100 <= deadline_ms <= 10000):
        raise ValueError("invalid synthetic direct-child fixture")
    root = Path(root)
    root.mkdir(mode=0o700)  # exclusive: no reopen, retry or use of existing stores
    started = time.monotonic_ns()
    deadline = started + deadline_ms*1_000_000
    _, scope, _, _, _, _, raw, expected = _fixture(nonce)
    ctx = mp.get_context("spawn")
    packet, phase = ctx.RawArray("B", MAX_FRAME), ctx.RawValue("B", 0)
    process = ctx.Process(target=_worker, args=(root, nonce, case, phase, packet), daemon=True)
    status, receipt, code, pid = "SUPERVISOR_ERROR", None, None, None
    reaped, timely = False, False
    try:
        if time.monotonic_ns() < deadline:
            process.start()
            process.join(max(0, deadline-time.monotonic_ns())/1e9)
            timely = process.exitcode is not None and time.monotonic_ns() < deadline
            status = "REJECTED" if timely else "DEADLINE"
        else:
            status = "DEADLINE"
    except (OSError, RuntimeError, ValueError):
        status = "SUPERVISOR_ERROR"
    finally:
        pid = process.pid
        if pid is not None:
            try:
                reaped = _reap(process)
            except (OSError, ValueError):
                reaped = False
            if reaped:
                code = process.exitcode
                process.close()
            else:
                status = "CLEANUP_UNCONFIRMED"
        else:
            process.close()
    phase_name = _PHASES[phase.value] if phase.value < len(_PHASES) else "INVALID"
    accepted_at = None
    if reaped and timely and status == "REJECTED" and code == 0 and phase_name == "RESULT":
        if bytes(packet) == expected + bytes(MAX_FRAME-len(expected)):
            # Signature and exact expected request, state, scope, nonce and time
            # are checked by byte equality to the canonical fixture response.
            _open(expected, _pub(_own(_SERVICE)), RESPONSE)
            accepted_at = time.monotonic_ns()
            if accepted_at < deadline:
                status, receipt = "VERIFIED_LOCAL_RECEIPT_KEEP_HOLD", expected
            else:
                status = "DEADLINE"
    elapsed = ((accepted_at if receipt is not None else time.monotonic_ns())-started)//1_000_000
    evidence = None
    if reaped and code is not None:
        body = {"scope":scope, "nonce":nonce, "case":case, "request_sha256":_hash(raw),
                "pid":pid, "exit_code":code, "phase":phase_name, "status":status,
                "deadline_ms":deadline_ms, "elapsed_ms":elapsed,
                "receipt_sha256":None if receipt is None else _hash(receipt),
                "direct_child_reaped":True, "hold":True, "release":False}
        evidence = _canonical({"body":body, "signature":
                               _SUPERVISOR.sign(EVIDENCE+_canonical(body)).hex()})
    return Result(status, phase_name, code, elapsed, receipt, evidence)


def verify_evidence(result: Result, *, nonce: str, case: str, deadline_ms: int):
    """Verify exact fixture evidence binding, not independent OS or remote attestation."""
    if (type(result) is not Result or result.hold is not True or not _hex(nonce,32)
            or type(case) is not str or case not in _CASES or type(deadline_ms) is not int
            or not 100 <= deadline_ms <= 10000 or type(result.elapsed_ms) is not int
            or result.elapsed_ms < 0 or result.phase not in _PHASES):
        raise ActivationRejected("not HOLD fixture result")
    try:
        raw = result.evidence
        if type(raw) is not bytes or not 0 < len(raw) <= 2048:
            raise ActivationRejected("no confirmed cleanup evidence")
        envelope = _json(raw)
        if set(envelope) != {"body","signature"} or raw != _canonical(envelope):
            raise ActivationRejected("noncanonical cleanup evidence")
        b = envelope["body"]
        _SUPERVISOR.public_key().verify(bytes.fromhex(envelope["signature"]),
                                        EVIDENCE+_canonical(b))
        _, scope, _, _, _, _, request, expected = _fixture(nonce)
        verified = result.status == "VERIFIED_LOCAL_RECEIPT_KEEP_HOLD"
        if (type(b["pid"]) is not int or b["pid"] <= 0 or type(result.exit_code) is not int
                or result.status not in {"VERIFIED_LOCAL_RECEIPT_KEEP_HOLD", "DEADLINE",
                                         "REJECTED", "SUPERVISOR_ERROR"}
                or (verified and (result.receipt != expected or result.exit_code != 0
                                   or result.phase != "RESULT" or result.elapsed_ms >= deadline_ms))
                or (not verified and result.receipt is not None)
                or b != {"scope":scope,"nonce":nonce,"case":case,"request_sha256":_hash(request),
                          "pid":b["pid"],"exit_code":result.exit_code,"phase":result.phase,
                          "status":result.status,"deadline_ms":deadline_ms,"elapsed_ms":result.elapsed_ms,
                          "receipt_sha256":_hash(expected) if verified else None,
                          "direct_child_reaped":True,"hold":True,"release":False}):
            raise ActivationRejected("cleanup evidence binding")
        return b
    except Exception as exc:
        raise ActivationRejected("invalid cleanup evidence") from exc
