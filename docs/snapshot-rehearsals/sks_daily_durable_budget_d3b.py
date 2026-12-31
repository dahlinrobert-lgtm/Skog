"""Local synthetic-only shared reservation journal. No transport or dispatch."""
from dataclasses import asdict, dataclass
import hashlib
import json
import os

import sks_daily_request_budget_f2 as f2
import sks_daily_route_policy_f1 as f1
from sks_samrad_national_ledger_d3 import _connection
from sks_daily_semantic_parity_f3 import Hold, need

FORMAT = "sks-fixture-budget-ledger-v1"
MAX_EVENTS = 512
MAX_EVENT_BYTES = 16 * 1024


@dataclass(frozen=True)
class Anchor:
    limits: f2.Limits
    seq: int
    sha256: str


@dataclass(frozen=True)
class Intent:
    context: f1.Context
    routes: tuple
    observations: tuple
    request: f2.Request
    now: int
    window_start: int
    window_end: int
    already_committed: bool = False
    provider_hold: bool = False
    prior_keys: tuple = ()


@dataclass(frozen=True)
class Receipt:
    status: str
    reason: str
    anchor: Anchor
    journal: tuple
    production_authorized: bool = False
    dispatch_authorized: bool = False
    snapshot_written: bool = False


def _json(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":"),
                      allow_nan=False).encode("ascii")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def genesis(limits):
    need(type(limits) is f2.Limits and all(f2.positive(v) for v in asdict(limits).values())
         and limits.minute <= limits.hour <= limits.day
         and limits.product_day <= limits.day and limits.product_day_bytes <= limits.day_bytes,
         "limits")
    return Anchor(limits,0,_sha(_json([FORMAT,asdict(limits)])))


def create(path, *, limits):
    """Exclusive NEW disposable DB; never reset an existing budget."""
    anchor=genesis(limits)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    with _connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("CREATE TABLE pointer(id INTEGER PRIMARY KEY CHECK(id=1), "
                  "limits BLOB NOT NULL, seq INTEGER NOT NULL, tip TEXT NOT NULL)")
        c.execute("CREATE TABLE reservations(seq INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, "
                  "event BLOB NOT NULL, previous TEXT NOT NULL, tip TEXT UNIQUE NOT NULL)")
        c.execute("INSERT INTO pointer VALUES(1,?,?,?)",
                  (_json(asdict(limits)),0,anchor.sha256))
        c.commit()
    return anchor


def _evaluate(intent,limits,journal):
    need(type(intent) is Intent,"intent")
    return f2.reserve(intent.context,intent.routes,intent.observations,limits,journal,
                      intent.request,now=intent.now,window_start=intent.window_start,
                      window_end=intent.window_end,already_committed=intent.already_committed,
                      provider_hold=intent.provider_hold)


def _linked(intent,history):
    # Reservation linkage only; an asserted outcome is not authenticated source evidence.
    if (type(intent.prior_keys) is not tuple
            or len(intent.prior_keys)!=len(intent.observations)
            or not all(f1.token(k) for k in intent.prior_keys)
            or len(set(intent.prior_keys))!=len(intent.prior_keys)):
        return False
    by_key={i.request.key:i for i in history}
    for pos,(key,obs) in enumerate(zip(intent.prior_keys,intent.observations)):
        prior=by_key.get(key)
        if (prior is None or prior.context!=intent.context or prior.routes!=intent.routes
                or prior.request.route!=obs.route
                or prior.observations!=intent.observations[:pos]
                or prior.prior_keys!=intent.prior_keys[:pos]):
            return False
    return True


def _encode(intent):
    raw=_json(asdict(intent))
    need(0<len(raw)<=MAX_EVENT_BYTES,"event_size")
    return raw


def _decode(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_EVENT_BYTES,"event_size")
    try:
        p=json.loads(raw)
        need(type(p) is dict and _json(p)==raw,"canonical_event")
        context=p["context"]
        context["layers"]=tuple(context["layers"])
        p["context"]=f1.Context(**context)
        p["routes"]=tuple(f1.Route(**route) for route in p["routes"])
        need(all(obs["receipt"] is None for obs in p["observations"]),"unexpected_receipt")
        p["observations"]=tuple(f1.Observation(**obs) for obs in p["observations"])
        p["request"]=f2.Request(**p["request"])
        p["prior_keys"]=tuple(p["prior_keys"])
        intent=Intent(**p)
        need(_encode(intent)==raw,"event_shape")
        return intent
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
        raise Hold("event_decode") from None


def _advance(anchor,raw):
    return Anchor(anchor.limits,anchor.seq+1,
                  _sha(_json([FORMAT,anchor.seq+1,anchor.sha256,_sha(raw)])))


def _audit(c,trusted,*,recover_intent=None):
    """Exact retained anchor; optional recovery permits only one exact pending event."""
    need(type(trusted) is Anchor and type(trusted.seq) is int
         and 0<=trusted.seq<=MAX_EVENTS,"anchor")
    anchor=genesis(trusted.limits)
    if trusted.seq==0:
        need(anchor==trusted,"trusted_prefix")
    pointer=c.execute("SELECT id,limits,seq,tip FROM pointer LIMIT 2").fetchall()
    n=c.execute("SELECT count(*) FROM reservations").fetchone()[0]
    need(n<=MAX_EVENTS and (n==trusted.seq or
         (recover_intent is not None and n==trusted.seq+1)),"membership_or_stale_anchor")
    sizes=c.execute("SELECT seq,length(event) FROM reservations ORDER BY seq LIMIT ?",
                    (MAX_EVENTS+1,)).fetchall()
    need(len(sizes)==n and all(0<size<=MAX_EVENT_BYTES for _,size in sizes),"event_size")
    journal=()
    history=()
    rows=c.execute("SELECT seq,key,event,previous,tip FROM reservations ORDER BY seq LIMIT ?",
                   (MAX_EVENTS+1,)).fetchall()
    for seq,key,raw,previous,tip in rows:
        need(seq==anchor.seq+1 and previous==anchor.sha256,"chain")
        intent=_decode(raw)
        need(intent.request.key==key,"key_binding")
        result=_evaluate(intent,anchor.limits,journal)
        need(result.status=="RESERVED_FIXTURE_ONLY" and _linked(intent,history),"replay_policy")
        history+=(intent,)
        journal=result.journal
        anchor=_advance(anchor,raw)
        need(anchor.sha256==tip,"tip_binding")
        if anchor.seq==trusted.seq:
            need(anchor==trusted,"trusted_prefix")
        if anchor.seq>trusted.seq:
            need(recover_intent is not None and raw==_encode(recover_intent),
                 "ambiguous_recovery")
    need(pointer==[(1,_json(asdict(anchor.limits)),anchor.seq,anchor.sha256)],
         "pointer_binding")
    return anchor,journal,history


def audit(path,anchor):
    """No mutation of logical state; SQLite may recover its own crash journal."""
    with _connection(path) as c:
        c.execute("BEGIN")
        actual,journal,_=_audit(c,anchor)
        c.rollback()
        return Receipt("AUDITED_FIXTURE_ONLY","exact_anchor",actual,journal)


def reserve(path,anchor,intent,*,fault=None):
    """Reserve before hypothetical dispatch; never refund or actually dispatch."""
    with _connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        actual,journal,history=_audit(c,anchor)
        if actual.seq>=MAX_EVENTS:
            c.rollback()
            return Receipt("HOLD","ledger_capacity",actual,journal)
        result=_evaluate(intent,anchor.limits,journal)
        if result.status!="RESERVED_FIXTURE_ONLY":
            c.rollback()
            return Receipt("HOLD",result.reason,actual,journal)
        if not _linked(intent,history):
            c.rollback()
            return Receipt("HOLD","prior_reservation_missing",actual,journal)
        raw=_encode(intent)
        need(_decode(raw)==intent,"event_roundtrip")
        next_anchor=_advance(anchor,raw)
        c.execute("INSERT INTO reservations VALUES(?,?,?,?,?)",
                  (next_anchor.seq,intent.request.key,raw,anchor.sha256,next_anchor.sha256))
        if fault is not None:
            fault("after_insert")
        changed=c.execute("UPDATE pointer SET seq=?,tip=? WHERE id=1 AND limits=? AND seq=? AND tip=?",
                          (next_anchor.seq,next_anchor.sha256,_json(asdict(anchor.limits)),
                           anchor.seq,anchor.sha256)).rowcount
        need(changed==1,"cas_lost")
        verified,checked,_=_audit(c,next_anchor)
        need(verified==next_anchor and checked==result.journal,"staged_readback")
        if fault is not None:
            fault("before_commit")
        c.commit()
        if fault is not None:
            fault("after_commit")
    readback=audit(path,next_anchor)
    need(readback.journal==result.journal,"committed_readback")
    return Receipt("RESERVED_FIXTURE_ONLY","reserved",next_anchor,readback.journal)


def reconcile(path,previous,intent):
    """After ambiguous commit, inspect exact pending intent, never retry or refund."""
    need(type(intent) is Intent,"intent")
    with _connection(path) as c:
        c.execute("BEGIN")
        actual,journal,_=_audit(c,previous,recover_intent=intent)
        c.rollback()
    return Receipt("NOT_RESERVED_FIXTURE_ONLY" if actual==previous else
                   "ALREADY_RESERVED_FIXTURE_ONLY","reconciled_no_dispatch",actual,journal)
