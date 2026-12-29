"""Pure synthetic R01-R09 evidence contract. Never a real host verifier.

No CLI, I/O, host inspection, subprocess, network or configuration path.
Caller assertions are synthetic; acceptance cannot authenticate a witness.
"""
import hashlib
import json

MAX_PACKET = 32768
GATES = tuple(f"R{i:02d}" for i in range(1, 10))
CONTEXT = {
    "context_id": "SYNTHETIC-PM035-R01-R09-V1",
    "review_blob": "64b1e25adbcb450a9eb4913ab9a932aba621e247",
    "offline_adapter_blob": "8c8e611166ca6049ba3bc21b05020df36a78962f",
    "supervisor_blob": "29b9feb6cd20c926c54a1199197f5559f9b05a68",
    "host": "SYNTHETIC-HOST", "image": "SYNTHETIC-IMAGE",
    "mechanism": "SYNTHETIC-MECHANISM", "workload": "SYNTHETIC-W",
    "external_control": "SYNTHETIC-E", "scratch": "SYNTHETIC-S",
    "artifact_destination": "SYNTHETIC-A", "ancestor": "SYNTHETIC-ANCESTOR",
}
# Four numeric proposals from the design, plus expressly synthetic exercise
# values for all otherwise-unselected budgets. None is a host selection.
MODEL_LIMITS = {
    "memory_bytes": 268435456, "swap_bytes": 0, "tasks": 16,
    "scratch_bytes": 1048576, "wall_ms": 30000, "slot_ms": 7500,
    "cpu_total_ms": 12000, "cpu_quota_us": 100000, "cpu_period_us": 100000,
    "cleanup_ms": 1500, "fd_count": 32, "inodes": 64,
    "stdout_bytes": 4096, "stderr_bytes": 1024, "stage_bytes": 8192,
    "e_memory_bytes": 67108864, "e_cpu_ms": 3000, "e_tasks": 4,
    "e_scratch_bytes": 65536, "e_fd_count": 16, "e_wall_ms": 30000,
    "e_inodes": 16, "a_bytes": 8192, "a_objects": 1,
}
UNSELECTED = tuple(MODEL_LIMITS) + ("host", "mechanism", "control_plane",
                                   "artifact_service", "wire_ingress", "wire_egress")
FALSE = ("real_host_qualified", "real_transport_qualified", "execution_authorized",
         "acquisition_authorized", "runtime_qualified", "browser_authorized",
         "system_trust_verified", "network_egress_verified", "whole_workload_enforced")
PHASES = ("before", "during", "after")
SCRATCH = ("persistent_bytes", "metadata_bytes", "temporary_bytes",
           "deleted_open_bytes", "overlay_bytes")
RECEIPT = "SYNTHETIC-RESOURCE-EVIDENCE-ONLY\n"

class Rejected(ValueError):
    pass


def require(ok, gate):
    if not ok:
        raise Rejected(gate)


def keys(v, roster, gate):
    require(type(v) is dict and set(v) == set(roster), gate)


def equal(v, expected, gate):
    require(type(v) is type(expected) and v == expected, gate)


def integer(v, lo, hi, gate):
    require(type(v) is int and lo <= v <= hi, gate)


def truth(v, names, expected, gate):
    for name in names:
        equal(v[name], expected, gate)


def no_duplicate(items):
    result = {}
    for key, v in items:
        require(key not in result, "PACKET")
        result[key] = v
    return result


def no_constant(_):
    raise Rejected("PACKET")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii") + b"\n"


def exact_map(v, expected, gate):
    keys(v, expected, gate)
    for k, x in expected.items():
        equal(v[k], x, gate)


def evaluate(raw):
    """Returns a fixed, sanitized HOLD result for all inputs, even a match."""
    result = {"decision": "HOLD", "schema": "pm035-resource-boundary-result-v1",
              "synthetic_match": False, "reason": "PACKET", "matched_gates": [],
              "actual_host_tests": "NOT_RUN", "actual_network_tests": "NOT_RUN",
              "actual_provider_requests": 0, "actual_wire_bytes": None,
              "actual_selections": {k: None for k in UNSELECTED}}
    result.update({k: False for k in FALSE})
    try:
        require(type(raw) is bytes and 0 < len(raw) <= MAX_PACKET, "PACKET")
        p = json.loads(raw.decode("ascii"), object_pairs_hook=no_duplicate,
                       parse_constant=no_constant)
        require(canonical(p) == raw, "PACKET")
        keys(p, ("schema", "context", "model_limits", "actual_selections", "authority",
                 "phases", "timeline", "synthetic_receipt"), "PACKET")
        equal(p["schema"], "pm035-resource-boundary-synthetic-v1", "PACKET")
        exact_map(p["actual_selections"], {k: None for k in UNSELECTED}, "AUTHORITY")
        exact_map(p["authority"], {k: False for k in FALSE}, "AUTHORITY")
        exact_map(p["context"], CONTEXT, "R01")
        exact_map(p["model_limits"], MODEL_LIMITS, "BUDGET")
        rows = p["phases"]
        require(type(rows) is list and len(rows) == 3, "PHASE")
        for i, row in enumerate(rows):
            keys(row, ("phase", "seq", "at_ms", "context_id", "observer", "control",
                       "membership", "memory", "swap", "tasks", "cpu", "scratch",
                       "output", "teardown"), "PHASE")
            equal(row["phase"], PHASES[i], "PHASE")
            equal(row["seq"], i, "PHASE")
            equal(row["context_id"], CONTEXT["context_id"], "PHASE")
            equal(row["observer"], CONTEXT["external_control"], "R01")
            integer(row["at_ms"], 0, MODEL_LIMITS["e_wall_ms"], "R06")
        require(rows[0]["at_ms"] == 0 < rows[1]["at_ms"] < rows[2]["at_ms"], "R06")
        matched = result["matched_gates"]
        M = MODEL_LIMITS
        def group(name):
            return [r[name] for r in rows]
        def monotonic(vals, gate):
            require(vals[0] <= vals[1] <= vals[2], gate)

        ctl = group("control")
        positive = ("outside_workload", "mock_feature_reviewed", "mock_scope_reviewed", "bounded")
        negative = ("writable_from_w", "stoppable_from_w", "impersonable_from_w")
        for i, c in enumerate(ctl):
            keys(c, (*positive, *negative, "memory_peak", "cpu_total", "task_peak",
                     "scratch_peak", "fd_peak", "inode_peak", "attempt_scratch_current",
                     "attempt_fd_current", "attempt_inode_current", "attempt_cleanup_verified"), "R01")
            truth(c, positive, True, "R01"); truth(c, negative, False, "R01")
            for k, limit in (("memory_peak", "e_memory_bytes"), ("cpu_total", "e_cpu_ms"),
                             ("task_peak", "e_tasks"), ("scratch_peak", "e_scratch_bytes"),
                             ("fd_peak", "e_fd_count"), ("inode_peak", "e_inodes")):
                integer(c[k], 0, M[limit], "R01")
            for k, peak in (("attempt_scratch_current", "scratch_peak"),
                            ("attempt_fd_current", "fd_peak"), ("attempt_inode_current", "inode_peak")):
                integer(c[k], 0, c[peak], "R01")
                if i != 1:
                    equal(c[k], 0, "R01")
            equal(c["attempt_cleanup_verified"], i == 2, "R01")
        for k in ("memory_peak", "cpu_total", "task_peak", "scratch_peak", "fd_peak", "inode_peak"):
            monotonic([c[k] for c in ctl], "R01")
        matched.append("R01")

        for w in group("membership"):
            keys(w, ("workload", "ancestor", "dedicated", "all_admitted_before_bootstrap",
                     "all_descendants_accounted", "controller_write_denied", "migrated", "escaped"), "R02")
            equal(w["workload"], CONTEXT["workload"], "R02")
            equal(w["ancestor"], CONTEXT["ancestor"], "R02")
            truth(w, ("dedicated", "all_admitted_before_bootstrap", "all_descendants_accounted",
                      "controller_write_denied"), True, "R02")
            truth(w, ("migrated", "escaped"), False, "R02")
        matched.append("R02")

        for name, gate, maximum, semantics in (("memory", "R03", M["memory_bytes"], "aggregate-charged"),
                                                ("swap", "R04", 0, "aggregate-swap"),
                                                ("tasks", "R05", M["tasks"], "aggregate-tasks-including-threads")):
            vals = group(name)
            for i, v in enumerate(vals):
                keys(v, ("effective_limit", "ancestor_limit", "semantics", "independently_enforced",
                         "current", "peak", "mock_overlimit_denied"), gate)
                equal(v["effective_limit"], maximum, gate)
                integer(v["ancestor_limit"], maximum, 2**63-1, gate)
                equal(v["semantics"], semantics, gate)
                equal(v["independently_enforced"], True, gate)
                equal(v["mock_overlimit_denied"], True, gate)
                integer(v["current"], 0, maximum, gate)
                integer(v["peak"], v["current"], maximum, gate)
                if i != 1:
                    equal(v["current"], 0, gate)
            equal(vals[0]["peak"], 0, gate)
            monotonic([v["peak"] for v in vals], gate)
            if name in ("memory", "tasks"):
                require(vals[1]["current"] > 0, gate)
            matched.append(gate)

        cp = group("cpu")
        for v in cp:
            keys(v, ("quota_us", "period_us", "total_ms", "external_timer", "counter_reset",
                     "deadline_hit", "mock_overlimit_denied"), "R06")
            equal(v["quota_us"], M["cpu_quota_us"], "R06")
            equal(v["period_us"], M["cpu_period_us"], "R06")
            integer(v["total_ms"], 0, M["cpu_total_ms"], "R06")
            truth(v, ("external_timer", "mock_overlimit_denied"), True, "R06")
            truth(v, ("counter_reset", "deadline_hit"), False, "R06")
        equal(cp[0]["total_ms"], 0, "R06")
        monotonic([v["total_ms"] for v in cp], "R06")
        t = p["timeline"]
        keys(t, ("bootstrap_start_ms", "bootstrap_ready_ms", "slots", "cleanup_start_ms",
                 "cleanup_complete_ms", "deadline_latched"), "R06")
        integer(t["bootstrap_start_ms"], 1, rows[1]["at_ms"], "R06")
        integer(t["bootstrap_ready_ms"], t["bootstrap_start_ms"], rows[1]["at_ms"], "R06")
        slots = t["slots"]
        require(type(slots) is list and len(slots) == 4, "R06")
        prev = t["bootstrap_ready_ms"]
        for i, slot in enumerate(slots):
            keys(slot, ("slot", "start_ms", "end_ms", "synthetic_only"), "R06")
            equal(slot["slot"], i+1, "R06"); equal(slot["synthetic_only"], True, "R06")
            integer(slot["start_ms"], prev, rows[1]["at_ms"], "R06")
            integer(slot["end_ms"], slot["start_ms"]+1,
                    min(slot["start_ms"]+M["slot_ms"], rows[1]["at_ms"]), "R06")
            prev = slot["end_ms"]
        integer(t["cleanup_start_ms"], max(prev, rows[1]["at_ms"]), rows[2]["at_ms"], "R06")
        integer(t["cleanup_complete_ms"], t["cleanup_start_ms"],
                min(rows[2]["at_ms"], t["cleanup_start_ms"]+M["cleanup_ms"]), "R06")
        integer(rows[2]["at_ms"], t["cleanup_complete_ms"], M["wall_ms"], "R06")
        equal(t["deadline_latched"], False, "R06")
        matched.append("R06")

        ss = group("scratch")
        for i, v in enumerate(ss):
            keys(v, (*SCRATCH, "scratch", "hard_total_limit", "peak_bytes", "inodes", "inode_peak",
                     "fds", "fd_peak", "all_writes_in_scope", "inherited_writable_handle", "mock_overlimit_denied"), "R07")
            equal(v["scratch"], CONTEXT["scratch"], "R07")
            equal(v["hard_total_limit"], M["scratch_bytes"], "R07")
            for k in SCRATCH:
                integer(v[k], 0, M["scratch_bytes"], "R07")
            total = sum(v[k] for k in SCRATCH)
            integer(v["peak_bytes"], total, M["scratch_bytes"], "R07")
            integer(v["inodes"], 0, M["inodes"], "R07")
            integer(v["inode_peak"], v["inodes"], M["inodes"], "R07")
            integer(v["fds"], 0, M["fd_count"], "R07")
            integer(v["fd_peak"], v["fds"], M["fd_count"], "R07")
            truth(v, ("all_writes_in_scope", "mock_overlimit_denied"), True, "R07")
            equal(v["inherited_writable_handle"], False, "R07")
            if i != 1:
                require(total == v["inodes"] == v["fds"] == 0, "R07")
        for k in ("peak_bytes", "inode_peak", "fd_peak"):
            equal(ss[0][k], 0, "R07"); monotonic([v[k] for v in ss], "R07")
        matched.append("R07")

        equal(p["synthetic_receipt"], RECEIPT, "R08")
        receipt = RECEIPT.encode("ascii")
        digest = hashlib.sha256(receipt).hexdigest()
        outs = group("output")
        for i, v in enumerate(outs):
            keys(v, ("stdout_total", "stderr_total", "staged_bytes", "stage_peak", "artifact_objects",
                     "artifact_bytes", "artifact_destination", "receipt_digest", "write_once",
                     "readback_match", "identity_match", "uncontrolled_copy"), "R08")
            for k, cap in (("stdout_total", "stdout_bytes"), ("stderr_total", "stderr_bytes"),
                           ("staged_bytes", "stage_bytes"), ("stage_peak", "stage_bytes"),
                           ("artifact_objects", "a_objects"), ("artifact_bytes", "a_bytes")):
                integer(v[k], 0, M[cap], "R08")
            require(v["stage_peak"] >= v["staged_bytes"], "R08")
            equal(v["stderr_total"], 0, "R08")
            equal(v["artifact_destination"], CONTEXT["artifact_destination"], "R08")
            equal(v["uncontrolled_copy"], False, "R08")
            equal(v["receipt_digest"], digest if i == 2 else None, "R08")
            truth(v, ("write_once", "readback_match", "identity_match"), i == 2, "R08")
            equal(v["artifact_objects"], 1 if i == 2 else 0, "R08")
            equal(v["artifact_bytes"], len(receipt) if i == 2 else 0, "R08")
            if i != 1:
                equal(v["staged_bytes"], 0, "R08")
        require(outs[1]["staged_bytes"] == len(receipt), "R08")
        for k in ("stdout_total", "stderr_total", "stage_peak", "artifact_objects", "artifact_bytes"):
            equal(outs[0][k], 0, "R08"); monotonic([v[k] for v in outs], "R08")
        for i, v in enumerate(outs):
            require(v["stage_peak"] <= ctl[i]["scratch_peak"] and
                    v["staged_bytes"] <= ctl[i]["attempt_scratch_current"], "R08")
        matched.append("R08")

        for i, v in enumerate(group("teardown")):
            keys(v, ("full_workload_stopped", "no_remaining_handles", "cleanup_verified",
                     "unrelated_signal", "cleanup_uncertain", "external_control_available"), "R09")
            truth(v, ("full_workload_stopped", "no_remaining_handles", "cleanup_verified"), i == 2, "R09")
            truth(v, ("unrelated_signal", "cleanup_uncertain"), False, "R09")
            equal(v["external_control_available"], True, "R09")
        matched.append("R09")
        result["synthetic_match"] = True
        result["reason"] = "SYNTHETIC_MATCH_NO_AUTHORITY"
    except Rejected as exc:
        result["reason"] = str(exc)
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        result["reason"] = "PACKET"
    return result
