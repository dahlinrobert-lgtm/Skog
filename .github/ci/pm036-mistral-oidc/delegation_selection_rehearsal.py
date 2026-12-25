"""PM-036 synthetic advisory preselection, never an authorization or dispatch."""
from dataclasses import dataclass
import re
from collections import Counter

MAX_BATCH = 32
MAX_AGE = 300  # borrowed advisory preflight window, not real approval expiry
WORK_ID = re.compile(r"mock-work-[0-9]{3}")
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
TRI = frozenset({"yes", "no", "unknown"})
KINDS = frozenset({"second_opinion", "method_draft", "test_draft", "patch_draft",
                   "design_draft", "documentation_draft", "error_analysis",
                   "decision", "implementation", "deterministic_compute",
                   "live_operation", "permission_change"})
SIGNALS = frozenset({"review_needed", "parallel_low_risk", "resource_pressure",
                     "bounded_blocker_analysis", "ordinary", "manual_continuity"})
ENUMS = {
    "pm": frozenset(f"PM-0{i}" for i in range(33, 39)),
    "kind": KINDS,
    "signal": SIGNALS,
    "risk": frozenset({"low", "high", "unknown"}),
    "data": frozenset({"synthetic", "public_cleared", "sanitized_cleared",
                      "restricted", "unknown"}),
    "main_available": TRI,
    "dependencies_ready": TRI,
    "no_active_overlap": TRI,
    "independent_task": TRI,
    "input_cleared": TRI,
    "reviewer_independent": TRI,
    "reviewer_available": TRI,
    "cost_known": TRI,
    "candidate_fit": TRI,
    "candidate_available": TRI,
    "scope_known": TRI,
    "stop_clear": TRI,
    "benefit": frozenset({"measured_positive", "plausible", "nonpositive", "unknown"}),
    "lead": frozenset({"available", "unavailable", "unknown"}),
    "owner": frozenset({"not_requested", "pending", "fixture_approved", "denied", "unknown"}),
    "reviewer": frozenset({"mock-chatgpt", "mock-owner", "mock-independent",
                           "mock-mistral", "unknown"}),
}
FIELDS = frozenset(ENUMS) | frozenset({"work_id", "input_sha256", "source_commit",
                                       "main_commit", "observed_at"})


@dataclass(frozen=True)
class Advice:
    disposition: str
    reason: str
    work_id: str | None = None
    owner_review_required: bool = True
    dispatch_allowed: bool = False
    execution_allowed: bool = False
    budget_reserved: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False
    transport_qualified: bool = False


def _pin(value, regex):
    return type(value) is str and regex.fullmatch(value) is not None and set(value) != {"0"}


def _valid(task, now):
    return (type(task) is dict and set(task) == FIELDS
            and all(type(task[k]) is str and task[k] in values
                    for k, values in ENUMS.items())
            and type(task["work_id"]) is str and WORK_ID.fullmatch(task["work_id"])
            and _pin(task["input_sha256"], HEX64)
            and _pin(task["source_commit"], HEX40) and _pin(task["main_commit"], HEX40)
            and type(task["observed_at"]) is int and type(now) is int
            and 0 <= task["observed_at"] <= now <= 10**12)


def classify(task, *, now):
    """Only choose an advisory next action, even with synthetic owner approval."""
    if not _valid(task, now):
        return Advice("HOLD", "invalid_fixture")
    def result(disposition, reason):
        return Advice(disposition, reason, task["work_id"])

    # Hard stops precede capacity, benefits, manual continuity and owner flags.
    if task["stop_clear"] != "yes" or task["owner"] == "denied":
        return result("HOLD", "stop_or_revocation")
    if (task["main_available"] != "yes" or task["source_commit"] != task["main_commit"]
            or now - task["observed_at"] > MAX_AGE):
        return result("HOLD", "revision_or_freshness")
    if any(task[k] != "yes" for k in ("dependencies_ready", "no_active_overlap",
                                      "scope_known")):
        return result("HOLD", "coordination_or_scope")
    if task["data"] in ("restricted", "unknown") or task["input_cleared"] != "yes":
        return result("HOLD", "data_not_cleared")
    if task["kind"] in ("live_operation", "permission_change"):
        return result("HOLD", "separate_operational_gate")
    if task["risk"] == "unknown" or task["lead"] == "unknown":
        return result("HOLD", "risk_or_lead_unknown")
    if task["risk"] == "high" or task["kind"] in (
            "decision", "implementation", "deterministic_compute"):
        return result("KEEP_CHATGPT", "retain_primary_or_existing_compute")
    if task["independent_task"] != "yes":
        return result("HOLD", "not_independently_bounded")
    if (task["reviewer_independent"] != "yes" or task["reviewer_available"] != "yes"
            or task["reviewer"] in ("mock-mistral", "unknown")
            or (task["lead"] == "unavailable" and task["reviewer"] == "mock-chatgpt")):
        return result("HOLD", "reviewer_unavailable")
    if task["candidate_fit"] != "yes" or task["candidate_available"] != "yes":
        return result("HOLD", "candidate_fit_or_availability")
    if task["cost_known"] != "yes":
        return result("HOLD", "cost_or_usage_unknown")
    if task["owner"] == "unknown":
        return result("HOLD", "owner_status_unknown")
    if task["lead"] == "unavailable" or task["signal"] == "manual_continuity":
        return result("MANUAL_RESERVE_REVIEW", "owner_continuity_only")
    if task["owner"] == "pending":
        return result("AWAIT_OWNER", "owner_decision_pending")
    if task["data"] != "synthetic":
        return result("AWAIT_OWNER", "manual_non_synthetic_scope")
    if task["benefit"] == "nonpositive" or task["signal"] == "ordinary":
        return result("KEEP_CHATGPT", "no_delegation_signal")
    if task["benefit"] == "unknown" or (
            task["signal"] == "resource_pressure" and task["benefit"] != "measured_positive"):
        return result("AWAIT_OWNER", "benefit_measurement_needed")
    return result("PROPOSE_MISTRAL", task["signal"])


def classify_batch(tasks, *, now):
    """Bounded advisory list, input order preserved, no priority or dispatch queue."""
    if type(tasks) not in (tuple, list) or not 1 <= len(tasks) <= MAX_BATCH:
        return (Advice("HOLD", "invalid_batch"),)
    valid = [_valid(t, now) for t in tasks]
    if not all(valid):
        return tuple(Advice("HOLD", "invalid_batch_member") for _ in tasks)
    ids = Counter(t["work_id"] for t in tasks)
    pins = Counter(t["input_sha256"] for t in tasks)
    return tuple(
        Advice("HOLD", "duplicate_fixture", task["work_id"])
        if ok and (ids[task["work_id"]] > 1 or pins[task["input_sha256"]] > 1)
        else classify(task, now=now)
        for task, ok in zip(tasks, valid)
    )
