"""PM-033 offline trigger/admission contract; no workflow or transport execution.

Current-route model is pinned to two reviewed workflow blobs. Candidate rules
are synthetic only, never actual collection/dispatch permission.
"""
import hashlib
import re
from datetime import timedelta

from national_partial_observation_fixture import _timestamp
from national_partial_custody_fixture import canonical, digest

MAIN = "refs/heads/main"
SOURCES = {
    "fixture-planned": ("fixture-national-planned", "ac5845c2bbe1d1882eba04421ea3db1c79fbbe9b", (
        "scripts/monitor_national.py", "tests/test_monitor_national.py",
        ".github/workflows/national-monitor.yml")),
    "fixture-samrad": ("fixture-regional-samrad", "13153bcc98b8f5176d89de0695ef7219b3335d99", (
        "scripts/collect_samrad.py", "scripts/build_harvest_event_bundle.py",
        "tests/test_collect_samrad.py", "tests/test_harvest_event_bundle.py",
        "data-platform/schemas/event-bundle.schema.json",
        "data-platform/scripts/validate_event_bundle.py", "config/area.json",
        "requirements.txt", ".github/workflows/collect-samrad.yml")),
}
GATES = ("source_access", "exact_rights", "private_custody", "independent_checkpoint",
         "complete_guard", "noncollecting_merge", "resource_budget", "stop_conditions")
BUDGET_CAP = {"requests": 16, "bytes": 1048576, "seconds": 120}  # fixture only
CONTEXT_FIELDS = {"source", "scope", "event", "ref", "commit", "candidate_sha256",
                  "run_id", "run_attempt", "now", "ordinary_checks", "safety_stop"}
APPROVAL_FIELDS = {"approval_id", "purpose", "source", "scope", "event", "ref",
                   "commit", "candidate_sha256", "run_id", "run_attempt",
                   "not_before", "expires_at", "gates", "budget"}


def git_blob(raw):
    if type(raw) is not bytes:
        raise ValueError("reviewed workflow bytes required")
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def current_route(*, source, workflow_bytes, event, ref, changed_paths, tests_pass):
    """Model the exact reviewed route, not GitHub's full event/diff machinery."""
    if type(source) is not str or source not in SOURCES:
        return "unknown_unreviewed_workflow"
    _, sha, paths = SOURCES[source]
    if git_blob(workflow_bytes) != sha:
        return "unknown_changed_workflow"
    if (type(changed_paths) is not list or
            any(type(p) is not str for p in changed_paths) or type(tests_pass) is not bool):
        raise ValueError("invalid fixture event facts")
    if event == "pull_request":
        return "test_only" if set(paths) & set(changed_paths) else "not_triggered"
    if event == "push":
        if ref != MAIN or not set(paths) & set(changed_paths):
            return "not_triggered"
    elif event == "schedule":
        if ref != MAIN:
            return "unknown_schedule_ref"
    elif event != "workflow_dispatch":
        return "unknown_event"
    return "source_steps_possible" if tests_pass else "tests_failed"


def _report(status, reason, plan=None):
    return {"status": status, "reason": reason, "reservation_plan": plan,
            "actual_source_requests": 0, "dispatch_allowed": False,
            "production_authority": False, "archive_changed": False,
            "customer_publication_allowed": False, "alerts_allowed": False}


def _hex(value, n):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{"+str(n)+r"}",value) is not None


def candidate_gate(context, approval=None):
    """Future manual-only synthetic gate; push/PR test-only, schedule HOLD.

    Binding is to a fabricated reviewed candidate digest, not a live workflow.
    A positive result only admits a local fixture reservation.
    """
    if type(context) is not dict or set(context) != CONTEXT_FIELDS:
        return _report("HOLD", "invalid_context")
    event = context["event"]
    if event in ("pull_request", "push"):
        return _report("TEST_ONLY", "no_collection_on_code_events")
    if event == "schedule":
        return _report("HOLD", "scheduled_activation_not_qualified")
    if event != "workflow_dispatch" or context["ref"] != MAIN:
        return _report("HOLD", "not_exact_main_manual")
    source = context["source"]
    if (type(source) is not str or source not in SOURCES or
            context["scope"] != SOURCES[source][0]):
        return _report("HOLD", "source_scope_mismatch")
    if (not _hex(context["commit"],40) or not _hex(context["candidate_sha256"],64) or
            type(context["run_id"]) is not str or re.fullmatch(r"FXRUN[0-9]{4}",context["run_id"]) is None or
            type(context["run_attempt"]) is not int or context["run_attempt"] != 1):
        return _report("HOLD", "invalid_or_repeated_run")
    if context["ordinary_checks"] is not True or context["safety_stop"] is not False:
        return _report("HOLD", "checks_or_stop")
    if type(approval) is not dict or set(approval) != APPROVAL_FIELDS:
        return _report("HOLD", "missing_or_invalid_disposition")
    if (approval["purpose"] != "fixture-collection" or
            type(approval["approval_id"]) is not str or
            re.fullmatch(r"FXAPP[0-9]{4}",approval["approval_id"]) is None):
        return _report("HOLD", "wrong_disposition_purpose")
    fields = ("source","scope","event","ref","commit","candidate_sha256","run_id","run_attempt")
    if any(type(approval[k]) is not type(context[k]) or approval[k] != context[k] for k in fields):
        return _report("HOLD", "disposition_binding_mismatch")
    try:
        now, start, end = map(_timestamp,(context["now"],approval["not_before"],approval["expires_at"]))
    except ValueError:
        return _report("HOLD", "invalid_disposition_time")
    if not start <= now < end or end-start > timedelta(minutes=5):
        return _report("HOLD", "expired_or_excessive_window")
    gates = approval["gates"]
    if (type(gates) is not dict or set(gates) != set(GATES) or
            any(v is not True for v in gates.values())):
        return _report("HOLD", "qualification_missing")
    budget = approval["budget"]
    if (type(budget) is not dict or set(budget) != set(BUDGET_CAP) or
            any(type(budget[k]) is not int or not 1 <= budget[k] <= BUDGET_CAP[k]
                for k in BUDGET_CAP) or timedelta(seconds=budget["seconds"]) > end-now):
        return _report("HOLD", "invalid_or_unavailable_fixture_budget")
    plan = {"disposition_sha256": digest(canonical(approval)),
            "approval_id": approval["approval_id"], "run_id": context["run_id"],
            "source": source, "scope": context["scope"],
            "candidate_sha256": context["candidate_sha256"],
            "reserved_at": context["now"], "budget": dict(budget)}
    return _report("ELIGIBLE_FIXTURE_ONLY", "all_symbolic_gates_present", plan)


def initialize_reservations(conn):
    """Explicit, empty caller-owned temporary fixture DB only."""
    if conn.in_transaction:
        raise ValueError("fixture owns transaction")
    conn.execute("BEGIN IMMEDIATE")
    try:
        if conn.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone():
            raise ValueError("reservation fixture not empty")
        conn.execute("""CREATE TABLE reservations (
            approval_id TEXT PRIMARY KEY, run_id TEXT UNIQUE NOT NULL,
            plan_sha256 TEXT NOT NULL, plan BLOB NOT NULL)""")
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def reserve(conn, *, context, approval):
    """Reevaluate, consume before hypothetical dispatch; no release or retry."""
    result = candidate_gate(context, approval)
    if result["status"] != "ELIGIBLE_FIXTURE_ONLY":
        return result
    if conn.in_transaction:
        raise ValueError("fixture owns transaction")
    plan = result["reservation_plan"]
    raw = canonical(plan)
    conn.execute("BEGIN IMMEDIATE")
    try:
        if conn.execute("SELECT 1 FROM reservations WHERE approval_id=? OR run_id=?",
                        (plan["approval_id"],plan["run_id"])).fetchone():
            conn.rollback()
            return _report("HOLD","disposition_or_run_already_consumed")
        conn.execute("INSERT INTO reservations VALUES (?,?,?,?)",
                     (plan["approval_id"],plan["run_id"],digest(raw),raw))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return _report("RESERVED_FIXTURE_ONLY","one_use_consumed",plan)
