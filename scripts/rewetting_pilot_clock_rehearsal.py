"""Synthetic timing-only contract; no clock source, authority, or transport.

The supplied intervals are fixture claims, never authenticated time. The
review cannot reserve anything or permit execution. A future independent
authority must establish sample custody, freshness, uncertainty limits,
actual elapsed time and expiry at each real boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_plan_only as base

PHASES = ("before_reservation", "after_reservation", "before_contact")


@dataclass(frozen=True)
class SyntheticTimeSample:
    request_sha256: str
    run_id: str
    phase: str
    earliest_utc_epoch: int
    latest_utc_epoch: int

    def __post_init__(self):
        approval.require(approval._hex(self.request_sha256, 64),
                         "invalid_clock_request_binding")
        approval.require(type(self.run_id) is str and self.run_id.isascii()
                         and self.run_id.isdecimal() and 0 < len(self.run_id) <= 20
                         and self.run_id[0] != "0", "invalid_clock_run_binding")
        approval.require(type(self.phase) is str and self.phase in PHASES,
                         "invalid_clock_phase")
        approval.require(approval._timestamp(self.earliest_utc_epoch)
                         and approval._timestamp(self.latest_utc_epoch)
                         and self.earliest_utc_epoch <= self.latest_utc_epoch,
                         "invalid_clock_interval")


def rehearse(raw, expected_sha256, plan_raw, plan_expected, census_raw, census_expected, *,
             decision, activation, window, samples):
    """Check all three hypothetical intervals against the exact pending request.

    Intervals are inclusive; expiry is exclusive. Nonoverlapping, strictly
    ordered intervals are deliberately conservative in this rehearsal: the
    same sample or uncertain ordering cannot stand in for a subsequent check.
    The full existing observation budget must fit strictly before expiry,
    measured from the latest possible claimed pre-contact time. No sample is
    real time and no actual I/O or reservation occurs.
    """
    approval.require(type(samples) is tuple and len(samples) == len(PHASES)
                     and all(type(s) is SyntheticTimeSample for s in samples),
                     "invalid_clock_samples")
    approval.validate_request(raw, expected_sha256, plan_raw, plan_expected,
                              census_raw, census_expected, decision=decision,
                              activation=activation, window=window,
                              now_utc_epoch=samples[0].earliest_utc_epoch)
    last = None
    for phase, sample in zip(PHASES, samples, strict=True):
        approval.require(sample.phase == phase and sample.request_sha256 == expected_sha256
                         and sample.run_id == activation.run_id, "clock_binding_mismatch")
        approval.require(window.issued_at_utc_epoch <= sample.earliest_utc_epoch
                         <= sample.latest_utc_epoch < window.expires_at_utc_epoch,
                         "clock_interval_outside_window")
        approval.require(last is None or sample.earliest_utc_epoch > last,
                         "clock_order_uncertain_or_replayed")
        last = sample.latest_utc_epoch
    # Scope is taken only from the exactly regenerated, validated proposal.
    budget = json.loads(raw)["scope"]["max_observation_seconds"]
    approval.require(type(budget) is int and budget == 30, "unexpected_observation_budget")
    approval.require(samples[-1].latest_utc_epoch + budget < window.expires_at_utc_epoch,
                     "insufficient_full_observation_window")
    return {
        "schema": "rewetting-synthetic-clock-rehearsal-v1",
        "status": "synthetic_timing_only",
        "request_sha256": expected_sha256,
        "activation_run_id": activation.run_id,
        "sample_sha256": base.sha256(base.canonical_json([
            {"phase": s.phase, "request_sha256": s.request_sha256, "run_id": s.run_id,
             "earliest_utc_epoch": s.earliest_utc_epoch, "latest_utc_epoch": s.latest_utc_epoch}
            for s in samples
        ])),
        "observation_budget_seconds": budget,
        "clock_source_selected": False,
        "trusted_clock_verified": False,
        "sample_freshness_authenticated": False,
        "trusted_owner_approval_verified": False,
        "authoritative_ledger_verified": False,
        "reservation_performed": False,
        "source_contact_authorized": False,
        "execution_allowed": False,
        "live_enabled": False,
        "publication_allowed": False,
    }
