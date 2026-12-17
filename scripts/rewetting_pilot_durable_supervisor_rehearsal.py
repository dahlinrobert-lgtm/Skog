"""Third local fixture domain for durable supervisor intent/confirmation.

No real independent custody: all three files and policy/test keys are locally
replaceable. Never auto-bootstrap, clear an outstanding intent, or retry a
worker. Confirmed local histories can be reattached only to exact readback.
No production recovery, epoch transition, network or actual authority.
"""
from __future__ import annotations

from contextlib import closing
from itertools import combinations
import os
import sqlite3
import threading
from typing import NamedTuple

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_identity_rehearsal as identity
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
from scripts import rewetting_pilot_plan_only as base

SQL="""CREATE TABLE supervisor_fixture_events(
    seq INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    custody_epoch INTEGER NOT NULL,
    policy_epoch INTEGER NOT NULL,
    policy_sha256 TEXT NOT NULL,
    prior_generation INTEGER NOT NULL,
    prior_sha256 TEXT NOT NULL,
    next_generation INTEGER NOT NULL,
    next_sha256 TEXT NOT NULL,
    request_sha256 TEXT NOT NULL,
    approval_id TEXT NOT NULL,
    row_sha256 TEXT NOT NULL,
    ack_sha256 TEXT NOT NULL,
    expected_result TEXT NOT NULL,
    previous_event_sha256 TEXT NOT NULL,
    event_sha256 TEXT NOT NULL
)"""
MAX_EVENTS=2*durable.MAX_ROWS+1
GENESIS=(0,durable._digest([]))


class Event(NamedTuple):
    seq: int
    kind: str
    custody_epoch: int
    policy_epoch: int
    policy_sha256: str
    prior_generation: int
    prior_sha256: str
    next_generation: int
    next_sha256: str
    request_sha256: str
    approval_id: str
    row_sha256: str
    ack_sha256: str
    expected_result: str
    previous_event_sha256: str


def _digest(obj):
    return base.sha256(base.canonical_json(obj))


def _event_digest(event):
    return _digest(list(event))


def _paths(journal,checkpoint,state):
    paths=(*durable._paths(journal,checkpoint),durable._paths(journal,state)[1])
    for a,b in combinations(paths,2):
        durable._paths(a,b)
    return paths


def _policy_fields(policy,custody_epoch):
    approval.require(type(policy) is identity.Policy
                     and type(custody_epoch) is int and 0<custody_epoch<=approval.MAX_EPOCH,
                     "invalid_durable_supervisor_policy")
    return custody_epoch,policy.epoch,identity._policy_digest(policy)


def _read(db, fields):
    durable._schema(db,"supervisor_fixture_events",SQL)
    raw=db.execute("SELECT * FROM supervisor_fixture_events ORDER BY seq LIMIT ?",(MAX_EVENTS+1,)).fetchall()
    approval.require(1<=len(raw)<=MAX_EVENTS,"durable_supervisor_history_capacity")
    events=[Event(*r[:-1]) for r in raw]
    approval.require(all(r[-1]==_event_digest(e) for r,e in zip(raw,events,strict=True)),
                     "durable_supervisor_event_digest_mismatch")
    return _validate_history(events,fields)


def _validate_history(events,fields):
    """Pure bounded event validation shared by the separate anchor fixture."""
    approval.require(type(events) is list and 1<=len(events)<=MAX_EVENTS
                     and all(type(e) is Event for e in events),"invalid_fixture_event_history")
    expected_genesis=Event(1,"genesis",*fields,*GENESIS,*GENESIS,"","","","","","0"*64)
    approval.require(events[0]==expected_genesis and type(events[0].seq) is int,
                     "durable_supervisor_genesis_mismatch")
    head=GENESIS
    pending=None
    terminal=False
    confirmed=[]
    previous=events[0]
    for event in events[1:]:
        approval.require(type(event.seq) is int and event.seq==previous.seq+1
                         and event.previous_event_sha256==_event_digest(previous)
                         and event[2:5]==fields and not terminal
                         and type(event.prior_generation) is int and type(event.next_generation) is int
                         and (event.prior_generation,event.prior_sha256)==head
                         and event.next_generation==head[0]+1<=durable.MAX_ROWS
                         and approval._hex(event.next_sha256,64) and event.next_sha256!=head[1]
                         and approval._hex(event.request_sha256,64)
                         and approval._hex(event.approval_id,32)
                         and approval._hex(event.row_sha256,64)
                         and approval._hex(event.ack_sha256,64)
                         and event.expected_result in ("confirmed","confirmed_hold"),
                         "durable_supervisor_invalid_history")
        if pending is None:
            approval.require(event.kind=="intent","durable_supervisor_intent_required")
            pending=event
        else:
            approval.require(event.kind in (pending.expected_result,"unknown_hold")
                             and event[2:-1]==pending[2:-1],
                             "durable_supervisor_confirmation_mismatch")
            if event.kind!="unknown_hold":
                head=(event.next_generation,event.next_sha256)
                confirmed.append(event)
            terminal=event.kind!="confirmed"
            pending=None
        previous=event
    return events,head,pending,terminal,confirmed


def _insert(db,event):
    db.execute("INSERT INTO supervisor_fixture_events VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (*event,_event_digest(event)))


def initialize_fixture(journal,checkpoint,state,*,policy,custody_epoch):
    """Explicit fresh third file only, with preexisting empty pair."""
    paths=_paths(journal,checkpoint,state)
    fields=_policy_fields(policy,custody_epoch)
    approval.require(supervisor._rows(paths[:2])==([],GENESIS),"durable_supervisor_pair_not_genesis")
    approval.require(not paths[2].exists(),"durable_supervisor_state_exists")
    with paths[2].open("xb"):
        pass
    with closing(durable._connect(paths[2])) as db:
        db.execute("BEGIN IMMEDIATE")
        _insert_after_schema(db,Event(1,"genesis",*fields,*GENESIS,*GENESIS,"","","","","","0"*64))
        db.execute("COMMIT")


def _insert_after_schema(db,event):
    db.execute(SQL)
    _insert(db,event)


def _verify_confirmed(paths,head,confirmed):
    rows,observed=supervisor._rows(paths[:2])
    approval.require(observed==head and len(rows)==len(confirmed),"durable_supervisor_pin_mismatch")
    prior=GENESIS
    for i,(row,event) in enumerate(zip(rows,confirmed,strict=True),1):
        next_head=(i,durable._digest(rows[:i]))
        approval.require((event.prior_generation,event.prior_sha256)==prior
                         and (event.next_generation,event.next_sha256)==next_head
                         and event.row_sha256==_digest(list(row))
                         and event.request_sha256==row[1] and event.approval_id==row[5]
                         and event.custody_epoch==row[8] and event.policy_epoch==row[7]
                         and event.policy_sha256==row[9],
                         "durable_supervisor_confirmed_row_mismatch")
        prior=next_head
    return rows


def _fault(phase):
    """Private fixture fault seam, including actual parent process exit."""


class DurableSupervisor:
    """Reopen only a validated third history; unresolved intent stays held.

    No worker replacement, no promotion of an intent from disk evidence.
    A confirmed local decision can reattach, never reconsume its approval.
    """

    def __init__(self,journal,checkpoint,state,*,policy,custody_epoch,
                 requester_test_key,approver_test_key,head_test_key):
        self._setup(journal,checkpoint,state,policy=policy,custody_epoch=custody_epoch,
                    requester_test_key=requester_test_key,approver_test_key=approver_test_key,
                    head_test_key=head_test_key,fixture_gate=None)

    @classmethod
    def _open_with_fixture_gate(cls,journal,checkpoint,state,*,fixture_gate,**kwargs):
        """Private anchored-fixture entry; the standalone negative control stays separate."""
        obj=cls.__new__(cls)
        obj._setup(journal,checkpoint,state,fixture_gate=fixture_gate,**kwargs)
        return obj

    def _setup(self,journal,checkpoint,state,*,policy,custody_epoch,
               requester_test_key,approver_test_key,head_test_key,fixture_gate):
        self._paths=_paths(journal,checkpoint,state)
        self._fields=_policy_fields(policy,custody_epoch)
        keys=(requester_test_key,approver_test_key,head_test_key)
        approval.require(all(type(key) is bytes and len(key)==32 for key in keys)
                         and len(set(keys))==3,"durable_supervisor_distinct_fixture_keys")
        self._lock=threading.Lock()
        self._supervisor=None
        self._worker_dispatches=0
        with closing(durable._connect(self._paths[2])) as db:
            db.execute("BEGIN IMMEDIATE")
            events,head,pending,terminal,confirmed=_read(db,self._fields)
            if fixture_gate is not None:
                fixture_gate.check(events)
            self._events=events
            self._head=head
            self._held=pending is not None or terminal
            if not self._held:
                _verify_confirmed(self._paths,head,confirmed)
                self._supervisor=supervisor.FixtureSupervisor._from_fixture_pin(
                    *self._paths[:2],expected_head=head,policy=policy,custody_epoch=custody_epoch,
                    requester_test_key=requester_test_key,approver_test_key=approver_test_key,
                    head_test_key=head_test_key)

    def snapshot(self):
        with self._lock:
            return {"head":self._head,"held":self._held,"last_event":self._events[-1].kind,
                    "event_count":len(self._events),"local_dispatch_attempts":self._worker_dispatches}

    def _record_outcome(self,intent,kind,fixture_gate=None):
        event=intent._replace(seq=intent.seq+1,kind=kind,previous_event_sha256=_event_digest(intent))
        with closing(durable._connect(self._paths[2])) as db:
            db.execute("BEGIN IMMEDIATE")
            events,_,pending,terminal,_=_read(db,self._fields)
            approval.require(events==self._events and pending==intent and not terminal,
                             "durable_supervisor_state_changed")
            _insert(db,event)
            db.execute("COMMIT")
        self._events=events+[event]
        if fixture_gate is not None:
            fixture_gate.advance(events,event,"outcome")
            self._fixture_anchor_readback(fixture_gate)
        return event

    def _fixture_anchor_readback(self,fixture_gate):
        with closing(durable._connect(self._paths[2])) as db:
            db.execute("BEGIN IMMEDIATE")
            events,*_=_read(db,self._fields)
            approval.require(events==self._events,"fixture_anchored_local_readback_mismatch")
            fixture_gate.check_retained(events)

    def reserve(self,*,timeout_ms=2000,**inputs):
        return self._reserve(timeout_ms=timeout_ms,fixture_gate=None,**inputs)

    def _reserve(self,*,timeout_ms=2000,fixture_gate,**inputs):
        approval.require(os.name=="posix" and hasattr(os,"fork")
                         and threading.current_thread() is threading.main_thread()
                         and threading.active_count()==1,"fixture_single_thread_posix_required")
        approval.require(type(timeout_ms) is int and 50<=timeout_ms<=supervisor.MAX_TIMEOUT_MS,
                         "invalid_fixture_worker_timeout")
        with self._lock:
            approval.require(not self._held and self._supervisor is not None,
                             "durable_supervisor_held")
            witness=self._supervisor._witness
            row=witness._prepare(**inputs)
            intent=None
            try:
                # Third domain CAS/intent before invoking the worker supervisor.
                with closing(durable._connect(self._paths[2])) as db:
                    db.execute("BEGIN IMMEDIATE")
                    events,head,pending,terminal,confirmed=_read(db,self._fields)
                    approval.require(events==self._events and head==self._head
                                     and pending is None and not terminal,"durable_supervisor_state_changed")
                    if fixture_gate is not None:
                        fixture_gate.check(events)
                    rows=_verify_confirmed(self._paths,head,confirmed)
                    approval.require(len(rows)<durable.MAX_ROWS,"durable_supervisor_capacity")
                    approval.require(not any(any(old[i]==row[i] for i in range(1,7)) for old in rows),
                                     "durable_supervisor_duplicate")
                    successor=(row[0],durable._digest(rows+[row]))
                    expected=witness._result(row,successor,inputs["current_policies"],inputs["revoked"])
                    late_hold=expected["status"]=="synthetic_consumed_then_held"
                    expected_ack=supervisor._reported_receipt(expected,late_hold)
                    intent=Event(events[-1].seq+1,"intent",*self._fields,*head,*successor,
                                 row[1],row[5],_digest(list(row)),_digest(expected_ack),
                                 "confirmed_hold" if late_hold else "confirmed",_event_digest(events[-1]))
                    _insert(db,intent)
                    _fault("before_intent_commit")
                    db.execute("COMMIT")
                self._events=events+[intent]
                _fault("after_intent_commit")
                if fixture_gate is not None:
                    fixture_gate.advance(events,intent,"intent")
                    self._fixture_anchor_readback(fixture_gate)
                self._worker_dispatches+=1
                got=self._supervisor.reserve(timeout_ms=timeout_ms,**inputs)
                _fault("after_worker_return")
                approval.require(base.canonical_json(got)==base.canonical_json(expected_ack),
                                 "durable_supervisor_ack_mismatch")
                after,observed=supervisor._rows(self._paths[:2])
                approval.require(after==rows+[row] and observed==successor,
                                 "durable_supervisor_readback_mismatch")
                _fault("before_confirmation")
                self._record_outcome(intent,"confirmed_hold" if late_hold else "confirmed",fixture_gate)
                self._head=successor
                self._held=late_hold
                _fault("after_confirmation")
            except BaseException as exc:
                # Known failures before an intent is constructed have not
                # dispatched. For any attempted intent, never retry; pending
                # durable intent alone is enough to hold after restart.
                if intent is not None:
                    self._held=True
                    if self._events[-1]==intent:
                        try:
                            self._record_outcome(intent,"unknown_hold",fixture_gate)
                        except (OSError,sqlite3.Error,approval.ProposalRejected,RuntimeError):
                            pass
                elif not (isinstance(exc,approval.ProposalRejected)
                          and str(exc)=="durable_supervisor_duplicate"):
                    self._held=True
                if isinstance(exc,(KeyboardInterrupt,SystemExit)):
                    raise
                if isinstance(exc,approval.ProposalRejected) and str(exc)=="durable_supervisor_duplicate":
                    raise
                raise approval.ProposalRejected("durable_supervisor_outcome_hold") from None
            return {**got,"schema":"pm027-synthetic-durable-supervisor-v1",
                    "fixture_intent_confirmed":True,
                    "fixture_event_sha256":_event_digest(self._events[-1]),
                    "fixture_event_count":len(self._events),
                    "durable_supervisor_custody_verified":False,
                    "trusted_recovery_verified":False}
