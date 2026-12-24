"""Finite two-client local IPC rehearsal, not a model/provider or service.

Only the preexisting public synthetic view and closed receipt corpus are used.
The supervisor supplies trusted fixture contexts; pipe possession is not auth.
"""
from dataclasses import asdict, dataclass
import json
import multiprocessing
import os
from pathlib import Path
import time

from project_manager_ai_message_broker_custody import (
    CustodyError, CustodyFixture, FILENAME, JournalHead, RECEIPTS, Stop, Submit,
    _pin, canonical, digest, require,
)
from project_manager_ai_message_broker_fixture import (
    ActorContext, Grant, OWNER, OwnerConsent, SOURCE, VIEW_SHA, grant_sha256,
)
from project_manager_ai_message_broker_witness import WitnessFixture

PILOT = "PM-036-PCP-LOCAL-EXCHANGE-001"
RUN_ID = "mock-local-exchange-001"
MAX_FRAME = 2048
MAX_CHILDREN = 2
CHILD_SECONDS = 3.0
TOTAL_SECONDS = 8.0
CLEANUP_SECONDS = 2.0
GRANTS = (
    Grant("mock-grant-main", "mock-actor-main", "main_ai", SOURCE, VIEW_SHA,
          100, 400, ("read", "receipt")),
    Grant("mock-grant-reserve", "mock-actor-reserve", "reserve_ai", SOURCE, VIEW_SHA,
          100, 400, ("read", "receipt")),
)
ACTORS = tuple(ActorContext(g.grant_id, g.actor_id, g.slot) for g in GRANTS)
CONSENTS = tuple(OwnerConsent(OWNER, grant_sha256(g), True) for g in GRANTS)
CASES = ("match", "unknown", "reject", "malformed_receipt", "wrong_binding",
         "wrong_slot", "oversize", "extra_frame", "bad_json", "out_of_corpus",
         "exit", "crash", "stall")


@dataclass(frozen=True)
class ReceiptObservation:
    slot: str
    classification: str
    journal_head: JournalHead


@dataclass(frozen=True)
class RunReport:
    reason: str
    launched: int
    send_attempts: int
    accepted_replies: int
    workers_exited: bool
    observations: tuple
    last_confirmed_head: JournalHead | None
    stopped: bool = False
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False
    # Fixed diagnostic labels only, not a new disposition or a recovered head.
    record_failure_stage: str | None = None
    record_commit_observation: str | None = None


class _RecordHold(CustodyError):
    def __init__(self, stage, commit_observation):
        super().__init__("record_hold")
        self.stage = stage
        self.commit_observation = commit_observation


@dataclass(frozen=True)
class _Exchange:
    reason: str
    launched: int
    sent: int
    exited: bool
    receipt: bytes | None = None


def _frame(obj):
    raw = canonical(obj)
    require(0 < len(raw) <= MAX_FRAME, "frame_bound")
    return raw


def _decode(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_FRAME, "frame_bound")
    try:
        obj = json.loads(raw)
        require(type(obj) is dict and canonical(obj) == raw, "frame_canonical")
        return obj
    except (ValueError, TypeError, RecursionError) as error:
        raise CustodyError("frame_decode") from error


def _offer(index, head, view):
    require(type(index) is int and 0 <= index < MAX_CHILDREN, "slot_scope")
    _pin(head)
    require(type(view) is str and digest(view.encode("utf-8")) == VIEW_SHA, "view_pin")
    return _frame({"pilot": PILOT, "run_id": RUN_ID, "kind": "read_offer",
                   "actor": asdict(ACTORS[index]), "prior": asdict(head),
                   "request_id": f"mock-local-request-{index+1}",
                   "view_sha256": VIEW_SHA, "view": view})


def _text_receipt(view):
    """Extract four metadata fields from delivered text, not from a model."""
    require(type(view) is str and digest(view.encode("utf-8")) == VIEW_SHA, "view_pin")
    fields = {}
    for line in view.splitlines():
        key, sep, value = line.partition(": ")
        if sep and key in ("work_id", "message_id", "display_id", "challenge"):
            require(key not in fields and bool(value), "view_metadata")
            fields[key] = value
    require(set(fields) == {"work_id", "message_id", "display_id", "challenge"}, "view_metadata")
    raw = canonical({**fields, "status": "UTKAST", "reception_mode": "text_only_or_summary"})
    require(raw == RECEIPTS[0], "receipt_corpus")
    return raw


def _reply(index, offer, receipt):
    return {"pilot": PILOT, "run_id": RUN_ID, "kind": "explicit_receipt",
            "slot": ACTORS[index].slot, "offer_sha256": digest(offer),
            "receipt_hex": receipt.hex()}


def _verify_reply(index, offer, wire):
    obj = _decode(wire)
    try:
        encoded = obj["receipt_hex"]
        require(type(encoded) is str and len(encoded) <= MAX_FRAME, "receipt_encoding")
        receipt = bytes.fromhex(encoded)
        require(receipt in RECEIPTS and _frame(_reply(index, offer, receipt)) == wire,
                "reply_scope_or_corpus")
        return receipt
    except (KeyError, ValueError, TypeError) as error:
        raise CustodyError("reply_invalid") from error


def _worker(index, head, case, rx, tx):
    """Fixed spawned child, one anonymous byte request and explicit reply."""
    with rx, tx:
        raw = rx.recv_bytes(MAX_FRAME)
        obj = _decode(raw)
        require(raw == _offer(index, head, obj.get("view")), "offer_binding")
        # No model call: literal parser on the actual received pinned text.
        receipt = _text_receipt(obj["view"])
        if case == "exit":
            return
        if case == "crash":
            raise SystemExit(7)
        if case == "stall":
            time.sleep(TOTAL_SECONDS + CLEANUP_SECONDS)
            return
        if case in ("unknown", "reject", "malformed_receipt"):
            receipt = RECEIPTS[{"unknown": 1, "reject": 2, "malformed_receipt": 3}[case]]
        reply = _reply(index, raw, receipt)
        if case == "wrong_binding":
            reply["offer_sha256"] = "0"*64
        elif case == "wrong_slot":
            reply["slot"] = ACTORS[1-index].slot
        elif case == "out_of_corpus":
            reply["receipt_hex"] = b"not-in-fixture".hex()
        if case == "oversize":
            tx.send_bytes(b"x"*(MAX_FRAME+1))
        elif case == "bad_json":
            tx.send_bytes(b'{"synthetic-malformed":')
        else:
            wire = _frame(reply)
            tx.send_bytes(wire)
            if case == "extra_frame":
                tx.send_bytes(wire)


def _exchange(index, head, offer, case, deadline):
    """Fixed worker; join before reading, so no partial-frame wait after exit.

    Small frames fit ordinary POSIX pipe buffers in this tested environment;
    not a portable hard send/start/OS deadline or hostile-worker sandbox.
    """
    if time.monotonic() >= deadline:
        return _Exchange("deadline_before_start", 0, 0, True)
    child_deadline = min(deadline, time.monotonic() + CHILD_SECONDS)
    pipes = []
    process = None
    start_attempted = False
    cleanup_failed = False
    launched = sent = 0
    exited = True
    reason, receipt = "transport_setup_hold", None

    def close_pipe(pipe):
        # Remove successfully closed endpoints from the remaining ownership
        # list; on failure the final cleanup still visits every other endpoint.
        pipe.close()
        pipes.remove(pipe)

    try:
        # Acquire inside the guarded region, recording each complete pair
        # before creating the next resource.
        ctx = multiprocessing.get_context("spawn")
        request_rx, request_tx = ctx.Pipe(duplex=False)
        pipes.extend((request_rx, request_tx))
        reply_rx, reply_tx = ctx.Pipe(duplex=False)
        pipes.extend((reply_rx, reply_tx))
        process = ctx.Process(target=_worker, args=(index, head, case, request_rx, reply_tx))
        reason = "transport_hold"
        start_attempted = True
        process.start()
        launched = 1
        exited = False
        close_pipe(request_rx)
        close_pipe(reply_tx)
        require(time.monotonic() < child_deadline, "deadline_before_send")
        sent = 1
        request_tx.send_bytes(offer)
        close_pipe(request_tx)
        process.join(max(0.0, child_deadline-time.monotonic()))
        if process.is_alive():
            reason = "worker_timeout"
        elif process.exitcode != 0:
            reason = "worker_abnormal_exit"
        elif time.monotonic() >= child_deadline:
            reason = "deadline_after_worker"
        else:
            exited = True
            try:
                wire = reply_rx.recv_bytes(MAX_FRAME)
                # Child is dead and parent closed the only other send end;
                # a second frame is a protocol failure, EOF is required.
                try:
                    reply_rx.recv_bytes(MAX_FRAME)
                except EOFError:
                    receipt = _verify_reply(index, offer, wire)
                    reason = "reply_accepted"
                else:
                    reason = "extra_reply"
            except (EOFError, OSError, CustodyError):
                reason = "reply_invalid_or_missing"
    except (OSError, ValueError, RuntimeError):
        reason = "transport_setup_hold" if process is None else "transport_hold"
    finally:
        # A failed endpoint close must not skip the remaining handles or
        # independently bounded worker observation.
        for pipe in reversed(pipes):
            try:
                pipe.close()
            except (OSError, ValueError, RuntimeError):
                cleanup_failed = True
        if process is not None:
            pid_observed = False
            pid = None
            try:
                pid = process.pid
                pid_observed = True
                if pid is not None:
                    if process.is_alive():
                        # Exactly one kill attempt; wait for observation even
                        # if the signal failed. No retry or invented exit.
                        try:
                            process.kill()
                        except (OSError, ValueError, RuntimeError):
                            cleanup_failed = True
                        try:
                            process.join(CLEANUP_SECONDS)
                        except (OSError, ValueError, RuntimeError):
                            cleanup_failed = True
                    exited = not process.is_alive()
                else:
                    # If start raised without exposing a PID, the attempt
                    # has ambiguous custody: do not claim worker exit.
                    exited = not start_attempted
            except (OSError, ValueError, RuntimeError):
                cleanup_failed = True
                exited = False
            # Close the process object only after observed exit or when it
            # exposes no PID. This does not resolve an ambiguous start.
            if exited or (pid_observed and pid is None):
                try:
                    process.close()
                except (OSError, ValueError, RuntimeError):
                    cleanup_failed = True
        if not exited:
            reason, receipt = "worker_exit_unresolved", None
        elif cleanup_failed:
            reason, receipt = "transport_cleanup_hold", None
        if time.monotonic() >= child_deadline and receipt is not None:
            reason, receipt = "deadline_after_worker", None
    return _Exchange(reason, launched, sent, exited, receipt)


def _record(root, broker, head, name, command, deadline):
    # Distinguish the last stage reached without adopting a new head after
    # an uncertain commit or observation. The labels are diagnostic only.
    stage, commit_observation = "intent_prepare", "append_not_attempted"
    try:
        require(time.monotonic() < deadline, "deadline_before_intent")
        directory = root / name
        directory.mkdir()
        witness = WitnessFixture(directory, broker)
        intent = witness.plan(name, head, command)
        stage = "intent_retain"
        witness.retain(intent, command)
        stage = "before_append"
        require(time.monotonic() < deadline, "deadline_before_append")
        stage, commit_observation = "append", "append_outcome_unknown"
        result = witness.commit_once(intent, command)
        stage, commit_observation = "observation_readback", "append_returned"
        observed = witness.observe(intent)
        require(result.head == intent.candidate and observed.reason == "candidate_visible",
                "append_observation_hold")
        stage = "observation_retain"
        witness.retain_observation(intent, observed)
        stage = "observation_verify"
        witness.verify_observation(intent, observed)
        return result
    except (CustodyError, OSError, ValueError) as error:
        raise _RecordHold(stage, commit_observation) from error


def rehearse(directory, raw, view, cases=("match", "match"), stop_before=None):
    """Two sequential fixed clients, up to two reads and one receipt per slot.

    Stop is an injected owner fixture action at a slot boundary, not a remote
    kill or actual policy. Failure halts without retry or inferred recovery.
    """
    require(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "posix_rehearsal_only")
    require(type(cases) is tuple and len(cases) == MAX_CHILDREN
            and all(type(c) is str and c in CASES for c in cases), "scenario_scope")
    require(stop_before is None or (type(stop_before) is int and 0 <= stop_before <= MAX_CHILDREN),
            "stop_scope")
    root = Path(directory).absolute()
    require(root.is_dir() and not root.is_symlink() and not any(root.iterdir()),
            "fresh_disposable_directory_required")
    deadline = time.monotonic() + TOTAL_SECONDS
    launched = sent = accepted = 0
    exited = True
    observations = []
    head = None

    def report(reason, stopped=False, record_failure=None):
        return RunReport(reason, launched, sent, accepted, exited,
                         tuple(observations), head, stopped,
                         record_failure_stage=record_failure.stage if record_failure else None,
                         record_commit_observation=record_failure.commit_observation if record_failure else None)

    try:
        (root / "broker").mkdir()
        broker = CustodyFixture(root / "broker" / FILENAME, raw, view, GRANTS, CONSENTS)
        head = broker.initialize(broker.genesis).head
        for index in range(MAX_CHILDREN + 1):
            now = 101 + index
            if time.monotonic() >= deadline:
                return report("local_deadline_hold")
            if stop_before == index:
                s = _record(root, broker, head, "mock-stop", Stop(OWNER, broker.genesis.sha256, now), deadline)
                head = s.head
                require(s.stopped and broker.read(head, ACTORS[0], now).content is None,
                        "stop_not_observed")
                return report("synthetic_owner_stop", True)
            if index == MAX_CHILDREN:
                return report("two_advisory_receipts")
            observed_read = broker.read(head, ACTORS[index], now)
            require(observed_read.reason == "synthetic_read_only" and observed_read.content == view,
                    "broker_read_hold")
            offer = _offer(index, head, observed_read.content)
            reply = _exchange(index, head, offer, cases[index], deadline)
            launched += reply.launched
            sent += reply.sent
            exited = exited and reply.exited
            if reply.receipt is None or not exited:
                return report(reply.reason)
            accepted += 1
            if time.monotonic() >= deadline:
                return report("local_deadline_hold")
            c = Submit(ACTORS[index], now, f"mock-local-request-{index+1}", reply.receipt)
            s = _record(root, broker, head, f"mock-local-intent-{index+1}", c, deadline)
            require(s.reasons[-1] == "synthetic_receipt_observed" and s.broker.events
                    and s.broker.events[-1].grant_id == ACTORS[index].grant_id,
                    "receipt_observation_hold")
            head = s.head
            classification = s.broker.events[-1].classification
            observations.append(ReceiptObservation(ACTORS[index].slot, classification, head))
            if classification != "TEXT_MATCH_ONLY":
                return report("advisory_receipt_hold")
    except _RecordHold as error:
        return report("storage_or_contract_hold", record_failure=error)
    except (CustodyError, OSError, ValueError):
        return report("storage_or_contract_hold")
    return report("unexpected_hold")
