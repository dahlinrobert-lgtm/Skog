"""Inert F1R-A10c process/isolation ordering rehearsal; no OS calls."""
import hashlib
import re
from sdk_host_fit_policy import Hold, require, integer
from os_signature_diagnostic_policy import assess, MAX_JSON, MAX_MS

# All evidence values are injected; no action is performed by this module.
ORDER = ("isolation_before", "job_sealed", "worker_suspended", "worker_assigned",
         "worker_resumed", "mock_call", "worker_exited", "job_empty", "pipes_eof",
         "pins_rechecked", "services_reviewed", "isolation_after", "restoration_reviewed")
FIELDS = {
    "isolation_before": {"boundary_pin", "all_paths_covered", "independent_observation"},
    "job_sealed": {"kill_on_close", "breakaway_denied", "noninherited_handle"},
    "worker_suspended": {"exact_worker_pin", "no_profiles"},
    "worker_assigned": {"assigned_same_worker"},
    "worker_resumed": {"resume_once"},
    "mock_call": {"call_count"},
    "worker_exited": {"owned_exit_confirmed"},
    "job_empty": {"active_processes"},
    "pipes_eof": {"stdout_bytes", "stderr_bytes", "report_sha256", "eof_confirmed"},
    "pins_rechecked": {"nine_pins_match", "retained_identity_match"},
    "services_reviewed": {"independent_quiescence_review", "no_pending_egress"},
    "isolation_after": {"boundary_pin", "all_paths_covered", "independent_observation"},
    "restoration_reviewed": {"separate_review_required"},
}
BOOL_FIELDS = set().union(*FIELDS.values()) - {
    "boundary_pin", "call_count", "active_processes", "stdout_bytes",
    "stderr_bytes", "report_sha256",
}


def review(trace, report_raw):
    result = dict(decision="HOLD", mock_trace_complete=False, signature_verified=False,
                  provenance_verified=False, live_execution_allowed=False,
                  restoration_allowed=False, acquisition_allowed=False,
                  installation_allowed=False, google_requests_allowed=False,
                  browser_execution_allowed=False)
    try:
        require(type(report_raw) is bytes and 0 < len(report_raw) <= MAX_JSON, "report_limit")
        report = assess(report_raw)
        require(report["shape_valid"] and report["mock_complete"], "report_shape")
        require(type(trace) is list and len(trace) == len(ORDER), "event_count")
        previous = -1
        boundary = None
        for row, event in zip(trace, ORDER):
            require(type(row) is dict and set(row) == {"event", "elapsed_ms"} | FIELDS[event],
                    "event_fields")
            require(row["event"] == event, "event_order")
            require(integer(row["elapsed_ms"], 0, MAX_MS) and row["elapsed_ms"] >= previous,
                    "deadline_order")
            previous = row["elapsed_ms"]
            require(all(row[k] is True for k in FIELDS[event] & BOOL_FIELDS), "mock_guard")
            if event in ("isolation_before", "isolation_after"):
                pin = row["boundary_pin"]
                require(type(pin) is str and re.fullmatch(r"[a-f0-9]{64}", pin), "boundary_pin")
                if event == "isolation_before":
                    boundary = pin
                else:
                    require(pin == boundary, "boundary_changed")
            if event == "mock_call":
                require(integer(row["call_count"], 1, 1), "call_count")
            if event == "job_empty":
                require(integer(row["active_processes"], 0, 0), "job_not_empty")
            if event == "pipes_eof":
                require(integer(row["stdout_bytes"], len(report_raw), len(report_raw))
                        and integer(row["stderr_bytes"], 0, 0), "pipe_bounds")
                require(row["report_sha256"] == hashlib.sha256(report_raw).hexdigest(),
                        "report_binding")
        result.update(mock_trace_complete=True, reason="mock_only_no_authority")
    except Hold as exc:
        result["reason"] = str(exc)
    return result
