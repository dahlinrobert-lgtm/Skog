"""Offline-only console preflight classification; no OS adapter or activation.

The original owner receipt deliberately collapses three conditions.  These
synthetic observations model a future read-only diagnostic, not owner facts.
No queue contents, counts, mode bits, input, handles or identities are emitted.
"""

FLAGS = ("actual_console_verified", "actual_credential_input_verified",
         "actual_reference_verified", "actual_historical_coverage_verified",
         "model_evaluation_authorized", "live_execution_authorized",
         "visual_no_echo_verified")
MAX_PENDING = 0xFFFFFFFF


def _report(reason, legacy_reason=None):
    return {"status": "blocked", "reason": reason, "legacy_reason": legacy_reason,
            "synthetic_only": True, "network_requests": 0,
            "queue_records_read": 0, "queue_records_removed": 0,
            "console_mode_changes": 0, "prompt_authorized": False,
            "retry_authorized": False, **dict.fromkeys(FLAGS, False)}


def classify_fixture(*, console_modes_available, vt_input, count_query_ok,
                     pending_count):
    """Classify exact fabricated observations in original short-circuit order.

    None means not observed (including a count when its query failed).
    Even a clean result never authorizes a prompt or a reattempt.  This
    models the existing guard without touching its immutable implementation.
    """
    if type(console_modes_available) is not bool:
        return _report("invalid_fixture")
    if not console_modes_available:
        if any(x is not None for x in (vt_input, count_query_ok, pending_count)):
            return _report("invalid_fixture")
        return _report("console_modes_unavailable", "console_unavailable")
    if type(vt_input) is not bool:
        return _report("invalid_fixture")
    if vt_input:
        if count_query_ok is not None or pending_count is not None:
            return _report("invalid_fixture")
        return _report("vt_input_enabled", "console_input_not_clean")
    if type(count_query_ok) is not bool:
        return _report("invalid_fixture")
    if not count_query_ok:
        if pending_count is not None:
            return _report("invalid_fixture")
        return _report("queue_count_unavailable", "console_input_not_clean")
    if type(pending_count) is not int or not 0 <= pending_count <= MAX_PENDING:
        return _report("invalid_fixture")
    if pending_count:
        return _report("queue_has_pending_events", "console_input_not_clean")
    return _report("synthetic_queue_empty")


def classify_consumed_owner_stop(receipt):
    """Accept only the observed bounded receipt shape, never infer its cause."""
    expected = {"status": "blocked", "reason": "console_input_not_clean",
                "approval_consumed": True, "console_worker_attempts_upper_bound": 1,
                "network_requests": 0, "same_console_observed": True,
                "dummy_phrase_matched": False, **dict.fromkeys(FLAGS, False)}
    if (type(receipt) is not dict or receipt.keys() != expected.keys()
            or any(type(receipt[k]) is not type(v) or receipt[k] != v
                   for k, v in expected.items())):
        return _report("untrusted_owner_receipt")
    return _report("owner_stop_cause_unresolved", "console_input_not_clean")


if __name__ == "__main__":
    # No CLI arguments accepted and no observation/activation callable here.
    import json
    print(json.dumps(_report("synthetic_only"), sort_keys=True))
    raise SystemExit(2)
