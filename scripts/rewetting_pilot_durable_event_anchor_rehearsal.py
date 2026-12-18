"""Fourth local fixture database, retained across real process exits.

Atomic authenticated state and challenge consumption; no independent custody,
trusted clock, provider, epoch transition, recovery or production integration.
An authenticated old copy is still an old copy, not a monotonic authority.
"""
from contextlib import closing
from itertools import combinations
import hashlib
import hmac
import json

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_durable_supervisor_rehearsal as persist
from scripts import rewetting_pilot_event_anchor_rehearsal as anchor
from scripts import rewetting_pilot_plan_only as base

SQL="""CREATE TABLE event_anchor_fixture(
    id INTEGER PRIMARY KEY CHECK(id=1),
    state BLOB NOT NULL,
    mac BLOB NOT NULL
)"""
MAX_STATE_BYTES=512*1024
DOMAIN=b"pm027-synthetic-durable-event-anchor-state-v1\0"


def _paths(journal,checkpoint,state,witness):
    paths=(*persist._paths(journal,checkpoint,state),durable._paths(journal,witness)[1])
    for a,b in combinations(paths,2):
        durable._paths(a,b)
    return paths


def _key(key):
    approval.require(type(key) is bytes and len(key)==32,"durable_event_anchor_key_invalid")


def _encode(events,used):
    raw=base.canonical_json({"schema":"pm027-synthetic-durable-event-anchor-state-v1",
                             "events":[list(e) for e in events],"used":sorted(used)})
    approval.require(len(raw)<=MAX_STATE_BYTES,"durable_event_anchor_capacity")
    return raw


def _mac(key,raw):
    return hmac.digest(key,DOMAIN+raw,hashlib.sha256)


def _read(db,fields,key):
    durable._schema(db,"event_anchor_fixture",SQL)
    sizes=db.execute("SELECT id,typeof(state),length(state),typeof(mac),length(mac) "
                     "FROM event_anchor_fixture LIMIT 2").fetchall()
    approval.require(len(sizes)==1 and sizes[0][:2]==(1,"blob")
                     and 0<sizes[0][2]<=MAX_STATE_BYTES and sizes[0][3:]==("blob",32),
                     "durable_event_anchor_state_shape")
    raw,mac=db.execute("SELECT state,mac FROM event_anchor_fixture WHERE id=1").fetchone()
    approval.require(hmac.compare_digest(_mac(key,raw),mac),"durable_event_anchor_mac_mismatch")
    try:
        obj=json.loads(raw)
        approval.require(type(obj) is dict and set(obj)=={"schema","events","used"}
                         and type(obj["events"]) is list and type(obj["used"]) is list
                         and all(type(e) is list and len(e)==len(persist.Event._fields)
                                 for e in obj["events"]),"durable_event_anchor_state_shape")
        events=[persist.Event(*e) for e in obj["events"]]
        used=obj["used"]
        approval.require(len(used)<=anchor.MAX_CHALLENGES
                         and all(approval._hex(t,32) for t in used)
                         and used==sorted(set(used)),"durable_event_anchor_challenge_shape")
        persist._validate_history(events,fields)
        approval.require(raw==_encode(events,used),"durable_event_anchor_not_canonical")
    except approval.ProposalRejected:
        raise
    except (ValueError,TypeError,KeyError,RecursionError):
        raise approval.ProposalRejected("durable_event_anchor_state_invalid") from None
    return events,set(used)


def initialize_fixture(journal,checkpoint,state,witness,*,policy,custody_epoch,witness_test_key):
    """Explicit fresh fourth file only; exact genesis, no automatic re-enrollment."""
    paths=_paths(journal,checkpoint,state,witness)
    _key(witness_test_key)
    fields=persist._policy_fields(policy,custody_epoch)
    approval.require(not paths[3].exists(),"durable_event_anchor_exists")
    with closing(durable._connect(paths[2])) as db:
        db.execute("BEGIN IMMEDIATE")
        events,head,pending,terminal,confirmed=persist._read(db,fields)
        approval.require(len(events)==1 and head==persist.GENESIS
                         and pending is None and not terminal,"durable_event_anchor_not_genesis")
        persist._verify_confirmed(paths[:3],head,confirmed)
        raw=_encode(events,set())
        with paths[3].open("xb"):
            pass
        with closing(durable._connect(paths[3])) as target:
            target.execute("BEGIN IMMEDIATE")
            target.execute(SQL)
            target.execute("INSERT INTO event_anchor_fixture VALUES (1,?,?)",
                           (raw,_mac(witness_test_key,raw)))
            target.execute("COMMIT")


class DurableEventWitness:
    """No state cache: every proof/CAS reads existing authenticated state."""
    def __init__(self,journal,checkpoint,state,witness,*,policy,custody_epoch,witness_test_key):
        self._paths=_paths(journal,checkpoint,state,witness)
        self._fields=persist._policy_fields(policy,custody_epoch)
        _key(witness_test_key)
        self._key=witness_test_key
        self.snapshot()  # missing/invalid state must not bootstrap

    def _fault(self,phase):
        """Fixture seam before/after durable COMMIT, including real process exits."""

    def _connect(self):
        approval.require(_paths(*self._paths)==self._paths,"durable_event_anchor_paths_changed")
        return durable._connect(self._paths[3])

    def snapshot(self):
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            events,_=_read(db,self._fields,self._key)
            return anchor._pin(events[-1])

    def _mutate(self,t,operation,prior=None,event=None):
        anchor._ticket(t)
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            events,used=_read(db,self._fields,self._key)
            approval.require(len(used)<anchor.MAX_CHALLENGES and t.challenge not in used,
                             "event_anchor_challenge_unavailable")
            used.add(t.challenge)
            if operation=="advance":
                approval.require(prior==anchor._pin(events[-1]),"event_anchor_prior_mismatch")
                events=events+[event]
                persist._validate_history(events,self._fields)
            raw=_encode(events,used)
            db.execute("UPDATE event_anchor_fixture SET state=?,mac=? WHERE id=1",
                       (raw,_mac(self._key,raw)))
            self._fault("before_"+operation+"_commit")
            db.execute("COMMIT")
            self._fault("after_"+operation+"_commit")
            proof=anchor._proof(events[-1],t,operation)
            return proof,anchor._mac(self._key,proof)

    def prove(self,t):
        return self._mutate(t,"current")

    def advance(self,prior,event,t):
        return self._mutate(t,"advance",prior,event)


class DurableAnchoredSupervisor(anchor.AnchoredSupervisor):
    """Explicit fourth-file fixture adapter, not production authority."""
    def __init__(self,journal,checkpoint,state,*,policy,custody_epoch,
                 requester_test_key,approver_test_key,head_test_key,
                 witness,witness_test_key,open_ticket):
        approval.require(type(witness) is DurableEventWitness
                         and persist._paths(journal,checkpoint,state)==witness._paths[:3],
                         "durable_event_anchor_witness_binding")
        self._setup(journal,checkpoint,state,policy=policy,custody_epoch=custody_epoch,
                    requester_test_key=requester_test_key,approver_test_key=approver_test_key,
                    head_test_key=head_test_key,witness=witness,witness_test_key=witness_test_key,
                    open_ticket=open_ticket)

    def reserve(self,**inputs):
        receipt=super().reserve(**inputs)
        return {**receipt,"schema":"pm027-synthetic-durable-anchored-supervisor-v1",
                "fixture_durable_event_anchor_matched":True,
                "external_event_custody_verified":False}
