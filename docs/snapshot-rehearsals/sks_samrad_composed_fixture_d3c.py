"""Synthetic composition only. No transport, real custody, scheduler or publication."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import os

import sks_daily_durable_budget_d3b as budget
import sks_daily_request_budget_f2 as f2
import sks_daily_route_policy_f1 as f1
import sks_samrad_national_ledger_d3 as snapshots
import sks_samrad_national_checkpoint_d2 as d2
import sks_samrad_national_delta_d1 as d1
import sks_daily_semantic_parity_f3 as f3
from sks_daily_semantic_parity_f3 import Hold, need

MAX_CONTROL_EVENTS=512
FORMAT="sks-composition-fixture-v1"


@dataclass(frozen=True)
class Control:
    start: int
    end: int
    seq: int
    now: int
    stopped: bool
    sha256: str


@dataclass(frozen=True)
class Plan:
    budget_before: budget.Anchor
    snapshot_before: snapshots.Anchor
    history: tuple
    intent: budget.Intent
    target: d2.Witness


@dataclass(frozen=True)
class Complete:
    key: str
    delivery: f3.Delivery
    receipt: f1.Receipt
    original_sha256: str
    received_bytes: int


@dataclass(frozen=True)
class Result:
    status: str
    budget_anchor: budget.Anchor
    snapshot_anchor: snapshots.Anchor
    production_authorized: bool=False
    dispatch_authorized: bool=False
    publication_authorized: bool=False


def _hash(value):
    return budget._sha(budget._json(value))


def genesis(start,end):
    need(f2.tick(start) and f2.tick(end) and 0<end-start<=86400,"window")
    return Control(start,end,0,start,False,_hash([FORMAT,start,end]))


def create_control(path,start,end):
    anchor=genesis(start,end)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.close(fd)
    with snapshots._connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("CREATE TABLE control(seq INTEGER PRIMARY KEY, now INTEGER NOT NULL, "
                  "stop INTEGER NOT NULL, previous TEXT NOT NULL, tip TEXT NOT NULL)")
        c.execute("CREATE TABLE config(id INTEGER PRIMARY KEY CHECK(id=1), "
                  "start INTEGER NOT NULL, end INTEGER NOT NULL)")
        c.execute("INSERT INTO config VALUES(1,?,?)",(start,end))
        c.commit()
    return anchor


def _next(prior,now,stop):
    need(f2.tick(now) and now>=prior.now and type(stop) is bool
         and (stop or prior.start<=now<prior.end)
         and (not prior.stopped or stop),"control_stop_or_clock")
    return Control(prior.start,prior.end,prior.seq+1,now,prior.stopped or stop,
                   _hash([FORMAT,prior.sha256,prior.seq+1,now,stop]))


def _audit_control(c,expected):
    need(type(expected) is Control and type(expected.seq) is int
         and 0<=expected.seq<=MAX_CONTROL_EVENTS and f2.tick(expected.now)
         and type(expected.stopped) is bool and d1.digest_ok(expected.sha256),"control_anchor")
    current=genesis(expected.start,expected.end)
    need(c.execute("SELECT id,start,end FROM config LIMIT 2").fetchall()
         ==[(1,expected.start,expected.end)],"control_config")
    need(c.execute("SELECT count(*) FROM control").fetchone()[0]==expected.seq,
         "control_membership")
    for seq,now,stop,previous,tip in c.execute(
            "SELECT seq,now,stop,previous,tip FROM control ORDER BY seq LIMIT ?",
            (MAX_CONTROL_EVENTS+1,)):
        need(type(stop) is int and stop in (0,1) and seq==current.seq+1
             and previous==current.sha256,"control_chain")
        current=_next(current,now,bool(stop))
        need(current.sha256==tip,"control_tip")
    need(current==expected,"control_anchor")
    return current


def record_control(path,expected,*,now,stop):
    """Persist monotonic fixture time and one-way global stop; no clearing/rollover."""
    with snapshots._connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        actual=_audit_control(c,expected)
        need(actual.seq<MAX_CONTROL_EVENTS,"control_capacity")
        target=_next(actual,now,stop)
        c.execute("INSERT INTO control VALUES(?,?,?,?,?)",
                  (target.seq,now,int(stop),actual.sha256,target.sha256))
        _audit_control(c,target)
        c.commit()
    with snapshots._connection(path) as c:
        c.execute("BEGIN")
        _audit_control(c,target)
        c.rollback()
    return target


def plan_pin(plan):
    need(type(plan) is Plan and type(plan.budget_before) is budget.Anchor
         and type(plan.snapshot_before) is snapshots.Anchor
         and type(plan.intent) is budget.Intent and type(plan.history) is tuple
         and plan.snapshot_before.seq==len(plan.history),"plan")
    d2._check_witnesses(plan.history+(plan.target,))
    i=plan.intent
    need(d1.context_ok(i.context) and f2.valid_request(i.request)
         and i.request.product=="samrad" and i.request.route=="ZIP"
         and i.observations==() and i.prior_keys==()
         and i.already_committed is False and i.provider_hold is False
         and i.context.delivery_day==plan.target.day,"zip_only_plan")
    need(f2.tick(i.now) and i.now==i.request.at and f2.tick(i.window_start)
         and f2.tick(i.window_end) and 0<i.window_end-i.window_start<=86400
         and i.window_start<=i.now<i.window_end
         and i.request.timeout<=i.window_end-i.now,"plan_window")
    return _hash([FORMAT,asdict(plan)])


def _pin(plan,pin):
    need(d1.digest_ok(pin) and plan_pin(plan)==pin,"independent_plan_pin")


@contextmanager
def _gate(path,control,plan,*,reserve):
    # Hold the control lock while cooperating writers perform one local fixture step.
    # No distributed transaction or actual provider time/stop authentication.
    with snapshots._connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        actual=_audit_control(c,control)
        i=plan.intent
        need(actual.seq>0 and not actual.stopped
             and (actual.start,actual.end)==(i.window_start,i.window_end)
             and actual.start<=actual.now<actual.end
             and i.now<=actual.now<=i.now+i.request.timeout,"control_gate")
        if reserve:
            need(actual.now==i.now,"reservation_clock")
        yield
        c.rollback()


def reserve(control_path,budget_path,snapshot_path,control,plan,pin,*,fault=None):
    _pin(plan,pin)
    with _gate(control_path,control,plan,reserve=True):
        snapshots.audit(snapshot_path,plan.history,plan.snapshot_before)
        return budget.reserve(budget_path,plan.budget_before,plan.intent,fault=fault)


def _complete(plan,evidence):
    need(type(evidence) is Complete and evidence.key==plan.intent.request.key
         and f2.positive(evidence.received_bytes)
         and evidence.received_bytes<=plan.intent.request.max_bytes,"delivery_budget")
    need(type(evidence.delivery) is f3.Delivery
         and evidence.delivery.context==plan.intent.context
         and evidence.delivery.route==plan.intent.request.route
         and f1.receipt_ok(evidence.receipt,plan.intent.context),"receipt")
    decision=f1.evaluate(plan.intent.context,plan.intent.routes,
                         (f1.Observation("ZIP","COMPLETE",evidence.receipt),))
    need(decision.status=="CANDIDATE_ONLY","receipt_route")
    target=d1.freeze(evidence.delivery,evidence.original_sha256,
                     original_preserved=evidence.receipt.original_preserved)
    need(target.counts==evidence.receipt.expected_counts
         and d2.Witness(target.context.delivery_day,target.sha256)==plan.target,"target_binding")
    return target


def finish(control_path,budget_path,snapshot_path,control,plan,pin,evidence,*,fault=None):
    _pin(plan,pin)
    with _gate(control_path,control,plan,reserve=False):
        charged=budget.reconcile(budget_path,plan.budget_before,plan.intent)
        need(charged.status=="ALREADY_RESERVED_FIXTURE_ONLY","reservation_required")
        target=_complete(plan,evidence)
        committed=snapshots.append(snapshot_path,plan.history,plan.snapshot_before,target,
                                   plan.target,fault=fault)
        return Result("COMMITTED_FIXTURE_ONLY",charged.anchor,committed.anchor)


def reconcile(control_path,budget_path,snapshot_path,control,plan,pin):
    """Read-only logical recovery. No dispatch, refund, retry, or implicit commit."""
    _pin(plan,pin)
    # Serialize review against cooperating control-gated fixture operations.
    # Stopped/expired control can be audited but cannot authorize a write.
    with snapshots._connection(control_path) as db:
        db.execute("BEGIN IMMEDIATE")
        _audit_control(db,control)
        charged=budget.reconcile(budget_path,plan.budget_before,plan.intent)
        try:
            old=snapshots.audit(snapshot_path,plan.history,plan.snapshot_before)
        except Hold:
            extended=snapshots.audit(snapshot_path,plan.history+(plan.target,),plan.snapshot_before)
            need(charged.status=="ALREADY_RESERVED_FIXTURE_ONLY","snapshot_without_reservation")
            return Result("COMMITTED_FIXTURE_ONLY",charged.anchor,extended.anchor)
        status=("CHARGED_NO_SNAPSHOT_FIXTURE_ONLY" if charged.status=="ALREADY_RESERVED_FIXTURE_ONLY"
                else "NOT_STARTED_FIXTURE_ONLY")
        return Result(status,charged.anchor,old.anchor)
