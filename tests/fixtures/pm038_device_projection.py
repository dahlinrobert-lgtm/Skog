"""Pure offline PM-038 device projection rehearsal; no parser, persistence or authority.

Consumes already parsed backlog and existing weekly-review output. This fixture
does not authenticate either input or capability evidence. It never ranks,
updates priorities, clears gates, or dispatches work.
"""
from copy import deepcopy
from datetime import datetime, timezone
import re

PROFILES = {"mobile", "work", "other", "home", "unknown"}
REQUIREMENTS = {"public_read", "owner_review", "ai_preparation", "private_local",
                "live_provider", "isolated_browser"}
DATA = {"public", "synthetic", "private", "unknown"}
TRI = {"yes", "no", "unknown"}
SHA = re.compile(r"[a-f0-9]{40}")
MID = re.compile(r"PM-\d{3}-[A-Z]")
MOMENT = re.compile(r"[A-Z0-9_-]{1,48}")
ENV_KEYS = {"profile", "work_policy", "ai_available", "ai_scope_reviewed"}
MOMENT_KEYS = {"moment_id", "milestone_id", "requirement", "data_class",
               "backlog_blob_sha", "observed_at_utc", "valid_until_utc", "source_ref"}


def moment_time(value):
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError("invalid time")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("timezone required")
    return t.astimezone(timezone.utc)


def project(backlog, review, moments, environment, *, current_blob, as_of_utc):
    """Return a review-only projection, not an execution/priority decision.

    Input freshness windows are externally supplied, not proof of provenance.
    Dependencies remain visible; only explicit verified milestones resolve
    milestone dependencies. Whole task/Fxx dependencies remain unresolved.
    """
    out = {"schema_version": 1, "status": "held", "reason": "invalid_or_unbound",
           "rows": [], "priority_changed": False, "disposition_changed": False,
           "execution_authorized": False, "release_authorized": False}
    try:
        now = moment_time(as_of_utc)
        if (not isinstance(current_blob, str) or not SHA.fullmatch(current_blob)
                or type(backlog.get("schema_version")) is not int or backlog["schema_version"] != 1
                or type(review.get("schema_version")) is not int or review["schema_version"] != 1
                or backlog.get("status") != "success"
                or review.get("status") != "partial_coverage"
                or backlog.get("source_commit") != current_blob
                or review.get("backlog_blob_sha") != current_blob
                or moment_time(review["observed_at_utc"]) > now):
            return out
        if (not isinstance(environment, dict) or set(environment) != ENV_KEYS
                or environment["profile"] not in PROFILES
                or any(environment[k] not in TRI for k in ENV_KEYS - {"profile"})):
            return out
        tasks = backlog["tasks"]
        if not isinstance(tasks, list) or not tasks or len(tasks) != backlog["task_count"] or len(tasks) > 200:
            return out
        milestones = {}
        for task in tasks:
            priority = task["priority"].split()[0].upper()
            for m in task.get("milestones", []):
                mid = m["id"]
                if (not MID.fullmatch(mid) or mid in milestones or not mid.startswith(task["id"]+"-")
                        or m["status"] not in {"verified","partial","in_progress","planned","blocked","unknown"}
                        or not isinstance(m["dependencies"], list)
                        or any(not isinstance(d,str) for d in m["dependencies"])
                        or len(set(m["dependencies"])) != len(m["dependencies"])):
                    return out
                milestones[mid] = (m, priority, task.get("duplicate_id") is True)
        if not milestones or len(milestones) > 500:
            return out
        entries = review["entries"]
        if not isinstance(entries, list) or len(entries) != len(milestones):
            return out
        prior = {}
        for e in entries:
            mid = e["id"]
            if mid in prior or mid not in milestones:
                return out
            m, priority, duplicate = milestones[mid]
            if (e["base_priority"] != priority or e["milestone_status"] != m["status"]
                    or e["state"] not in {"ambiguous","invalid","stale","future","verified","blocked","outside_focus","unassessed","insufficient_inputs","candidate"}):
                return out
            if (duplicate and e["state"] != "ambiguous") or (not duplicate and e["state"] == "ambiguous"):
                return out
            prior[mid] = e
        if not isinstance(moments, list) or len(moments) > 1000:
            return out
        seen, by_mid = set(), {}
        for work in moments:
            if not isinstance(work, dict) or set(work) != MOMENT_KEYS:
                return out
            key, mid = work["moment_id"], work["milestone_id"]
            if (not MOMENT.fullmatch(key) or key in seen or mid not in milestones
                    or work["requirement"] not in REQUIREMENTS or work["data_class"] not in DATA
                    or not isinstance(work["backlog_blob_sha"], str) or not SHA.fullmatch(work["backlog_blob_sha"])
                    or not isinstance(work["source_ref"], str) or not work["source_ref"].strip()
                    or len(work["source_ref"]) > 300 or any(ord(c)<32 for c in work["source_ref"])):
                return out
            observed, expiry = moment_time(work["observed_at_utc"]), moment_time(work["valid_until_utc"])
            if expiry < observed:
                return out
            seen.add(key)
            by_mid.setdefault(mid, []).append((work, observed, expiry))
        rows = []
        for mid, e in prior.items():
            m, priority, duplicate = milestones[mid]
            # Do not silently drop high-priority blocked or unmapped rows.
            unresolved = [d for d in m["dependencies"] if d not in milestones
                          or milestones[d][0]["status"] != "verified" or milestones[d][2]]
            work_rows = []
            for work, observed, expiry in by_mid.get(mid, []):
                if duplicate or e["state"] in {"ambiguous", "invalid", "stale", "future"}:
                    state, reason = "unknown", "planning_input_unresolved"
                elif m["status"] in {"blocked", "verified"} or e["state"] in {"blocked", "verified"}:
                    state, reason = "unknown", "existing_status_preserved"
                elif work["backlog_blob_sha"] != current_blob or not observed <= now <= expiry:
                    state, reason = "unknown", "stale_or_unbound_moment"
                else:
                    state, reason = classify(work, environment)
                    if unresolved and state == "ready_for_review":
                        state, reason = "conditional", "dependencies_unresolved"
                work_rows.append({"moment_id": work["moment_id"], "requirement": work["requirement"],
                                  "data_class": work["data_class"], "state": state,
                                  "reason": reason, "source_ref": work["source_ref"]})
            rows.append({"id": mid, "planning": deepcopy(e), "dependencies_unresolved": unresolved,
                         "moments": work_rows, "coverage": "described" if work_rows else "unknown"})
        return {**out, "status": "review_only", "reason": "explicit_moments_only",
                "backlog_blob_sha": current_blob, "profile": environment["profile"], "rows": rows}
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        return out


def classify(work, env):
    profile, requirement, data = env["profile"], work["requirement"], work["data_class"]
    if profile == "unknown" or data == "unknown":
        return "unknown", "environment_or_data_unknown"
    if (data == "private" or requirement == "private_local") and profile != "home":
        return "waiting_for_environment", "private_home_required"
    if profile == "work" and env["work_policy"] != "yes":
        return (("waiting_for_environment", "work_policy_denies") if env["work_policy"] == "no"
                else ("conditional", "work_policy_unconfirmed"))
    if profile == "other":
        if requirement == "public_read" and data == "public":
            return "ready_for_review", "public_read_only"
        return "waiting_for_environment", "untrusted_device"
    if data == "private" or requirement == "private_local":
        return "conditional", "private_access_and_scope_required"
    if requirement in {"live_provider", "isolated_browser"}:
        return "conditional", "separate_host_and_execution_gate"
    if requirement == "ai_preparation":
        if env["ai_available"] == "no" or env["ai_scope_reviewed"] == "no":
            return "waiting_for_environment", "ai_unavailable_or_scope_denied"
        if env["ai_available"] != "yes" or env["ai_scope_reviewed"] != "yes":
            return "conditional", "ai_capability_or_scope_unknown"
    return "ready_for_review", "review_or_preparation_only"
