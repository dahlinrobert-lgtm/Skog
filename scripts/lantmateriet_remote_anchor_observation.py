"""Read-only, independently signed pending remote-anchor observation.

Only evidence, never authority: does not call dispatch, CAS, reserve/finish,
release HOLD or authorize deletion. Exclusive cooperating local flock across
all three clean stores; read-only SQLite modes. No distributed quiescence,
trusted time, coordinated rollback defense or restart-durable challenge cache.
"""
from contextlib import ExitStack,contextmanager
from dataclasses import asdict,dataclass
from threading import Lock

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_signed_activation import _epoch,_hex
from scripts.lantmateriet_reader_head_anchor import HeadAnchor,require_distinct,witness_genesis
from scripts.lantmateriet_durable_remote_anchor import RemoteJournal,MAX_JOURNAL_CALLS
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_own,_pub,_state,REQUEST,RESPONSE

DOMAIN=b"skog/synthetic-remote-anchor/observation/v1\x00"
WINDOW=30
MAX_OBSERVATIONS=1024
CLASSIFICATIONS=frozenset({
    "APPLIED_RECEIPT_HOLD","MATCH_RECEIPT_HOLD","CONFLICT_RECEIPT_HOLD",
    "HISTORICAL_RECEIPT_HOLD","AFTER_WITHOUT_RECEIPT_HOLD",
    "BEFORE_UNCERTAIN_HOLD","NO_SERVICE_RECORD_HOLD","UNRELATED_PENDING_HOLD",
    "NONCE_MISMATCH_HOLD","DIVERGENT_HOLD",
})


@dataclass(frozen=True)
class ObservationChallenge:
    scope:str
    client_journal_id:str
    service_journal_id:str
    request_sha256:str
    nonce:str
    issued_at:int
    expires_at:int


def _challenge(q,now):
    if (type(q) is not ObservationChallenge
            or not all(_hex(v,64) for v in (q.scope,q.client_journal_id,q.service_journal_id,q.request_sha256))
            or len({q.scope,q.client_journal_id,q.service_journal_id})!=3
            or not _hex(q.nonce,32) or not _epoch(q.issued_at) or not _epoch(q.expires_at)
            or not 0<q.expires_at-q.issued_at<=WINDOW or not _epoch(now)
            or not q.issued_at<=now<q.expires_at):
        raise ActivationRejected("invalid observation challenge or freshness")
    return _hash(_canonical(asdict(q)))


def _history(j,db):
    # scan validates the complete bounded request/receipt ledger and signatures.
    status=j.scan(db)
    rows=db.execute("SELECT seq,phase,frame,observed FROM event ORDER BY seq LIMIT ?",
                    (2*MAX_JOURNAL_CALLS+1,)).fetchall()
    if len(rows)!=status[0]:
        raise ActivationRejected("journal changed during observation")
    digest=_hash(_canonical({"binding":_hash(j.binding),"events":[
        [seq,phase,_hash(raw),at] for seq,phase,raw,at in rows]}))
    return status,rows,digest


def _classify(body,raw,service_rows,service_pending,service_state,current,genesis,client_pub,server_pub):
    receipt=None
    matching=None
    nonce_match=False
    for i,(_,phase,frame,_) in enumerate(service_rows):
        if phase!="REQUEST":
            continue
        r=_open(frame,client_pub,REQUEST)
        if r["nonce"]!=body["nonce"]:
            continue
        nonce_match=True
        if frame!=raw:
            break
        matching=frame
        if i+1<len(service_rows) and service_rows[i+1][1]=="RECEIPT":
            receipt=service_rows[i+1][2]
        break
    before=_state(body["before"])
    after=None if body["after"] is None else _state(body["after"])
    if nonce_match and matching is None:
        return "NONCE_MISMATCH_HOLD",None
    # Without a pending service request the latest signed receipt (or empty
    # genesis) must agree with the anchor. A pending action can straddle only
    # its exact before/after state in the trusted local fixture.
    if service_pending is None:
        if current!=(service_state if service_state is not None else genesis):
            return "DIVERGENT_HOLD",receipt
    else:
        p=service_pending[1]
        baseline=service_state if service_state is not None else genesis
        pbefore=_state(p["before"])
        pafter=None if p["after"] is None else _state(p["after"])
        # A conflicting request could be pending before conflict receipt;
        # that never grants an inference of committed success.
        allowed=(baseline,pafter) if pbefore==baseline and pafter is not None else (baseline,)
        if current not in allowed:
            return "DIVERGENT_HOLD",receipt
        if service_pending[0]!=raw:
            return "UNRELATED_PENDING_HOLD",receipt
    if receipt is not None:
        r=_open(receipt,server_pub,RESPONSE)
        if current!=_state(r["state"]):
            return "HISTORICAL_RECEIPT_HOLD",receipt
        return r["result"]+"_RECEIPT_HOLD",receipt
    if matching is not None:
        if after is not None and current==after:
            return "AFTER_WITHOUT_RECEIPT_HOLD",None
        if current==before:
            return "BEFORE_UNCERTAIN_HOLD",None
        return "DIVERGENT_HOLD",None
    # Absence never proves non-dispatch or noncommit.
    return ("NO_SERVICE_RECORD_HOLD" if current==before else "DIVERGENT_HOLD"),None


@contextmanager
def locked_pending_observation(q,*,binding,client_path,service_path,anchor_path,client_key,server_key,
                    observer_key,clock):
    """One local read-only snapshot and signed diagnostic; no mutation/release."""
    _pub(client_key)
    _pub(server_key)
    if len({client_key,server_key,_own(observer_key)})!=3:
        raise ActivationRejected("independent observation authority required")
    start=clock()
    challenge_sha=_challenge(q,start)
    if q.scope!=_hash(binding):
        raise ActivationRejected("observation scope mismatch")
    require_distinct(client_path,service_path,anchor_path)
    common=dict(scope=q.scope,client_key=client_key,server_key=server_key,observation_only=True)
    with ExitStack() as stack:
        a=HeadAnchor(anchor_path,binding,observation_only=True)
        stack.callback(a.close)
        s=RemoteJournal(service_path,role="SERVICE",journal_id=q.service_journal_id,**common)
        stack.callback(s.close)
        c=RemoteJournal(client_path,role="CLIENT",journal_id=q.client_journal_id,**common)
        stack.callback(c.close)
        with a.transaction() as ad,s.transaction() as sd,c.transaction() as cd:
            current=a.scan(ad)
            cs,_,ch=_history(c,cd)
            ss,srows,sh=_history(s,sd)
            if cs[3] is None or _hash(cs[3][0])!=q.request_sha256:
                raise ActivationRejected("no exact pending client request")
            raw,body=cs[3]
            classification,receipt=_classify(body,raw,srows,ss[3],ss[4],current,
                                             (0,witness_genesis(binding)),c.client,c.server)
            now=clock()
            _challenge(q,now)
            if now<max(start,cs[2],ss[2]):
                raise ActivationRejected("observation clock regressed")
            yield _frame({"challenge_sha256":challenge_sha,"scope":q.scope,
                           "observer":_hash(_own(observer_key)),"client":_hash(client_key),
                           "service":_hash(server_key),"nonce":q.nonce,"issued":now,
                           "request_sha256":q.request_sha256,"client_history_sha256":ch,
                           "service_history_sha256":sh,"client_events":cs[0],"service_events":ss[0],
                           "service_receipt_sha256":None if receipt is None else _hash(receipt),
                           "anchor":list(current),"classification":classification,
                           "hold":True,"release_authorized":False,"deletion_authorized":False},
                          observer_key,DOMAIN)


def observe_pending(q,**kwargs):
    """One local read-only snapshot; release local locks after signing."""
    with locked_pending_observation(q,**kwargs) as frame:
        return frame


class ObservationVerifier:
    """Pinned independent observer; same-instance replay deny, no authority."""
    def __init__(self,*,observer_key,client_key,server_key,clock):
        _pub(observer_key)
        _pub(client_key)
        _pub(server_key)
        if len({observer_key,client_key,server_key})!=3:
            raise ActivationRejected("independent observation authority required")
        self.key=_pub(observer_key)
        _pub(client_key)
        _pub(server_key)
        self.observer,self.client,self.service=map(_hash,(observer_key,client_key,server_key))
        self.clock=clock
        self.nonces=set()
        self.last=0
        self.lock=Lock()

    def verify(self,q,raw):
        with self.lock:
            now=self.clock()
            digest=_challenge(q,now)
            r=_open(raw,self.key,DOMAIN)
            if (now<self.last or q.nonce in self.nonces or len(self.nonces)>=MAX_OBSERVATIONS
                    or set(r)!={"challenge_sha256","scope","observer","client","service","nonce","issued",
                                "request_sha256","client_history_sha256","service_history_sha256",
                                "client_events","service_events","service_receipt_sha256","anchor",
                                "classification","hold","release_authorized","deletion_authorized"}
                    or r["challenge_sha256"]!=digest or r["scope"]!=q.scope or r["nonce"]!=q.nonce
                    or r["request_sha256"]!=q.request_sha256 or r["observer"]!=self.observer
                    or r["client"]!=self.client or r["service"]!=self.service
                    or not _epoch(r["issued"]) or not q.issued_at<=r["issued"]<=now
                    or not _hex(r["client_history_sha256"],64) or not _hex(r["service_history_sha256"],64)
                    or type(r["client_events"]) is not int or not 1<=r["client_events"]<=2*MAX_JOURNAL_CALLS
                    or r["client_events"]%2!=1 or type(r["service_events"]) is not int
                    or not 0<=r["service_events"]<=2*MAX_JOURNAL_CALLS
                    or (r["service_receipt_sha256"] is not None and not _hex(r["service_receipt_sha256"],64))
                    or type(r["classification"]) is not str or r["classification"] not in CLASSIFICATIONS or r["hold"] is not True
                    or r["release_authorized"] is not False or r["deletion_authorized"] is not False):
                raise ActivationRejected("invalid signed HOLD diagnostic")
            _state(r["anchor"])
            if r["classification"] in ("APPLIED_RECEIPT_HOLD","MATCH_RECEIPT_HOLD",
                                       "CONFLICT_RECEIPT_HOLD","HISTORICAL_RECEIPT_HOLD"):
                if r["service_receipt_sha256"] is None:
                    raise ActivationRejected("missing receipt evidence")
            self.nonces.add(q.nonce)
            self.last=now
            return r
