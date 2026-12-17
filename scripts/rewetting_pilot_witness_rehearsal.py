"""Independent-head *model* around the two-file synthetic rehearsal.

The in-memory witness is retained across simulated local journal/checkpoint
restores. It is not a trusted service, durable, independently authenticated,
or protected from caller replacement. No live authority or transport.
"""
from __future__ import annotations

import sqlite3
import threading

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_plan_only as base


def _fault(phase):
    """Private fault-injection seam, not an external input."""


class SyntheticWitness:
    """One local fixture's separately retained head. Never construct in a retry."""

    def __init__(self, journal_path, checkpoint_path):
        self._paths = durable._paths(journal_path, checkpoint_path)
        self._lock = threading.Lock()
        self._head = (0, durable._digest([]))
        # Explicit genesis only: no enrollment of an existing consumption.
        approval.require(durable._observe(*self._paths) == self._head,
                         "witness_genesis_mismatch")

    def snapshot(self):
        with self._lock:
            return self._head

    def reserve(self, raw, expected_sha256, plan_raw, plan_expected,
                census_raw, census_expected, *, decision, activation, window, samples):
        """Compare retained head before local consumption; advance after readback.

        Unknown outcomes hold. The witness lock models a single serialized
        authority; it is not distributed, and competing legacy/local calls
        can cause a hold rather than a receipt. Never repairs a stale pair.
        """
        try:
            with self._lock:
                prior = self._head
                approval.require(durable._observe(*self._paths) == prior,
                                 "witness_local_head_mismatch")
                receipt = durable.reserve_fixture(
                    *self._paths, raw, expected_sha256,
                    plan_raw, plan_expected, census_raw, census_expected,
                    decision=decision, activation=activation, window=window, samples=samples)
                head = (receipt["generation"], receipt["journal_sha256"])
                approval.require(head[0] == prior[0]+1 and
                                 approval._hex(head[1],64) and head[1] != prior[1] and
                                 durable._observe(*self._paths) == head,
                                 "witness_successor_mismatch")
                approval.require(receipt["request_sha256"] == expected_sha256 and
                                 receipt["activation_run_id"] == activation.run_id and
                                 receipt["status"] == "synthetic_consumption_only" and
                                 receipt["execution_allowed"] is False,
                                 "unexpected_fixture_receipt")
                _fault("before_witness_advance")
                self._head = head
                _fault("after_witness_advance")
                return {
                    "schema":"rewetting-synthetic-witness-rehearsal-v1",
                    "status":"synthetic_witness_advance_only",
                    "prior_generation":prior[0],
                    "prior_journal_sha256":prior[1],
                    "generation":head[0],
                    "journal_sha256":head[1],
                    "request_sha256":expected_sha256,
                    "activation_run_id":activation.run_id,
                    "fixture_receipt_sha256":base.sha256(base.canonical_json(receipt)),
                    "independent_checkpoint_custody_verified":False,
                    "witness_durable_verified":False,
                    "witness_authenticated":False,
                    "authoritative_ledger_verified":False,
                    "trusted_clock_verified":False,
                    "trusted_owner_approval_verified":False,
                    "source_contact_authorized":False,
                    "execution_allowed":False,
                    "live_enabled":False,
                    "publication_allowed":False,
                }
        except (sqlite3.Error, OSError, RuntimeError, approval.ProposalRejected):
            raise approval.ProposalRejected("synthetic_witness_hold_or_rejected") from None


def reserve_with_witness(witness, *args, **kwargs):
    """No fallback to local-only reservation if witness absent/unavailable."""
    approval.require(type(witness) is SyntheticWitness, "synthetic_witness_required")
    return witness.reserve(*args, **kwargs)
