"""POSIX offline supervisor/worker fixture; no authority or real containment.

The parent retains the integrated witness, forks exactly one trusted test
worker, and accepts only an exact bounded ACK plus clean exit and independent
local readback. The child inherits fixture keys/state, so this is not a
security/identity boundary. Monotonic time is only a local IPC timeout.
No retry, no reset, no network, no production data.
"""
from __future__ import annotations

from contextlib import closing
import os
import select
import signal
import sqlite3
import threading
import time

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_integrated_rehearsal as integrated
from scripts import rewetting_pilot_plan_only as base

MAX_ACK_BYTES=4096
MAX_TIMEOUT_MS=5000
REAP_GRACE_SECONDS=1.0


def _fault(phase):
    """Private fixture-only fault seam."""


def _ack_bytes(receipt):
    return base.canonical_json(receipt)


def _child(witness, inputs, write_fd):
    try:
        _fault("before_worker_reserve")
        receipt=witness.reserve(**inputs)
        _fault("before_worker_ack")
        raw=_ack_bytes(receipt)
        approval.require(type(raw) is bytes and 0<len(raw)<=MAX_ACK_BYTES,"invalid_worker_ack_fixture")
        # No pickle, data-dependent commands, or caller-selected process.
        offset=0
        while offset<len(raw):
            count=os.write(write_fd,raw[offset:])
            approval.require(count>0,"worker_ack_write_failed")
            offset+=count
        _fault("after_worker_ack")
        os.close(write_fd)
        os._exit(0)
    except BaseException:
        os._exit(74)


def _poll_exit(pid):
    found,status=os.waitpid(pid,os.WNOHANG)
    return status if found==pid else None


def _kill_and_reap(pid):
    """Bounded best effort for the single direct fixture child.

    No claim about descendants or OS-level containment. If reap is not
    observed in the grace period the parent remains held.
    """
    try:
        if _poll_exit(pid) is not None:
            return True
    except ChildProcessError:
        return False
    try:
        os.kill(pid,signal.SIGKILL)
    except ProcessLookupError:
        pass
    end=time.monotonic()+REAP_GRACE_SECONDS
    while time.monotonic()<end:
        try:
            if _poll_exit(pid) is not None:
                return True
        except ChildProcessError:
            return False
        time.sleep(0.005)
    return False


def _collect(pid, fd, deadline, process_state):
    raw=bytearray()
    eof=False
    os.set_blocking(fd,False)
    while True:
        remaining=deadline-time.monotonic()
        approval.require(remaining>0,"fixture_worker_timeout")
        if process_state["status"] is None:
            process_state["status"]=_poll_exit(pid)
        if eof and process_state["status"] is not None:
            approval.require(os.WIFEXITED(process_state["status"])
                             and os.WEXITSTATUS(process_state["status"])==0,
                             "fixture_worker_exit_not_clean")
            return bytes(raw)
        if eof:
            time.sleep(min(remaining,0.005))
            continue
        ready,_,_=select.select([fd],[],[],min(remaining,0.01))
        if ready:
            try:
                chunk=os.read(fd,MAX_ACK_BYTES+1-len(raw))
            except BlockingIOError:
                continue
            if not chunk:
                eof=True
            else:
                raw.extend(chunk)
                approval.require(len(raw)<=MAX_ACK_BYTES,"fixture_worker_ack_oversized")


def _rows(paths):
    with closing(durable._connect(paths[0])) as journal, closing(durable._connect(paths[1])) as checkpoint:
        journal.execute("BEGIN IMMEDIATE")
        checkpoint.execute("BEGIN IMMEDIATE")
        return integrated._state(journal,checkpoint)


class FixtureSupervisor:
    """Exclusive single-main-thread POSIX fixture; retained parent head.

    Genesis-only. The supplied timeout covers the fork/ACK/exit observation
    window, not preflight/readback SQLite locking, or kill grace. No retry.
    """
    def __init__(self,journal,checkpoint,*,policy,custody_epoch,
                 requester_test_key,approver_test_key,head_test_key):
        self._witness=integrated.IntegratedWitness(
            journal,checkpoint,policy=policy,custody_epoch=custody_epoch,
            requester_test_key=requester_test_key,approver_test_key=approver_test_key,
            head_test_key=head_test_key)
        self._lock=threading.Lock()
        self._attempts=0

    @classmethod
    def _from_fixture_pin(cls,journal,checkpoint,*,expected_head,**kwargs):
        """Private local reattachment after separate fixture-history validation."""
        obj=cls.__new__(cls)
        obj._witness=integrated.IntegratedWitness._from_fixture_pin(
            journal,checkpoint,expected_head=expected_head,**kwargs)
        obj._lock=threading.Lock()
        obj._attempts=0
        return obj

    def snapshot(self):
        with self._lock:
            head,held=self._witness.snapshot()
            return {"head":head,"held":held,"worker_attempts":self._attempts}

    def reserve(self,*,timeout_ms=2000,**inputs):
        approval.require(os.name=="posix" and hasattr(os,"fork")
                         and threading.current_thread() is threading.main_thread()
                         and threading.active_count()==1,"fixture_single_thread_posix_required")
        approval.require(type(timeout_ms) is int and 50<=timeout_ms<=MAX_TIMEOUT_MS,
                         "invalid_fixture_worker_timeout")
        with self._lock:
            witness=self._witness
            prior,held=witness.snapshot()
            approval.require(not held,"fixture_supervisor_held")
            # Validate the exact candidate independently in the parent;
            # worker later repeats the same checks against its inherited copy.
            row=witness._prepare(**inputs)
            try:
                paths=durable._paths(*witness._paths)
                before,observed=_rows(paths)
                approval.require(observed==prior,"fixture_supervisor_head_mismatch")
                approval.require(len(before)<durable.MAX_ROWS,"fixture_supervisor_capacity")
            except (OSError,sqlite3.Error,approval.ProposalRejected,RuntimeError):
                witness.mark_unknown()
                raise approval.ProposalRejected("fixture_supervisor_preflight_hold") from None
            approval.require(not any(any(old[i]==row[i] for i in range(1,7)) for old in before),
                             "fixture_supervisor_duplicate")
            expected_rows=before+[row]
            successor=(row[0],durable._digest(expected_rows))
            expected=witness._result(row,successor,inputs["current_policies"],inputs["revoked"])
            expected_ack=base.canonical_json(expected)
            approval.require(0<len(expected_ack)<=MAX_ACK_BYTES,"fixture_expected_ack_invalid")
            read_fd=write_fd=pid=None
            process_state={"status":None}
            self._attempts+=1
            try:
                deadline=time.monotonic()+timeout_ms/1000
                read_fd,write_fd=os.pipe()
                pid=os.fork()
                if pid==0:
                    try:
                        os.close(read_fd)
                        _child(witness,inputs,write_fd)
                    finally:
                        os._exit(75)
                os.close(write_fd);write_fd=None
                got=_collect(pid,read_fd,deadline,process_state)
                approval.require(got==expected_ack,"fixture_worker_ack_binding_mismatch")
                after,observed=_rows(paths)
                approval.require(after==expected_rows and observed==successor,
                                 "fixture_supervisor_readback_mismatch")
                _fault("before_parent_advance")
                # Only this parent copy survives the worker lifetime.
                with witness._lock:
                    approval.require(witness._head==prior and not witness._held,
                                     "fixture_supervisor_prior_changed")
                    witness._head=successor
                    if expected["status"]=="synthetic_consumed_then_held":
                        witness._held=True
                _fault("after_parent_advance")
            except BaseException as exc:
                witness.mark_unknown()
                if isinstance(exc,(KeyboardInterrupt,SystemExit)):
                    raise
                raise approval.ProposalRejected("fixture_supervisor_outcome_hold") from None
            finally:
                for fd in (read_fd,write_fd):
                    if fd is not None:
                        try:
                            os.close(fd)
                        except OSError:
                            pass
                if pid is not None and pid>0 and process_state["status"] is None:
                    # No attempt to dispatch a replacement, even if killed
                    # before the journal committed or ACK was partly received.
                    try:
                        _kill_and_reap(pid)
                    except OSError:
                        witness.mark_unknown()
            return _reported_receipt(expected,witness.snapshot()[1])


def _reported_receipt(expected,held):
    """Deterministic shape of a locally confirmed worker response."""
    return {**expected,"schema":"pm027-synthetic-supervisor-rehearsal-v1",
            "worker_ack_fixture_matched":True,"worker_exit_clean_observed":True,
            "parent_readback_fixture_matched":True,"supervisor_held":held,
            "independent_process_custody_verified":False}
