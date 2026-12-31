"""Synthetic historical reservation proof and conservative snapshot projection."""
from dataclasses import asdict, dataclass

import sks_daily_durable_budget_d3b as budget
import sks_daily_request_budget_f2 as f2
import sks_daily_route_policy_f1 as f1
import sks_samrad_composed_fixture_d3c as composed
import sks_samrad_national_ledger_d3 as snapshots
import sks_samrad_national_checkpoint_d2 as d2
import sks_samrad_national_delta_d1 as d1
from sks_daily_semantic_parity_f3 import Hold,need

FORMAT="sks-historical-membership-fixture-v1"
FAILURES=("PARTIAL","FAILED","DENIED","RATE_LIMIT","UNKNOWN","INVALID","OVERSIZE")


@dataclass(frozen=True)
class Membership:
    anchor: budget.Anchor
    charged: bool
    ordinal: int | None
    dispatch_authorized: bool=False


@dataclass(frozen=True)
class Failure:
    key: str
    context: f1.Context
    reason: str
    observed_at: int
    received_bytes: int | None=None


@dataclass(frozen=True)
class View:
    status: str
    requested_day: str
    observed_day: str | None
    counts: tuple | None
    stale: bool
    baseline_only: bool
    # Internal fixture counts only, never events or legal removals.
    change_counts: tuple | None
    budget_anchor: budget.Anchor
    snapshot_anchor: snapshots.Anchor
    production_authorized: bool=False
    dispatch_authorized: bool=False
    publication_authorized: bool=False


def membership(path,plan,pin,current):
    """Prove exact reservation at original next ordinal under externally retained new anchor."""
    composed._pin(plan,pin)
    before=plan.budget_before
    budget.genesis(before.limits)
    need(type(before.seq) is int and 0<=before.seq<=budget.MAX_EVENTS
         and d1.digest_ok(before.sha256),"historical_anchor")
    need(type(current) is budget.Anchor and type(current.seq) is int
         and current.seq>=before.seq and current.limits==before.limits,"budget_anchor")
    with snapshots._connection(path) as db:
        db.execute("BEGIN")
        actual,_,history=budget._audit(db,current)
        prefix=budget.genesis(current.limits)
        for previous in history[:before.seq]:
            prefix=budget._advance(prefix,budget._encode(previous))
        need(prefix==before,"historical_prefix")
        if actual.seq==before.seq:
            result=Membership(actual,False,None)
        else:
            # Never search for key alone, silently rebase, or accept a later matching retry.
            need(budget._encode(history[before.seq])==budget._encode(plan.intent),
                 "historical_intent")
            result=Membership(actual,True,before.seq+1)
        db.rollback()
        return result


def evidence_pin(plan,pin,evidence):
    composed._pin(plan,pin)
    if type(evidence) is composed.Complete:
        composed._complete(plan,evidence)
        kind="complete"
    else:
        need(type(evidence) is Failure and evidence.key==plan.intent.request.key
             and evidence.context==plan.intent.context and type(evidence.reason) is str
             and evidence.reason in FAILURES and f2.tick(evidence.observed_at)
             and evidence.observed_at>=plan.intent.now
             and (evidence.received_bytes is None or f2.tick(evidence.received_bytes)),
             "failure_evidence")
        if evidence.received_bytes is not None:
            need((evidence.received_bytes>plan.intent.request.max_bytes)
                 ==(evidence.reason=="OVERSIZE"),"failure_bytes")
        else:
            need(evidence.reason!="OVERSIZE","failure_bytes")
        kind="failure"
    return composed._hash([FORMAT,pin,kind,asdict(evidence)])


def _check_evidence(plan,pin,evidence,proof,control):
    need(d1.digest_ok(proof) and evidence_pin(plan,pin,evidence)==proof,"evidence_pin")
    if type(evidence) is Failure:
        need(evidence.observed_at<=control.now,"failure_clock")


def finish(control_path,budget_path,snapshot_path,control,plan,pin,current,evidence,proof,
           *,fault=None):
    """Only exact complete pinned evidence can finish after unrelated budget progress."""
    composed._pin(plan,pin)
    need(type(evidence) is composed.Complete,"complete_required")
    with composed._gate(control_path,control,plan,reserve=False):
        charged=membership(budget_path,plan,pin,current)
        need(charged.charged,"reservation_required")
        _check_evidence(plan,pin,evidence,proof,control)
        target=composed._complete(plan,evidence)
        result=snapshots.append(snapshot_path,plan.history,plan.snapshot_before,
                                target,plan.target,fault=fault)
        return composed.Result("COMMITTED_FIXTURE_ONLY",charged.anchor,result.anchor)


def project(control_path,budget_path,snapshot_path,control,plan,pin,current,
            *,evidence=None,proof=None):
    """Logical readback: exact target or last good only. No actual publish/write."""
    composed._pin(plan,pin)
    with snapshots._connection(control_path) as db:
        db.execute("BEGIN IMMEDIATE")
        composed._audit_control(db,control)
        charged=membership(budget_path,plan,pin,current)
        if evidence is not None:
            need(charged.charged,"evidence_without_reservation")
            _check_evidence(plan,pin,evidence,proof,control)
        else:
            need(proof is None,"unexpected_evidence_pin")
        try:
            state=snapshots.audit(snapshot_path,plan.history,plan.snapshot_before)
            committed=False
        except Hold:
            state=snapshots.audit(snapshot_path,plan.history+(plan.target,),plan.snapshot_before)
            need(charged.charged,"snapshot_without_reservation")
            committed=True
        latest=state.latest
        day=latest.context.delivery_day if latest is not None else None
        counts=latest.counts if latest is not None else None
        changes=None
        baseline=False
        stale=True
        if committed:
            need(type(evidence) is not Failure,"contradictory_failure")
            if evidence is None:
                status="COMMITTED_UNCONFIRMED_FIXTURE_ONLY"
            else:
                target=composed._complete(plan,evidence)
                need(target==latest,"complete_membership")
                status="COMPLETE_FIXTURE_ONLY"
                stale=False
                baseline=not plan.history
                if not baseline:
                    # Audit validated every historical member. Reconstruct prior state
                    # from the exact prefix via read transaction, not a mutable latest.
                    with snapshots._connection(snapshot_path) as sc:
                        sc.execute("BEGIN")
                        exact=snapshots._audit(sc,plan.history+(plan.target,),plan.snapshot_before)
                        need(exact==state,"snapshot_readback")
                        rows=sc.execute("SELECT kind,blob_sha FROM ledger ORDER BY seq LIMIT ?",
                                        (len(plan.history),)).fetchall()
                        entries=tuple(d2.Entry(kind,sc.execute("SELECT payload FROM blobs WHERE sha=?",
                                                              (sha,)).fetchone()[0])
                                      for kind,sha in rows)
                        prior=d2.restore(entries,plan.history,len(plan.history)-1)
                        sc.rollback()
                    delta=d2.guarded_plan(prior,latest)
                    changes=(len(delta.added),len(delta.updated),len(delta.absent_from_snapshot))
        elif latest is None:
            status="NO_BASELINE_FIXTURE_ONLY"
        elif type(evidence) is Failure:
            status="STALE_FAILED_FIXTURE_ONLY"
        elif charged.charged:
            status="STALE_PENDING_FIXTURE_ONLY"
        else:
            status="STALE_NOT_STARTED_FIXTURE_ONLY"
        db.rollback()
        return View(status,plan.target.day,day,counts,stale,baseline,changes,
                    charged.anchor,state.anchor)
