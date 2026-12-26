"""PM-033 synthetic decision rehearsal, never controls GitHub Actions.

All facts and approvals are artificial caller inputs. Unknown or incomplete
evidence holds. A ready review is not an approval, command or live attestation.
"""
from pm033_workflow_candidate_fixture import REVIEWED, validate

PRODUCERS = (
    "national-monitor", "collect-samrad", "monitor",
    "skogsstyrelsen-monthly-source-audit", "skogskoll-source-probe",
)
PROTECTED = (
    "national-harvest-worm-auto-lock", "national-harvest-event-pilot",
    "national-archive-readonly-audit",
)
ROSTER = PRODUCERS + PROTECTED
TARGETS = {"planned": "national-monitor", "samrad": "collect-samrad"}
LIVE_STATES = {"queued", "in_progress", "waiting", "pending", "requested"}
TERMINAL = {"success", "failure", "cancelled", "skipped", "timed_out",
            "action_required", "neutral", "stale", "startup_failure"}
KNOWN_STATES = {"active", "disabled_manually", "disabled_inactivity"}
MAX_AGE = 120
MIN_QUIET = 30
MAX_APPROVAL = 300
MAX_RUNS = 100


def _result(status, reason):
    return {"status": status, "reason": reason, "synthetic_only": True,
            "actual_state_verified": False, "pause_allowed": False,
            "cancel_allowed": False, "restore_allowed": False,
            "dispatch_allowed": False, "source_requests": 0,
            "archive_changed": False, "production_authority": False}


def _exact(value, keys):
    return type(value) is dict and set(value) == set(keys)


def _token(value):
    return type(value) is str and 0 < len(value) <= 128 and value.isascii()


def _sha(value):
    return type(value) is str and len(value) == 40 and all(c in "0123456789abcdef" for c in value)


def _int(value):
    return type(value) is int and value >= 0


def _snapshot(frame, revision, now):
    if not _exact(frame, ("revision", "observed_at", "all_pages", "dependency_census",
                          "workflow_states")):
        return None
    t = frame["observed_at"]
    if (frame["revision"] != revision or not _int(t) or not 0 <= now-t <= MAX_AGE
            or frame["all_pages"] is not True or frame["dependency_census"] is not True):
        return None
    rows = frame["workflow_states"]
    if not _exact(rows, ROSTER):
        return None
    result = {}
    seen = set()
    for name in ROSTER:
        row = rows[name]
        if not _exact(row, ("blob", "state", "permission_reviewed", "custody_preserved",
                            "scope_reviewed", "runs")):
            return None
        if (row["blob"] != REVIEWED[".github/workflows/"+name+".yml"]
                or type(row["state"]) is not str or row["state"] not in KNOWN_STATES
                or any(row[k] is not True for k in ("permission_reviewed",
                    "custody_preserved", "scope_reviewed"))
                or type(row["runs"]) is not list or len(row["runs"]) > MAX_RUNS):
            return None
        runs = {}
        for run in row["runs"]:
            if not _exact(run, ("id", "attempt", "head_sha", "status", "conclusion")):
                return None
            if (not _int(run["id"]) or run["id"] == 0 or not _int(run["attempt"])
                    or run["attempt"] == 0 or not _sha(run["head_sha"])
                    or type(run["status"]) is not str):
                return None
            key = (run["id"], run["attempt"])
            if run["id"] in seen:
                return None
            seen.add(run["id"])
            status = run["status"]
            conclusion = run["conclusion"]
            if status == "completed":
                if type(conclusion) is not str or conclusion not in TERMINAL:
                    return None
            elif status not in LIVE_STATES or conclusion is not None:
                return None
            runs[key] = (run["head_sha"], status, conclusion)
        result[name] = (row["state"], runs)
    return result


def _approval(value, *, phase, target, revision, now, first_observed):
    if not _exact(value, ("id", "phase", "target", "revision", "issued_at", "expires_at",
                          "scope", "preserve_only", "synthetic")):
        return False
    start, end = value["issued_at"], value["expires_at"]
    return (_token(value["id"]) and value["phase"] == phase
            and value["target"] == target and value["revision"] == revision
            and _int(start) and _int(end) and start <= first_observed <= now < end
            and 0 < end-start <= MAX_APPROVAL and value["scope"] == list(PRODUCERS)
            and value["preserve_only"] is True and value["synthetic"] is True)


def _quiet(rows):
    return all(run[1] == "completed" for _, runs in rows.values() for run in runs.values())


def _retained(before, after):
    """No new, lost, moved, retried or rewritten run. Existing active may finish."""
    for name in ROSTER:
        old, new = before[name][1], after[name][1]
        if set(old) != set(new):
            return False
        for key, run in old.items():
            nex = new[key]
            if run[0] != nex[0] or (run[1] == "completed" and run != nex):
                return False
    return True


def evaluate(*, phase, target, revision, now, pre, post=None, confirm=None,
             pause_approval=None, restore_approval=None, candidate=None,
             workflow_bytes=None, restore_review=None):
    """Pure review model, no real operations or authenticated external inputs."""
    if (phase not in ("pause_review", "drain_review", "restore_review")
            or type(target) is not str or target not in TARGETS
            or not _sha(revision) or not _int(now)):
        return _result("HOLD", "invalid_context")
    before = _snapshot(pre, revision, now)
    if before is None:
        return _result("HOLD", "unknown_or_stale_prestate")
    if phase == "pause_review":
        if any(x is not None for x in (post, confirm, pause_approval, restore_approval,
                                       candidate, workflow_bytes, restore_review)):
            return _result("HOLD", "unexpected_phase_evidence")
        return _result("PAUSE_REVIEW_READY", "inventory_only_separate_decision")
    if not _approval(pause_approval, phase="pause", target=target, revision=revision,
                     now=now, first_observed=pre["observed_at"]):
        return _result("HOLD", "pause_disposition_missing_or_expired")
    after = _snapshot(post, revision, now)
    last = _snapshot(confirm, revision, now)
    if after is None or last is None:
        return _result("HOLD", "unknown_or_stale_poststate")
    if not pre["observed_at"] < post["observed_at"] <= confirm["observed_at"]-MIN_QUIET:
        return _result("HOLD", "quiet_window_missing")
    if any(rows[n][0] != "disabled_manually" for rows in (after, last) for n in PRODUCERS):
        return _result("HOLD", "source_route_not_paused")
    if any(rows[n][0] != before[n][0] for rows in (after, last) for n in PROTECTED):
        return _result("HOLD", "protected_workflow_state_changed")
    if not _retained(before, after) or not _retained(after, last):
        return _result("HOLD", "run_identity_or_history_drift")
    if not _quiet(after) or not _quiet(last):
        return _result("HOLD", "run_not_terminal")
    if phase == "drain_review":
        if any(x is not None for x in (restore_approval, candidate, workflow_bytes, restore_review)):
            return _result("HOLD", "unexpected_phase_evidence")
        return _result("DRAIN_REVIEW_READY", "synthetic_quiet_census_only")
    if not _approval(restore_approval, phase="restore_test_only", target=target,
                     revision=revision, now=now, first_observed=confirm["observed_at"]):
        return _result("HOLD", "restore_disposition_missing_or_expired")
    if restore_approval["id"] == pause_approval["id"]:
        return _result("HOLD", "disposition_reused")
    if (restore_approval["issued_at"] <= post["observed_at"]
            or not _exact(restore_review, ("target", "candidate_revision", "ordinary_checks",
                        "independent_protected_review", "rollback_review", "test_only_install_review"))
            or restore_review["target"] != TARGETS[target]
            or restore_review["candidate_revision"] != revision
            or any(restore_review[k] is not True for k in ("ordinary_checks",
                "independent_protected_review", "rollback_review", "test_only_install_review"))):
        return _result("HOLD", "restore_review_incomplete")
    if (type(workflow_bytes) is not dict or any(type(v) is not bytes for v in workflow_bytes.values())):
        return _result("HOLD", "candidate_or_workflow_drift")
    try:
        validate(candidate, workflow_bytes)
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        return _result("HOLD", "candidate_or_workflow_drift")
    return _result("TEST_ONLY_RESTORE_REVIEW_READY", "inert_candidate_separate_decision")
