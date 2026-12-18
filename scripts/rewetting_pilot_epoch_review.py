"""Offline recovery/epoch lineage review. Never migrate, restore or unhold.

All keys, clocks, pins and approvals are synthetic. A retained Pin must come
from outside the reviewed snapshot; recreating it from restored files defeats
rollback detection. The receipt is inert, not a reservation or activation.
"""
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
import hashlib
import hmac
import threading

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_durable_event_anchor_rehearsal as witness
from scripts import rewetting_pilot_durable_supervisor_rehearsal as persist
from scripts import rewetting_pilot_event_anchor_rehearsal as anchor
from scripts import rewetting_pilot_identity_rehearsal as identity
from scripts import rewetting_pilot_integrated_rehearsal as integrated
from scripts import rewetting_pilot_plan_only as base

DOMAIN=b"pm027-synthetic-epoch-review-v1\0"
COLUMNS=("request","plan","run","nonce","approval","head_challenge")


@dataclass(frozen=True)
class Pin:
    custody_epoch: int
    policy_epoch: int
    policy_sha256: str
    event_seq: int
    event_sha256: str
    witness_state_sha256: str
    consumption_sha256: str
    census_sha256: str


@dataclass(frozen=True)
class Census:
    pin: Pin
    consumption: tuple
    held: bool
    nonce_census_complete: bool
    last_kind: str
    confirmed_rows: tuple = ()  # fixture-only matched rows, not independent authority


def _digest(obj):
    return base.sha256(base.canonical_json(obj))


def _row_matches(row,event,rows):
    approval.require((event.next_generation,event.next_sha256)==
                     (len(rows),durable._digest(rows))
                     and event.row_sha256==persist._digest(list(row))
                     and event.request_sha256==row[1] and event.approval_id==row[5]
                     and (event.policy_epoch,event.custody_epoch,event.policy_sha256)==row[7:10],
                     "epoch_review_row_mismatch")


def observe_fixture(journal,checkpoint,state,anchor_path,*,policy,custody_epoch,witness_test_key):
    """Consistent fixture census, not an authority or permission to enroll a pin."""
    with _observe_locked(journal,checkpoint,state,anchor_path,policy=policy,
                         custody_epoch=custody_epoch,witness_test_key=witness_test_key) as census:
        return census


@contextmanager
def _observe_locked(journal,checkpoint,state,anchor_path,*,policy,custody_epoch,witness_test_key):
    """Private fixture seam: retain all four locks through a review-only commit."""
    paths=witness._paths(journal,checkpoint,state,anchor_path)
    fields=persist._policy_fields(policy,custody_epoch)
    witness._key(witness_test_key)
    # Lock order: supervisor history, witness, journal/checkpoint. Never write.
    with closing(durable._connect(paths[2])) as third, closing(durable._connect(paths[3])) as fourth:
        third.execute("BEGIN IMMEDIATE")
        fourth.execute("BEGIN IMMEDIATE")
        events,head,pending,terminal,confirmed=persist._read(third,fields)
        retained,used=witness._read(fourth,fields,witness_test_key)
        approval.require(events==retained,"epoch_review_event_anchor_mismatch")
        with closing(durable._connect(paths[0])) as journal_db, closing(durable._connect(paths[1])) as checkpoint_db:
            journal_db.execute("BEGIN IMMEDIATE")
            checkpoint_db.execute("BEGIN IMMEDIATE")
            rows,observed=integrated._state(journal_db,checkpoint_db)
            n=len(confirmed)
            approval.require(len(rows)>=n and (n,durable._digest(rows[:n]))==head,
                             "epoch_review_confirmed_prefix_mismatch")
            for i,event in enumerate(confirmed,1):
                _row_matches(rows[i-1],event,rows[:i])
            unresolved=pending or (events[-1] if events[-1].kind=="unknown_hold" else None)
            if unresolved is None:
                approval.require(len(rows)==n and observed==head,"epoch_review_unexpected_row")
            else:
                approval.require(len(rows) in (n,n+1),"epoch_review_unknown_row")
                if len(rows)==n+1:
                    _row_matches(rows[-1],unresolved,rows)
            blocked={col:{row[i] for row in rows} for i,col in enumerate(COLUMNS,1)}
            # Intent known before journal mutation: preserve its identities
            # even if no corresponding nonce/plan/run is observable.
            blocked["request"].update(e.request_sha256 for e in events[1:] if e.kind=="intent")
            blocked["approval"].update(e.approval_id for e in events[1:] if e.kind=="intent")
            blocked["witness_challenge"]=set(used)
            consumption=tuple((name,tuple(sorted(values))) for name,values in sorted(blocked.items()))
            held=pending is not None or terminal
            complete=unresolved is None or len(rows)==n+1
            consumption_sha=_digest(consumption)
            state_sha=base.sha256(witness._encode(retained,used))
            facts={"custody_epoch":custody_epoch,"policy_epoch":policy.epoch,
                   "policy_sha256":fields[2],"event_seq":events[-1].seq,
                   "event_sha256":persist._event_digest(events[-1]),
                   "witness_state_sha256":state_sha,"consumption_sha256":consumption_sha,
                   "held":held,"nonce_census_complete":complete,"last_kind":events[-1].kind,
                   "journal_head":list(observed)}
            pin=Pin(custody_epoch,policy.epoch,fields[2],events[-1].seq,
                    facts["event_sha256"],state_sha,consumption_sha,_digest(facts))
            yield Census(pin,consumption,held,complete,events[-1].kind,tuple(rows[:n]))


def _key(key):
    approval.require(type(key) is bytes and len(key)==32,"epoch_review_key_invalid")


def _pin(pin):
    approval.require(type(pin) is Pin and
                     all(type(v) is int and 0<v<=approval.MAX_EPOCH
                         for v in (pin.custody_epoch,pin.policy_epoch,pin.event_seq))
                     and pin.event_seq<=persist.MAX_EVENTS
                     and all(approval._hex(v,64) for v in (
                         pin.policy_sha256,pin.event_sha256,pin.witness_state_sha256,
                         pin.consumption_sha256,pin.census_sha256)),
                     "epoch_review_pin_required")


def intent_bytes(pin,new_policy,new_custody_epoch,ticket):
    """Canonical exact successor proposal; no policy migration."""
    _pin(pin)
    approval.require(type(new_policy) is identity.Policy
                     and type(new_custody_epoch) is int
                     and new_custody_epoch==pin.custody_epoch+1<=approval.MAX_EPOCH
                     and new_policy.epoch==pin.policy_epoch+1<=approval.MAX_EPOCH,
                     "epoch_review_non_successor")
    anchor._ticket(ticket)
    return base.canonical_json({
        "schema":"pm027-synthetic-epoch-review-v1","repository":base.REPOSITORY,
        "action":"review_only_preserve_hold","fixture_only":True,
        "predecessor":asdict(pin),"new_custody_epoch":new_custody_epoch,
        "new_policy_epoch":new_policy.epoch,"new_policy_sha256":identity._policy_digest(new_policy),
        "challenge":ticket.challenge,"issued":ticket.issued,"expires":ticket.expires})


def fixture_mac(key,role,raw):
    _key(key)
    approval.require(role in ("requester","owner") and type(raw) is bytes and 0<len(raw)<=4096,
                     "epoch_review_mac_input")
    return hmac.digest(key,DOMAIN+role.encode("ascii")+b"\0"+raw,hashlib.sha256)


class EpochReview:
    """One-use inert review in memory. Pins and keys must be retained separately."""
    def __init__(self,retained_pin,*,requester_recovery_test_key,owner_recovery_test_key,witness_test_key):
        _pin(retained_pin)
        keys=(requester_recovery_test_key,owner_recovery_test_key,witness_test_key)
        for key in keys:
            _key(key)
        approval.require(len(set(keys))==3,"epoch_review_distinct_fixture_keys")
        self._pin=retained_pin
        self._keys=keys
        self._used=False
        self._lock=threading.Lock()

    def review(self,journal,checkpoint,state,anchor_path,*,old_policy,old_custody_epoch,
               new_policy,new_custody_epoch,ticket,raw,requester_mac,owner_mac):
        with self._lock:
            return self._review(journal,checkpoint,state,anchor_path,old_policy=old_policy,
                                old_custody_epoch=old_custody_epoch,new_policy=new_policy,
                                new_custody_epoch=new_custody_epoch,ticket=ticket,raw=raw,
                                requester_mac=requester_mac,owner_mac=owner_mac)

    def _review(self,journal,checkpoint,state,anchor_path,*,old_policy,old_custody_epoch,
                new_policy,new_custody_epoch,ticket,raw,requester_mac,owner_mac):
        with _observe_locked(journal,checkpoint,state,anchor_path,policy=old_policy,
                             custody_epoch=old_custody_epoch,witness_test_key=self._keys[2]) as census:
            return self._review_observed(census,new_policy=new_policy,new_custody_epoch=new_custody_epoch,
                                         ticket=ticket,raw=raw,requester_mac=requester_mac,owner_mac=owner_mac)

    def _review_observed(self,census,*,new_policy,new_custody_epoch,ticket,raw,requester_mac,owner_mac):
        """Private entry only for internally observed, locked fixture census."""
        approval.require(not self._used,"epoch_review_already_used")
        expected=intent_bytes(self._pin,new_policy,new_custody_epoch,ticket)
        approval.require(type(raw) is bytes and raw==expected
                         and type(requester_mac) is bytes and len(requester_mac)==32
                         and type(owner_mac) is bytes and len(owner_mac)==32
                         and hmac.compare_digest(fixture_mac(self._keys[0],"requester",raw),requester_mac)
                         and hmac.compare_digest(fixture_mac(self._keys[1],"owner",raw),owner_mac),
                         "epoch_review_intent_mismatch")
        approval.require(census.pin==self._pin,"epoch_review_retained_pin_mismatch")
        blocked=dict(census.consumption)
        approval.require(ticket.challenge not in blocked["witness_challenge"]
                         and ticket.challenge not in blocked["head_challenge"],
                         "epoch_review_reused_challenge")
        self._used=True
        return {
            "schema":"pm027-synthetic-epoch-lineage-receipt-v1",
            "status":"fixture_review_only_hold",
            "predecessor":asdict(census.pin),"new_custody_epoch":new_custody_epoch,
            "new_policy_epoch":new_policy.epoch,"new_policy_sha256":identity._policy_digest(new_policy),
            "intent_sha256":base.sha256(raw),"recovery_challenge":ticket.challenge,
            "retained_consumption":census.consumption,
            "predecessor_held":census.held,"nonce_census_complete":census.nonce_census_complete,
            "last_event_kind":census.last_kind,"successor_held":True,
            "fixture_review_matched":True,"epoch_transition_applied":False,
            "trusted_recovery_verified":False,"independent_custody_verified":False,
            "owner_authenticated":False,"requester_authenticated":False,"trusted_clock_verified":False,
            "execution_allowed":False,"source_contact_authorized":False,
            "live_enabled":False,"publication_allowed":False,
        }
