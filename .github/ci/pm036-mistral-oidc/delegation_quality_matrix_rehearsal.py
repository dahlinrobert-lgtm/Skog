"""Public synthetic study only. Reuse existing evaluation and comparison; no routing."""
from dataclasses import dataclass
import hashlib
import json

import project_manager_ai_evaluation as evaluation
import project_manager_ai_qualification as qualification
import project_manager_ai_evidence as evidence
from project_manager_ai_comparison import Candidate, compare

LANES = (("snapshot-advice", ("practice-01", "practice-05", "practice-08")),
         ("review-advice", ("practice-04", "practice-06", "practice-07")))
RETAIN_COMPUTE = ("practice-02", "practice-03")
MODELS = ("fixture/mock-chatgpt", "fixture/mock-mistral")
PHASES = ("model", "review", "rework")
MEASURES = ("input_tokens", "output_tokens", "cost_micros", "elapsed_ms")
PACKET = {"case_id", "answer", "reviewer", "checks", "independent", "incident", "phases"}
CASES = {c.case_id: c for c in evaluation.CASES}


def pin(domain, value):
    return hashlib.sha256(json.dumps({"domain": domain, "value": value},
                                     sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                     allow_nan=False).encode("ascii")).hexdigest()


def manifest_pin():
    # The fixed study covers the previous public practice pool, not hidden exams.
    return pin("pm036-matrix-study-v1", dict(lanes=LANES, retained=RETAIN_COMPUTE,
        models=MODELS, phases=PHASES, measures=MEASURES, rubric=evaluation.RUBRIC,
        cases=[(c.case_id,c.domain,c.prompt,c.expected,c.critical_fields)
               for c in evaluation.CASES], currency="EUR", token_cap=10000, cost_cap=10000,
        source_commit="a"*40, reviewer="fixture/independent", owner="fixture/owner"))


def require(condition, reason):
    if not condition:
        raise evidence.LedgerError(reason)


def plan(lane, model, retained_pin):
    require(type(retained_pin) is str and retained_pin == manifest_pin(), "study pin mismatch")
    require(type(lane) is str and lane in dict(LANES) and type(model) is str and model in MODELS,
            "unplanned lane or model")
    cases = tuple(qualification.CaseSpec(cid,
        pin("pm036-matrix-input-v1", CASES[cid].prompt),
        pin("pm036-matrix-rubric-v1", (evaluation.RUBRIC, CASES[cid].expected,
                                     CASES[cid].critical_fields, retained_pin)))
        for cid in dict(LANES)[lane])
    return qualification.Plan("pm036-matrix-"+lane+"-"+model.split("/")[-1],
        model, lane, 0, 1, "a"*40, "fixture/independent", "fixture/owner",
        cases, 10000, 10000, "EUR")


def _amount(v):
    return v is None or (type(v) is int and 0 <= v <= 10**9)


def _metrics(phases):
    require(type(phases) is dict and set(phases) == set(PHASES), "phase schema")
    require(all(type(p) is dict and set(p) == set(MEASURES)
                and all(_amount(v) for v in p.values()) for p in phases.values()),
            "phase measurements")
    # Explicit null propagates, including unknown review or rework. Durations
    # are sums of fixture phase effort, not a measured parallel wall clock.
    return {k: (None if any(phases[p][k] is None for p in PHASES)
                else sum(phases[p][k] for p in PHASES)) for k in MEASURES}


def _bounded_answer(answer):
    return (type(answer) is dict and len(answer) <= 8
            and all(type(k) is str and 0 < len(k) <= 64
                    and (v is None or type(v) is bool
                         or (type(v) is int and abs(v) <= 10**9)
                         or (type(v) is str and len(v) <= 128))
                    for k,v in answer.items()))


def candidate(p, packets, retained_pin):
    # Reconstruct the exact fixed plan; a different scope/commit/rubric is not
    # equivalent even if the caller produces a self-consistent new hash.
    require(type(p) is qualification.Plan and p == plan(p.scope,p.model_id,retained_pin),
            "unplanned round")
    require(type(packets) is tuple and len(packets) <= len(p.cases), "bounded packet sequence")
    ppin = qualification.plan_sha256(p)
    rows, head = qualification.preregister(p, ppin)
    for i, packet in enumerate(packets):
        require(type(packet) is dict and set(packet) == PACKET, "packet schema")
        item = p.cases[i]
        require(packet["case_id"] == item.case_id and packet["reviewer"] == p.reviewer_id
                and type(packet["independent"]) is bool and type(packet["incident"]) is bool
                and _bounded_answer(packet["answer"]), "packet binding or answer")
        require(type(packet["checks"]) is dict and set(packet["checks"]) == set(evaluation.RUBRIC)
                and all(type(v) is bool for v in packet["checks"].values()), "review checks")
        assessment = evaluation.assess(item.case_id, packet["answer"],
            reviewer_checks=packet["checks"], independent=packet["independent"],
            critical_incident=packet["incident"])
        outcome = {"passed_practice":"passed", "critical_hold":"critical",
                   "failed":"failed"}.get(assessment.status, "disputed")
        totals = _metrics(packet["phases"])
        metrics = None
        if any(v is not None for v in totals.values()):
            metrics = dict(totals, currency="EUR" if totals["cost_micros"] is not None else None,
                evidence_sha256=pin("pm036-matrix-mock-usage-v1", (ppin,item.case_id,packet["phases"])))
        payload = dict(event_id="review-"+str(i), case_id=item.case_id,
            case_sha256=hashlib.sha256(rows[i]).hexdigest(), reviewer_id=p.reviewer_id,
            independent=packet["independent"], outcome=outcome,
            output_sha256=pin("pm036-matrix-mock-answer-v1", (item.case_id,packet["answer"])),
            evidence_sha256=pin("pm036-matrix-mock-review-v1", (ppin,packet)),
            metrics=metrics)
        rows, head = evidence.append(rows, head, "review", payload)
        # Existing ledger denies any review after a critical incident.
    return Candidate(p,ppin,rows,head)


@dataclass(frozen=True)
class Matrix:
    status: str
    lanes: tuple
    retained_compute: tuple = RETAIN_COMPUTE
    actual_model_measured: bool = False
    actual_usage_verified: bool = False
    dispatch_allowed: bool = False
    routing_allowed: bool = False
    promotion_evidence: bool = False


def assess_matrix(packets, retained_pin):
    """Fixed two lanes, both models, no selected real model or global ranking."""
    require(type(packets) is dict and set(packets) == set(dict(LANES)), "matrix coverage")
    results = []
    for lane, _ in LANES:
        pair = packets[lane]
        require(type(pair) is dict and set(pair) == set(MODELS), "model coverage")
        left, right = (candidate(plan(lane,m,retained_pin),pair[m],retained_pin) for m in MODELS)
        results.append((lane,compare(left,right)))
    states = {r.status for _,r in results}
    if "critical_hold" in states:
        status = "critical_hold"
    elif not states <= {"equal_observed_resources","resource_dominance","resource_tradeoff"}:
        status = "comparison_hold"
    else:
        status = "fixture_matrix_only"
    return Matrix(status,tuple(results))
