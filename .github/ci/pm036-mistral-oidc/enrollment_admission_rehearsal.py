"""Inert synthetic admission rehearsal; no credentials, provider or I/O."""
from dataclasses import dataclass

# Abstract fixture labels, deliberately not JWTs, URLs, or actual account IDs.
PINS = {
    "owner_id": "mock-owner-01",
    "repo_id": "mock-identity-repo-01",
    "subject": "mock-exact-subject-01",
    "audience": "mock-enrollment-only",
    "caller_workflow": "mock-caller-01",
    "caller_revision": "mock-caller-revision-01",
    "job_workflow": "mock-reusable-01",
    "job_revision": "mock-job-revision-01",
    "ref": "mock-protected-main",
    "event": "mock-manual-event",
    "environment": "mock-protected-environment",
    "host": "mock-isolated-host",
    "route": "mock-confidential-route",
    "attempt_id": "mock-attempt-01",
}
FLAGS = ("independent_review", "protected_context", "route_qualified")
TIMES = ("approval_start", "approval_end", "proof_start", "proof_end")
FIELDS = frozenset(PINS) | frozenset(FLAGS) | frozenset(TIMES)
STATES = ("unused", "spent", "unknown")


@dataclass(frozen=True)
class Result:
    reason: str
    synthetic_next_state: str
    disposition: str = "HOLD"
    provider_verified: bool = False
    durable_custody_verified: bool = False
    enrollment_allowed: bool = False
    token_request_allowed: bool = False
    api_allowed: bool = False
    spend_allowed: bool = False


def rehearse(packet, *, now, custody, stop=False):
    """Model a single consumption, NOT a real admission or replay barrier."""
    if type(custody) is not str or custody not in STATES:
        return Result("invalid_custody", "unknown")
    if stop is not False:
        return Result("stop", custody)
    if custody != "unused":
        return Result("custody_not_unused", custody)
    if type(packet) is not dict or set(packet) != FIELDS:
        return Result("invalid_schema", custody)
    for key, expected in PINS.items():
        if type(packet[key]) is not str or packet[key] != expected:
            return Result("binding_mismatch", custody)
    if any(packet[key] is not True for key in FLAGS):
        return Result("condition_unverified", custody)
    if type(now) is not int or any(type(packet[k]) is not int for k in TIMES):
        return Result("invalid_clock", custody)
    a, b, p, q = (packet[k] for k in TIMES)
    # Fixed artificial epoch; limits are fixture choices, not vendor TTLs.
    if not (1000 <= a <= now < b <= 1200 and 0 < b-a <= 120):
        return Result("approval_window", custody)
    if not (a <= p <= now < q <= b and 0 < q-p <= 60):
        return Result("proof_window", custody)
    # Consume only the abstract attempt; no proof is minted or transferred.
    return Result("synthetic_consumption_only", "spent")
