"""Offline retained supervisor event-head fixture, not independent custody.

The witness is memory-only, intentionally outside the three SQLite files.
All keys, clocks and challenges are synthetic; no production recovery path.
"""
from dataclasses import dataclass
import hashlib
import hmac
import threading

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_supervisor_rehearsal as persist
from scripts import rewetting_pilot_plan_only as base

MAX_CHALLENGES = 1024
MAX_INTERVAL = 10
DOMAIN = b"pm027-synthetic-supervisor-event-anchor-v1\0"


@dataclass(frozen=True)
class Ticket:
    challenge: str
    issued: int
    expires: int
    now: int


def _ticket(t):
    approval.require(type(t) is Ticket and approval._hex(t.challenge,32)
                     and all(approval._timestamp(v) for v in (t.issued,t.expires,t.now))
                     and t.issued<=t.now<t.expires<=t.issued+MAX_INTERVAL,
                     "event_anchor_ticket_invalid")


def _pin(event):
    return event.seq,persist._event_digest(event)


def _proof(event,t,operation):
    return base.canonical_json({
        "schema":"pm027-synthetic-supervisor-event-anchor-v1",
        "repository":"dahlinrobert-lgtm/Skog","fixture_only":True,
        "operation":operation,"challenge":t.challenge,"issued":t.issued,"expires":t.expires,
        "custody_epoch":event.custody_epoch,"policy_epoch":event.policy_epoch,
        "policy_sha256":event.policy_sha256,"seq":event.seq,"kind":event.kind,
        "event_sha256":persist._event_digest(event),
        "previous_event_sha256":event.previous_event_sha256})


def _mac(key,raw):
    return hmac.digest(key,DOMAIN+raw,hashlib.sha256)


class RetainedEventWitness:
    """Explicit synthetic genesis; no caller-supplied adoption or rewind."""
    def __init__(self,*,policy,custody_epoch,witness_test_key):
        approval.require(type(witness_test_key) is bytes and len(witness_test_key)==32,
                         "event_anchor_key_invalid")
        self._fields=persist._policy_fields(policy,custody_epoch)
        self._events=[persist.Event(1,"genesis",*self._fields,*persist.GENESIS,*persist.GENESIS,
                                    "","","","","","0"*64)]
        self._key=witness_test_key
        self._used=set()
        self._lock=threading.Lock()

    def _fault(self,phase):
        """Test-only fault seam."""

    def _claim(self,t):
        _ticket(t)
        approval.require(len(self._used)<MAX_CHALLENGES and t.challenge not in self._used,
                         "event_anchor_challenge_unavailable")
        self._used.add(t.challenge)

    def _signed(self,event,t,operation):
        raw=_proof(event,t,operation)
        return raw,_mac(self._key,raw)

    def snapshot(self):
        with self._lock:
            return _pin(self._events[-1])

    def prove(self,t):
        with self._lock:
            self._fault("before_current")
            self._claim(t)
            return self._signed(self._events[-1],t,"current")

    def advance(self,prior,event,t):
        with self._lock:
            self._fault("before_anchor_advance")
            self._claim(t)
            approval.require(prior==_pin(self._events[-1]),"event_anchor_prior_mismatch")
            persist._validate_history(self._events+[event],self._fields)
            self._events.append(event)
            self._fault("after_anchor_advance")
            return self._signed(event,t,"advance")


class _Gate:
    def __init__(self,witness,key,current,intent=None,outcome=None):
        self.witness=witness
        self.key=key
        self.tickets={"current":current,"intent":intent,"outcome":outcome}
        tickets=[t for t in self.tickets.values() if t is not None]
        for t in tickets:
            _ticket(t)
        approval.require(len({t.challenge for t in tickets})==len(tickets),
                         "event_anchor_duplicate_ticket")
        self.failed=False

    def _verify(self,event,t,operation,response):
        _ticket(t)
        approval.require(type(response) is tuple and len(response)==2
                         and type(response[0]) is bytes and len(response[0])<=4096
                         and type(response[1]) is bytes and len(response[1])==32
                         and hmac.compare_digest(_mac(self.key,response[0]),response[1])
                         and response[0]==_proof(event,t,operation)
                         and self.witness.snapshot()==_pin(event),
                         "event_anchor_proof_mismatch")

    def _run(self,fn):
        approval.require(not self.failed,"event_anchor_held")
        try:
            fn()
        except BaseException as exc:
            self.failed=True
            if isinstance(exc,(KeyboardInterrupt,SystemExit)):
                raise
            raise approval.ProposalRejected("event_anchor_held") from None

    def check(self,events):
        t=self.tickets["current"]
        self._run(lambda:self._verify(events[-1],t,"current",self.witness.prove(t)))

    def advance(self,events,event,stage):
        t=self.tickets[stage]
        self._run(lambda:self._verify(event,t,"advance",
                                      self.witness.advance(_pin(events[-1]),event,t)))

    def check_retained(self,events):
        self._run(lambda:approval.require(self.witness.snapshot()==_pin(events[-1]),
                                          "event_anchor_readback_mismatch"))


class AnchoredSupervisor:
    """Only for offline rehearsal; retained witness never auto-reconciles."""
    def __init__(self,journal,checkpoint,state,*,policy,custody_epoch,
                 requester_test_key,approver_test_key,head_test_key,
                 witness,witness_test_key,open_ticket):
        approval.require(type(witness) is RetainedEventWitness,"event_anchor_witness_type")
        self._setup(journal,checkpoint,state,policy=policy,custody_epoch=custody_epoch,
                    requester_test_key=requester_test_key,approver_test_key=approver_test_key,
                    head_test_key=head_test_key,witness=witness,witness_test_key=witness_test_key,
                    open_ticket=open_ticket)

    def _setup(self,journal,checkpoint,state,*,policy,custody_epoch,
               requester_test_key,approver_test_key,head_test_key,witness,witness_test_key,open_ticket):
        # Private common setup for explicitly typed synthetic fixture wrappers.
        keys=(requester_test_key,approver_test_key,head_test_key,witness_test_key)
        approval.require(all(type(k) is bytes and len(k)==32 for k in keys)
                         and len(set(keys))==4,"event_anchor_distinct_fixture_keys")
        self._witness=witness
        self._key=witness_test_key
        self._durable=persist.DurableSupervisor._open_with_fixture_gate(
            journal,checkpoint,state,policy=policy,custody_epoch=custody_epoch,
            requester_test_key=requester_test_key,approver_test_key=approver_test_key,
            head_test_key=head_test_key,fixture_gate=_Gate(witness,witness_test_key,open_ticket))

    def snapshot(self):
        return self._durable.snapshot()

    def reserve(self,*,current_ticket,intent_ticket,outcome_ticket,timeout_ms=2000,**inputs):
        for ticket in (current_ticket,intent_ticket,outcome_ticket):
            _ticket(ticket)
        gate=_Gate(self._witness,self._key,current_ticket,intent_ticket,outcome_ticket)
        receipt=self._durable._reserve(timeout_ms=timeout_ms,fixture_gate=gate,**inputs)
        return {**receipt,"schema":"pm027-synthetic-anchored-supervisor-v1",
                "fixture_event_anchor_matched":True,
                "external_event_custody_verified":False,
                "trusted_recovery_verified":False}
