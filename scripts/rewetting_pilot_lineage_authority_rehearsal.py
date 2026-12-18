"""One-shot durable *review-only* authority fixture, not an epoch migration.

Fifth local file simulates a separate monotonic authority. It is not outside
the OS/admin/restore domain in reality. A valid restored authority file can
replay an inert review; no receipt or state authorizes execution.
"""
from contextlib import closing
from dataclasses import asdict
from itertools import combinations
import hashlib
import hmac
import json

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_durable_event_anchor_rehearsal as witness
from scripts import rewetting_pilot_epoch_review as epoch
from scripts import rewetting_pilot_plan_only as base
from scripts import rewetting_pilot_custody_ack_rehearsal as ack
from scripts import rewetting_pilot_remote_custody_rehearsal as custody

SQL="""CREATE TABLE lineage_authority_fixture(
    id INTEGER PRIMARY KEY CHECK(id=1),
    state BLOB NOT NULL,
    mac BLOB NOT NULL
)"""
SCHEMA="pm027-synthetic-lineage-authority-state-v1"
DOMAIN=b"pm027-synthetic-lineage-authority-state-v1\0"
MAX_STATE_BYTES=512*1024
FALSE_FLAGS=("epoch_transition_applied","trusted_recovery_verified","independent_custody_verified",
             "owner_authenticated","requester_authenticated","trusted_clock_verified",
             "execution_allowed","source_contact_authorized","live_enabled","publication_allowed")


def _paths(journal,checkpoint,state,anchor_path,authority_path):
    paths=(*witness._paths(journal,checkpoint,state,anchor_path),
           durable._paths(journal,authority_path)[1])
    for a,b in combinations(paths,2):
        durable._paths(a,b)
    return paths


def _mac(key,raw):
    return hmac.digest(key,DOMAIN+raw,hashlib.sha256)


def _encode(obj):
    raw=base.canonical_json(obj)
    approval.require(0<len(raw)<=MAX_STATE_BYTES,"lineage_authority_capacity")
    return raw


def _state(pin,receipt=None):
    return {"schema":SCHEMA,"predecessor":asdict(pin),
            "generation":0 if receipt is None else 1,
            "receipt":receipt,"receipt_sha256":None if receipt is None else epoch._digest(receipt)}


def _read(db,pin,key):
    durable._schema(db,"lineage_authority_fixture",SQL)
    sizes=db.execute("SELECT id,typeof(state),length(state),typeof(mac),length(mac) "
                     "FROM lineage_authority_fixture LIMIT 2").fetchall()
    approval.require(len(sizes)==1 and sizes[0][:2]==(1,"blob")
                     and 0<sizes[0][2]<=MAX_STATE_BYTES and sizes[0][3:]==("blob",32),
                     "lineage_authority_state_shape")
    raw,mac=db.execute("SELECT state,mac FROM lineage_authority_fixture WHERE id=1").fetchone()
    approval.require(hmac.compare_digest(_mac(key,raw),mac),"lineage_authority_mac_mismatch")
    try:
        obj=json.loads(raw)
        approval.require(type(obj) is dict and set(obj)==set(_state(pin))
                         and obj["schema"]==SCHEMA and obj["predecessor"]==asdict(pin)
                         and type(obj["generation"]) is int and obj["generation"] in (0,1)
                         and raw==_encode(obj),"lineage_authority_state_invalid")
        r=obj["receipt"]
        if obj["generation"]==0:
            approval.require(r is None and obj["receipt_sha256"] is None,
                             "lineage_authority_genesis_invalid")
        else:
            if type(r) is dict and r.get("schema")==ACK_SCHEMA:
                _validate_ack_receipt(r,pin)
                approval.require(obj["receipt_sha256"]==epoch._digest(r),"lineage_ack_receipt_digest")
                return obj,raw,mac
            approval.require(type(r) is dict and r["schema"]=="pm027-synthetic-epoch-lineage-receipt-v1"
                             and r["status"]=="fixture_review_only_hold"
                             and r["predecessor"]==asdict(pin)
                             and type(r["new_custody_epoch"]) is int and r["new_custody_epoch"]==pin.custody_epoch+1
                             and type(r["new_policy_epoch"]) is int and r["new_policy_epoch"]==pin.policy_epoch+1
                             and r["successor_held"] is True and r["fixture_review_matched"] is True
                             and all(r[flag] is False for flag in FALSE_FLAGS)
                             and approval._hex(r["intent_sha256"],64)
                             and approval._hex(r["recovery_challenge"],32)
                             and approval._hex(r["new_policy_sha256"],64)
                             and epoch._digest(r["retained_consumption"])==pin.consumption_sha256
                             and obj["receipt_sha256"]==epoch._digest(r),
                             "lineage_authority_receipt_invalid")
    except approval.ProposalRejected:
        raise
    except (ValueError,TypeError,KeyError,RecursionError):
        raise approval.ProposalRejected("lineage_authority_state_invalid") from None
    return obj,raw,mac


def initialize_fixture(journal,checkpoint,state,anchor_path,authority_path,*,retained_pin,
                       old_policy,old_custody_epoch,witness_test_key,authority_test_key):
    """Explicit fixture-only enrollment against pre-retained full census."""
    epoch._pin(retained_pin)
    for k in (witness_test_key,authority_test_key):
        epoch._key(k)
    approval.require(witness_test_key!=authority_test_key,"lineage_authority_distinct_keys")
    paths=_paths(journal,checkpoint,state,anchor_path,authority_path)
    approval.require(not paths[4].exists(),"lineage_authority_exists")
    with epoch._observe_locked(*paths[:4],policy=old_policy,custody_epoch=old_custody_epoch,
                               witness_test_key=witness_test_key) as census:
        approval.require(census.pin==retained_pin,"lineage_authority_enrollment_pin_mismatch")
        raw=_encode(_state(retained_pin))
        with paths[4].open("xb"):
            pass
        with closing(durable._connect(paths[4])) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(SQL)
            db.execute("INSERT INTO lineage_authority_fixture VALUES (1,?,?)",
                       (raw,_mac(authority_test_key,raw)))
            db.execute("COMMIT")


class DurableLineageAuthority:
    """One review per explicitly enrolled predecessor, never reissue receipt."""

    def __init__(self,journal,checkpoint,state,anchor_path,authority_path,*,retained_pin,
                 requester_recovery_test_key,owner_recovery_test_key,witness_test_key,authority_test_key):
        epoch._pin(retained_pin)
        keys=(requester_recovery_test_key,owner_recovery_test_key,witness_test_key,authority_test_key)
        for k in keys:
            epoch._key(k)
        approval.require(len(set(keys))==4,"lineage_authority_distinct_keys")
        self._pin=retained_pin
        self._keys=keys
        self._paths=_paths(journal,checkpoint,state,anchor_path,authority_path)
        self.snapshot()  # No automatic creation or repair.

    def _fault(self,phase):
        """Private fixture process-exit seam."""

    def _connect(self):
        approval.require(_paths(*self._paths)==self._paths,"lineage_authority_paths_changed")
        return durable._connect(self._paths[4])

    def snapshot(self):
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            obj,_,_=_read(db,self._pin,self._keys[3])
            # Metadata only, never reissue the receipt or grant a successor.
            return {"generation":obj["generation"],"consumed":obj["generation"]==1,
                    "receipt_sha256":obj["receipt_sha256"],"successor_held":True,
                    "execution_allowed":False}

    def review(self,*,old_policy,old_custody_epoch,new_policy,new_custody_epoch,ticket,
               raw,requester_mac,owner_mac):
        rkey,okey,wkey,akey=self._keys
        # Order: authority -> third -> fourth -> journal -> checkpoint.
        # All observed predecessor domains stay locked through the authority commit.
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            before,prior_raw,prior_mac=_read(db,self._pin,akey)
            approval.require(before["generation"]==0,"lineage_authority_consumed")
            with epoch._observe_locked(*self._paths[:4],policy=old_policy,
                                       custody_epoch=old_custody_epoch,witness_test_key=wkey) as census:
                reviewer=epoch.EpochReview(self._pin,requester_recovery_test_key=rkey,
                                           owner_recovery_test_key=okey,witness_test_key=wkey)
                receipt=reviewer._review_observed(census,new_policy=new_policy,
                            new_custody_epoch=new_custody_epoch,ticket=ticket,raw=raw,
                            requester_mac=requester_mac,owner_mac=owner_mac)
                after=_state(self._pin,receipt)
                encoded=_encode(after)
                cas=db.execute("UPDATE lineage_authority_fixture SET state=?,mac=? "
                               "WHERE id=1 AND state=? AND mac=?",
                               (encoded,_mac(akey,encoded),prior_raw,prior_mac))
                approval.require(cas.rowcount==1,"lineage_authority_cas_failed")
                self._fault("before_commit")
                db.execute("COMMIT")
                self._fault("after_commit")
                db.execute("BEGIN IMMEDIATE")
                got,actual,_=_read(db,self._pin,akey)
                approval.require(actual==encoded and got["receipt_sha256"]==after["receipt_sha256"],
                                 "lineage_authority_readback_mismatch")
                return {**receipt,"fixture_lineage_consumed":True,
                        "fixture_lineage_generation":1,"fixture_lineage_receipt_sha256":after["receipt_sha256"],
                        "external_lineage_authority_verified":False}


ACK_SCHEMA = "pm027-synthetic-lineage-ack-claim-v1"


def _intent_binding(intent, pin):
    """Validate exact canonical, bounded custody intent against pinned prior event."""
    approval.require(type(intent) is ack.Intent and type(intent.pin) is custody.Pin
                     and type(intent.request) is custody.Request
                     and type(intent.window) is custody.ClockWindow, "lineage_ack_intent_shape")
    i = intent
    i.pin.validate()
    i.request.validate()
    i.window.validate()
    q = i.request
    challenges = (i.pre_challenge,i.ack_challenge,i.post_challenge)
    approval.require(i.pin.sequence < custody.MAX_RECORDS and
                     i.pin.epoch == q.epoch == pin.custody_epoch and
                     i.pin.policy_sha256 == q.policy_sha256 == pin.policy_sha256 and
                     q.event_head_sha256 == pin.event_sha256 and
                     q.not_before <= i.window.low <= i.window.high < q.expires_at and
                     all(custody.hex_value(c,32) for c in challenges) and len(set(challenges))==3 and
                     i.slot == custody.slot(i.pin.epoch,i.pin.sequence+1) and
                     type(i.raw) is bytes and 0<len(i.raw)<=custody.MAX_RECORD_BYTES and
                     i.raw == custody.record(i.pin,q,i.window),"lineage_ack_intent_binding")
    return {"pin":asdict(i.pin),"request":asdict(q),"window":asdict(i.window),
            "pre_challenge":i.pre_challenge,"ack_challenge":i.ack_challenge,
            "post_challenge":i.post_challenge,"slot":i.slot,
            "record_sha256":custody.digest(i.raw),"intent_sha256":i.sha256}


def _ack_claim_receipt(intent,pin,row_digest):
    return {"schema":ACK_SCHEMA,"status":"fixture_ack_intent_consumed_held",
            "predecessor":asdict(pin),"binding":_intent_binding(intent,pin),
            "matched_row_sha256":row_digest,"successor_held":True,
            **dict.fromkeys(custody.FLAGS,False)}


def _validate_ack_receipt(r,pin):
    b = r["binding"]
    p = custody.Pin(**b["pin"])
    q = custody.Request(**b["request"])
    w = custody.ClockWindow(**b["window"])
    i = ack.Intent(p,q,w,b["pre_challenge"],b["post_challenge"],b["ack_challenge"],
                   b["slot"],custody.record(p,q,w))
    approval.require(custody.hex_value(r["matched_row_sha256"]) and
                     _encode(r)==_encode(_ack_claim_receipt(i,pin,r["matched_row_sha256"])),
                     "lineage_ack_receipt_invalid")
    return i


def _match_confirmed_row(census, intent):
    # The latest confirmed allow row must match all five identities together.
    # A pending/unknown/denied/held predecessor is never a handoff candidate.
    approval.require(not census.held and census.nonce_census_complete
                     and census.last_kind=="confirmed" and census.confirmed_rows,
                     "lineage_ack_prior_held")
    row=census.confirmed_rows[-1]
    approval.require(tuple(row[1:6])==intent.request.consumed()
                     and row[8]==intent.request.epoch and row[9]==intent.request.policy_sha256
                     and row[15]=="allow","lineage_ack_consumption_pair")
    return epoch._digest(list(row))


class DurableAckAuthority(DurableLineageAuthority):
    """Same existing fifth file, mutually exclusive with epoch-review consumption.

    A commit is only a consumed/held fixture marker, never a remote grant.
    No reissue after restart, no automatic repair or enrollment. The local
    external-pin assumption and all-domain rollback limitations remain.
    """
    def claim(self, intent, *, old_policy, old_custody_epoch):
        binding=_intent_binding(intent,self._pin)
        wkey,akey=self._keys[2:]
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            before,prior_raw,prior_mac=_read(db,self._pin,akey)
            approval.require(before["generation"]==0,"lineage_ack_already_consumed")
            with epoch._observe_locked(*self._paths[:4],policy=old_policy,
                                       custody_epoch=old_custody_epoch,witness_test_key=wkey) as census:
                approval.require(census.pin==self._pin,"lineage_ack_retained_pin_mismatch")
                row_digest=_match_confirmed_row(census,intent)
                receipt=_ack_claim_receipt(intent,self._pin,row_digest)
                approval.require(receipt["binding"]==binding,"lineage_ack_binding_changed")
                encoded=_encode(_state(self._pin,receipt))
                cas=db.execute("UPDATE lineage_authority_fixture SET state=?,mac=? "
                               "WHERE id=1 AND state=? AND mac=?",
                               (encoded,_mac(akey,encoded),prior_raw,prior_mac))
                approval.require(cas.rowcount==1,"lineage_ack_cas_failed")
                self._fault("before_ack_commit")
                db.execute("COMMIT")
                self._fault("after_ack_commit")
                db.execute("BEGIN IMMEDIATE")
                got,actual,_=_read(db,self._pin,akey)
                approval.require(actual==encoded,"lineage_ack_readback_mismatch")
                return {"intent_sha256":binding["intent_sha256"],
                        "receipt_sha256":got["receipt_sha256"],
                        "successor_held":True,**dict.fromkeys(custody.FLAGS,False)}

    def inspect_hold(self, *, old_policy, old_custody_epoch, expected_receipt_sha256):
        """Read-only check against an independently retained receipt digest."""
        approval.require(custody.hex_value(expected_receipt_sha256),"lineage_ack_expected_receipt")
        wkey,akey=self._keys[2:]
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            obj,_,_=_read(db,self._pin,akey)
            r=obj["receipt"]
            approval.require(obj["generation"]==1 and r["schema"]==ACK_SCHEMA and
                             obj["receipt_sha256"]==expected_receipt_sha256,
                             "lineage_ack_retained_receipt_mismatch")
            i=_validate_ack_receipt(r,self._pin)
            with epoch._observe_locked(*self._paths[:4],policy=old_policy,
                                       custody_epoch=old_custody_epoch,witness_test_key=wkey) as census:
                approval.require(census.pin==self._pin and
                                 _match_confirmed_row(census,i)==r["matched_row_sha256"],
                                 "lineage_ack_retained_pin_mismatch")
                return {"status":"fixture_retained_ack_intent_hold",
                        "intent_sha256":r["binding"]["intent_sha256"],
                        "receipt_sha256":obj["receipt_sha256"],"successor_held":True,
                        "retry_allowed":False,"fixture_remote_commit_verified":False,
                        **dict.fromkeys(custody.FLAGS,False)}
