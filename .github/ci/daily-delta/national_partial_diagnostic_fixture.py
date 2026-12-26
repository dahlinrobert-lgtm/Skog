"""Inert PM-033 one-extra-final-ID-inventory diagnostic rehearsal.

No transport, collector import, endpoint, credentials, actual attempts or I/O.
The one-use reservation is only process-local synthetic state, not authorization.
"""
from copy import deepcopy
from datetime import timedelta
import re

from national_partial_observation_fixture import SCOPE, _ids, _timestamp, rehearse
from national_partial_custody_fixture import canonical, digest

WINDOW_SECONDS = 60  # Illustrative fixture budget, not an approved runtime SLA.
PHASES = ("unresolved_after_retries", "ordinary_final_path", "aborted")
RETRY_OUTCOMES = ("empty", "transport_error", "invalid_response", "unknown")


class DiagnosticSession:
    """One bounded fixture plan per synthetic terminal scan, no network dispatch."""

    def __init__(self, *, run_id, scope, observed_at, terminal_at, initial_ids,
                 observed_ids, integrity_verified, baseline, phase,
                 prior_final_attempts, safety_stop, unresolved_retry_receipts):
        if type(run_id) is not str or re.fullmatch(r"FXRUN[0-9]{4}", run_id) is None:
            raise ValueError("invalid fixture run")
        if type(phase) is not str or phase not in PHASES:
            raise ValueError("invalid terminal phase")
        if type(prior_final_attempts) is not int or prior_final_attempts not in (0, 1):
            raise ValueError("invalid prior final attempt count")
        if type(safety_stop) is not bool:
            raise ValueError("invalid safety stop")
        if _timestamp(terminal_at) < _timestamp(observed_at):
            raise ValueError("terminal time before capture")
        self._inputs = deepcopy(dict(scope=scope, observed_at=observed_at,
                                     initial_ids=initial_ids, observed_ids=observed_ids,
                                     integrity_verified=integrity_verified, baseline=baseline))
        # Reuse the positive-only classifier; reject unknown or invalid integrity.
        self._result = rehearse(**self._inputs, final_status="not_run")
        initial = _ids(initial_ids)
        observed = _ids(observed_ids, allow_empty=True)
        missing = initial - observed
        if type(unresolved_retry_receipts) is not dict:
            raise ValueError("invalid unresolved retry receipt map")
        if set(unresolved_retry_receipts) != missing:
            raise ValueError("unresolved receipt roster mismatch")
        for outcomes in unresolved_retry_receipts.values():
            if (type(outcomes) is not list or not 1 <= len(outcomes) <= 3 or
                    any(type(o) is not str or o not in RETRY_OUTCOMES for o in outcomes)):
                raise ValueError("invalid synthetic retry outcomes")

        self._terminal = _timestamp(terminal_at)
        self._deadline = self._terminal + timedelta(seconds=WINDOW_SECONDS)
        self._plan_pin = digest(canonical({
            "domain": "fixture-final-inventory-plan-v1", "run_id": run_id,
            "terminal_at": terminal_at, "phase": phase,
            "prior_final_attempts": prior_final_attempts, "safety_stop": safety_stop,
            "inputs": self._inputs, "retry_receipts": unresolved_retry_receipts,
        }))
        self._run_id = run_id
        self._scope = scope
        self._reserved_at = None
        self._token = None
        self._used = 0
        self._state = "not_eligible"
        if safety_stop or phase == "aborted":
            self._reason = "safety_stop"
        elif prior_final_attempts or phase == "ordinary_final_path" or not missing:
            self._reason = "ordinary_or_already_attempted_final"
        elif not observed:
            self._reason = "no_positive_observation"
        elif any(outcomes != ["empty", "empty", "empty"]
                 for outcomes in unresolved_retry_receipts.values()):
            self._reason = "retry_evidence_incomplete_or_unsafe"
        else:
            self._state = "ready_fixture"
            self._reason = "clean_unresolved_after_fixture_retries"

    @property
    def report(self):
        # No live authorization, attempt-ledger inference or source completeness.
        return {
            "fixture_run_id": self._run_id,
            "plan_sha256": self._plan_pin,
            "diagnostic_state": self._state,
            "reason": self._reason,
            "additional_metadata_reservations": self._used,
            "remaining_fixture_reservations": int(self._state == "ready_fixture"),
            "actual_source_requests": 0,
            "actual_attempt_status": "unknown_no_attempt_ledger",
            "production_authority": False,
            "runtime_permission": False,
            "snapshot_written": False,
            "manifest_written": False,
            "archive_changed": False,
            "change_event_allowed": False,
            "positive_observation": deepcopy(self._result),
        }

    def reserve(self, *, now):
        """Consume the only synthetic slot before any hypothetical outcome."""
        if self._state != "ready_fixture":
            raise ValueError("no diagnostic reservation available")
        instant = _timestamp(now)
        if not self._terminal <= instant < self._deadline:
            self._state, self._reason = "closed", "outside_fixture_window"
            raise ValueError("outside fixture diagnostic window")
        self._used = 1
        self._reserved_at = instant
        self._state = "reserved_fixture"
        self._reason = "one_slot_consumed"
        self._token = digest(canonical({
            "domain": "fixture-final-inventory-reservation-v1",
            "plan": self._plan_pin, "reserved_at": now,
            "scope": self._scope, "purpose": "same_layer_ids_only",
        }))
        return {
            "fixture_run_id": self._run_id, "scope": self._scope,
            "reservation_sha256": self._token,
            "purpose": "same_layer_ids_only",
            "query_shape": {"where": "1=1", "returnIdsOnly": "true",
                            "returnGeometry": "false", "f": "json"},
            "max_fixture_logical_attempts": 1,
            "deadline_utc": self._deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "dispatch_allowed": False,
        }

    def close_unknown(self):
        """Lost/unavailable outcome consumes reservation, never retries."""
        if self._state != "reserved_fixture":
            raise ValueError("no outstanding fixture reservation")
        self._state, self._reason = "closed", "outcome_unknown"
        self._result = rehearse(**self._inputs, final_status="failed")
        return self.report

    def finish(self, *, reservation_sha256, run_id, scope, received_at,
               outcome, final_ids=None):
        """Bind one supplied synthetic receipt, not a request or transport tool."""
        if self._state != "reserved_fixture":
            raise ValueError("no outstanding fixture reservation")
        self._state, self._reason = "closed", "invalid_or_unverified_receipt"
        self._result = rehearse(**self._inputs, final_status="failed")
        if (type(reservation_sha256) is not str or reservation_sha256 != self._token or
                type(run_id) is not str or run_id != self._run_id or
                type(scope) is not str or scope != self._scope):
            raise ValueError("receipt binding mismatch")
        instant = _timestamp(received_at)
        if not self._reserved_at <= instant <= self._deadline:
            raise ValueError("receipt outside fixture window")
        if type(outcome) is not str or outcome not in ("observed", "failed"):
            raise ValueError("invalid synthetic outcome")
        # A failed/malformed/empty/duplicate inventory cannot become positive data.
        result = rehearse(**self._inputs, final_status=outcome, final_ids=final_ids)
        self._result = result
        self._reason = "diagnostic_observed" if outcome == "observed" else "diagnostic_failed"
        return self.report
