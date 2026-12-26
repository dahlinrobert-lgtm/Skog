"""Public matched resource-accounting fixture; no prices, telemetry, or routing."""
from dataclasses import dataclass
import hashlib
import json

import project_manager_ai_evaluation as evaluation

CASE = next(c for c in evaluation.CASES if c.case_id == "practice-01")
ARMS = ("solo", "joint")
# Disjoint accounting buckets, not a workflow or permission to run retries.
SLOTS = (
    ("planning", "lead"), ("context", "lead"), ("primary", "lead"),
    ("consultation", "external"), ("integration", "lead"),
    ("verification", "reviewer"), ("lead_rework", "lead"),
    ("external_rework", "external"), ("lead_failed", "lead"),
    ("external_failed", "external"), ("fallback", "lead"), ("tools", "host"),
)
NATIVE = {
    "lead": ("lead_credits",),
    "external": ("external_input_tokens", "external_output_tokens"),
    "reviewer": ("reviewer_credits",),
    "host": ("host_units",),
}
COMMON = ("marginal_eur_micros", "allocated_eur_micros", "effort_ms")
DIMENSIONS = tuple(k for units in NATIVE.values() for k in units) + COMMON + ("wall_ms",)
BOUND = 10**9


def pin(domain, value):
    return hashlib.sha256(json.dumps([domain, value], sort_keys=True,
        separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def manifest_pin():
    return pin("pm036-e2e-study-v1", (ARMS, SLOTS, NATIVE, COMMON, DIMENSIONS,
        CASE.case_id, CASE.prompt, CASE.expected, CASE.critical_fields,
        evaluation.RUBRIC, "fixture-revision-a", "fixture-terms-a",
        "fixture/independent", "fixture-period-a", BOUND))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def amount(v):
    return v is None or (type(v) is int and 0 <= v <= BOUND)


def shape(v, keys):
    return type(v) is dict and set(v) == set(keys)


def review_pin(arm, packet):
    return pin("pm036-e2e-review-v1", (manifest_pin(), arm, packet["answer"],
        packet["rows"], packet["wall_ms"], packet["complete"]))


def _arm(arm, packet, seen):
    require(shape(packet, ("answer", "rows", "wall_ms", "complete", "review")), "packet")
    require(type(packet["complete"]) is bool and amount(packet["wall_ms"]), "completion/time")
    require(type(packet["answer"]) is dict and
        all(type(k) is str and (type(v) in (str, bool, int) or v is None)
            for k, v in packet["answer"].items()) and len(packet["answer"]) <= 8,
        "answer schema")
    require(type(packet["rows"]) is list and len(packet["rows"]) == len(SLOTS), "phase coverage")
    values = {k: [] for k in DIMENSIONS}
    for (phase, actor), row in zip(SLOTS, packet["rows"]):
        require(shape(row, ("phase", "actor", "receipt_id", "usage")) and
            row["phase"] == phase and row["actor"] == actor, "phase binding")
        # A receipt is attributable to one accounting bucket and one arm.
        rid = row["receipt_id"]
        require(type(rid) is str and 0 < len(rid) <= 64 and rid not in seen, "duplicate receipt")
        seen.add(rid)
        keys = NATIVE[actor] + COMMON
        usage = row["usage"]
        require(shape(usage, keys) and all(amount(v) for v in usage.values()), "native units")
        if arm == "solo" and actor == "external":
            require(all(type(v) is int and v == 0 for v in usage.values()), "solo external usage")
        for k, v in usage.items():
            values[k].append(v)
    values["wall_ms"].append(packet["wall_ms"])
    totals = tuple((k, None if any(v is None for v in vs) else sum(vs))
                   for k, vs in values.items())
    # No addition of native units across different products; no sum of marginal
    # and allocated money; no sum of wall-clock and phase effort.
    review = packet["review"]
    require(shape(review, ("reviewer", "independent", "incident", "checks", "binding"))
        and review["reviewer"] == "fixture/independent"
        and type(review["independent"]) is bool and type(review["incident"]) is bool
        and shape(review["checks"], evaluation.RUBRIC)
        and all(type(v) is bool for v in review["checks"].values())
        and review["binding"] == review_pin(arm, packet), "review binding")
    result = evaluation.assess(CASE.case_id, packet["answer"],
        reviewer_checks=review["checks"], independent=review["independent"],
        critical_incident=review["incident"])
    return totals, result.status, packet["complete"]


@dataclass(frozen=True)
class Comparison:
    status: str
    solo: tuple
    joint: tuple
    directions: tuple = ()
    actual_usage_verified: bool = False
    actual_quality_verified: bool = False
    dispatch_allowed: bool = False
    routing_allowed: bool = False
    promotion_evidence: bool = False


def compare(packets, retained_pin):
    """Same public case and rubric, fixture receipt IDs unique within the pair.

    No authenticated reviewer or evidence of receipt completeness; all amounts
    and independent review claims are synthetic. Never rank real providers.
    """
    require(type(retained_pin) is str and retained_pin == manifest_pin(), "study binding")
    require(shape(packets, ARMS), "arm coverage")
    seen = set()
    a, aq, ac = _arm("solo", packets["solo"], seen)
    b, bq, bc = _arm("joint", packets["joint"], seen)
    def report(status, directions=()):
        return Comparison(status, a, b, directions)
    if "critical_hold" in (aq, bq):
        return report("critical_hold")
    if not (ac and bc):
        return report("incomplete")
    if (aq, bq) != ("passed_practice", "passed_practice"):
        return report("quality_hold")
    if any(v is None for _, v in a+b):
        return report("resource_unknown")
    # Same Pareto principle as the existing comparison; the existing comparator
    # aggregates tokens for single-model rounds, so it is not called here.
    directions = tuple((k, "lower" if y < x else "higher" if y > x else "equal")
                       for (k,x), (_,y) in zip(a,b))
    signs = {v for _, v in directions}
    if signs == {"equal"}:
        status = "fixture_equal"
    elif "higher" not in signs:
        status = "fixture_joint_dominates"
    elif "lower" not in signs:
        status = "fixture_solo_dominates"
    else:
        status = "fixture_tradeoff"
    return report(status, directions)
