"""Offline-only proposal and single-use rehearsal for a future pilot.

No signer, approval verifier, live execution, network access or publication.
Caller-supplied activation revision, artifact expiry and decision reference
are claims that must be reviewed independently. SQLite is only a local test
ledger; it is not authoritative, cross-run, rollback-proof or an approval.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
import sqlite3

from scripts import rewetting_pilot_artifact_review as artifact
from scripts import rewetting_pilot_egress_review as paired
from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_plan_only as base

NETWORK_CHOICE = "github_hosted_application_controls_only_explicit_risk_acceptance"
MAX_WINDOW_SECONDS = 15 * 60
MAX_REQUEST_BYTES = 16 * 1024
MAX_EPOCH = 4102444800  # 2100-01-01 UTC, only format guard, not trusted time
PROPOSED_WORKFLOW = ".github/workflows/rewetting-pilot-live-once.yml"
LEDGER_SQL = """CREATE TABLE rewetting_rehearsal_v1(
    request_sha256 TEXT PRIMARY KEY NOT NULL,
    plan_sha256 TEXT UNIQUE NOT NULL,
    nonce TEXT UNIQUE NOT NULL,
    activation_run_id TEXT UNIQUE NOT NULL,
    observed_at INTEGER NOT NULL
)"""


class ProposalRejected(ValueError):
    """Fixed diagnostic codes; never includes external records or raw bytes."""


def require(condition, code):
    if not condition:
        raise ProposalRejected(code)


def _hex(value, size):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{"+str(size)+r"}",value) is not None and value != "0"*size


def _timestamp(value):
    return type(value) is int and 0 < value <= MAX_EPOCH


@dataclass(frozen=True)
class DecisionBinding:
    recorded_revision: str
    paired_review_sha256: str
    choice: str = NETWORK_CHOICE

    def __post_init__(self):
        require(_hex(self.recorded_revision,40) and _hex(self.paired_review_sha256,64),
                "invalid_decision_binding")
        require(self.choice==NETWORK_CHOICE,"unsupported_runner_choice")


@dataclass(frozen=True)
class ActivationClaim:
    revision: str
    workflow_sha256: str
    run_id: str
    run_attempt: str
    nonce: str

    def __post_init__(self):
        require(_hex(self.revision,40) and _hex(self.workflow_sha256,64) and
                _hex(self.nonce,32),"invalid_activation_claim")
        require(type(self.run_id) is str and re.fullmatch(r"[1-9][0-9]{0,19}",self.run_id) is not None
                and self.run_attempt=="1","only_first_attempt_allowed")


@dataclass(frozen=True)
class Window:
    issued_at_utc_epoch: int
    expires_at_utc_epoch: int
    plan_artifact_expires_at_utc_epoch: int
    census_artifact_expires_at_utc_epoch: int

    def __post_init__(self):
        for value in (self.issued_at_utc_epoch,self.expires_at_utc_epoch,
                      self.plan_artifact_expires_at_utc_epoch,self.census_artifact_expires_at_utc_epoch):
            require(_timestamp(value),"invalid_time")
        require(0<self.expires_at_utc_epoch-self.issued_at_utc_epoch<=MAX_WINDOW_SECONDS,
                "invalid_request_window")
        require(self.expires_at_utc_epoch<=min(self.plan_artifact_expires_at_utc_epoch,
                                              self.census_artifact_expires_at_utc_epoch),
                "artifact_expiry_precedes_request_expiry")


def proposal(plan_raw, plan_expected, census_raw, census_expected, *, decision, activation, window):
    """Revalidate both source ZIPs and produce exact canonical request bytes.

    This proposal is pending approval and does NOT attest that the claimed
    activation workflow exists, was reviewed, or that its run is in progress.
    """
    require(type(decision) is DecisionBinding and type(activation) is ActivationClaim
            and type(window) is Window,"invalid_binding_type")
    try:
        reviewed=paired.review(plan_raw,plan_expected,census_raw,census_expected)
    except artifact.ReviewRejected:
        raise ProposalRejected("artifact_review_rejected") from None
    review_digest=base.sha256(base.canonical_json(reviewed))
    require(decision.paired_review_sha256==review_digest,"decision_review_mismatch")
    require(reviewed["remaining_gates"]==[
        "explicit_runner_network_decision","bind_reviewed_activation_revision_and_exact_plan",
        "verify_explicit_owner_approval_and_single_use_expiry"],"unresolved_observation_or_override")
    require(decision.recorded_revision not in (plan_expected.revision,census_expected.revision)
            and activation.revision not in (plan_expected.revision,census_expected.revision,
                                            decision.recorded_revision),"activation_revision_not_distinct")
    require(activation.run_id not in (plan_expected.run_id,census_expected.run_id),"activation_run_reused")
    canonical_plan=json.loads(gate.canonical_plan(plan_expected.revision))
    result={
        "schema":"rewetting-readonly-pilot-approval-request-v1",
        "status":"pending_trusted_owner_approval",
        "repository":base.REPOSITORY,
        "pair_review_sha256":review_digest,
        "plan":reviewed["plan"],
        "census":{k:reviewed["census"][k] for k in (
            "revision","run_id","run_attempt","artifact_id","archive_sha256","report_sha256","manifest_sha256")},
        "network_choice":{"choice":decision.choice,"documented_revision":decision.recorded_revision,
                          "network_level_enforcement_verified":False,"same_host_verified":False,
                          "trusted_decision_record_verified":False},
        "activation_claim":{"revision":activation.revision,"workflow_path":PROPOSED_WORKFLOW,
                            "workflow_sha256":activation.workflow_sha256,"ref":base.REF,
                            "run_id":activation.run_id,"run_attempt":"1","nonce":activation.nonce,
                            "activation_review_verified":False},
        "window":{"issued_at_utc_epoch":window.issued_at_utc_epoch,
                  "expires_at_utc_epoch":window.expires_at_utc_epoch,
                  "plan_artifact_expires_at_utc_epoch":window.plan_artifact_expires_at_utc_epoch,
                  "census_artifact_expires_at_utc_epoch":window.census_artifact_expires_at_utc_epoch,
                  "trusted_clock_verified":False},
        "scope":{"layer_url":canonical_plan["layer_url"],"query_url":canonical_plan["query_url"],
                 "layer_id":canonical_plan["layer_id"],"sequence":canonical_plan["sequence"],
                 "max_ids":canonical_plan["max_ids"],"max_attempts":canonical_plan["max_attempts"],
                 "retries":canonical_plan["retries"],"max_body_bytes":canonical_plan["max_body_bytes"],
                 "max_header_bytes_each":canonical_plan["max_header_bytes_each"],
                 "max_request_seconds":canonical_plan["max_request_seconds"],
                 "max_phase_seconds":canonical_plan["max_phase_seconds"],
                 "max_observation_seconds":canonical_plan["max_observation_seconds"],
                 "redirects":False,"proxy":False,"ipv6":False,"single_use":True},
        "trusted_owner_approval_verified":False,
        "source_contact_authorized":False,"execution_allowed":False,"live_enabled":False,
        "publication_allowed":False,
    }
    raw=base.canonical_json(result)
    require(len(raw)<=MAX_REQUEST_BYTES,"oversized_request")
    return raw


def validate_request(raw, expected_sha256, plan_raw, plan_expected, census_raw, census_expected, *,
                     decision, activation, window, now_utc_epoch):
    """Exact proposal+time check, but no approval validation."""
    require(type(raw) is bytes and 0<len(raw)<=MAX_REQUEST_BYTES and _hex(expected_sha256,64),
            "invalid_request_bytes")
    require(base.sha256(raw)==expected_sha256,"request_digest_mismatch")
    require(raw==proposal(plan_raw,plan_expected,census_raw,census_expected,
                          decision=decision,activation=activation,window=window),"request_scope_mismatch")
    require(_timestamp(now_utc_epoch) and
            window.issued_at_utc_epoch<=now_utc_epoch<window.expires_at_utc_epoch,
            "request_outside_window")


def reserve_rehearsal_once(db, raw, expected_sha256, plan_raw, plan_expected, census_raw, census_expected, *,
                           decision, activation, window, now_utc_epoch):
    """Atomic reservation in a *local rehearsal ledger*, never live authorization.

    A consumed rehearsal plan stays consumed in this database even after expiry.
    Unique plan digest, nonce, run ID and request digest prevent direct replay
    within the same ledger. A deleted/copied/rolled-back ledger is not trusted.
    """
    validate_request(raw,expected_sha256,plan_raw,plan_expected,census_raw,census_expected,
                     decision=decision,activation=activation,window=window,now_utc_epoch=now_utc_epoch)
    require(type(db) is sqlite3.Connection and not db.in_transaction,"invalid_rehearsal_ledger")
    try:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT type,sql FROM sqlite_master WHERE name='rewetting_rehearsal_v1'").fetchone()
        if row is None:
            db.execute(LEDGER_SQL)
        else:
            require(tuple(row)==("table",LEDGER_SQL),"unexpected_rehearsal_schema")
        require(db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' "
                           "AND tbl_name='rewetting_rehearsal_v1'").fetchone()[0]==0,
                "unexpected_rehearsal_trigger")
        db.execute("INSERT INTO rewetting_rehearsal_v1 VALUES (?,?,?,?,?)",
                   (expected_sha256,plan_expected.plan_sha256,activation.nonce,
                    activation.run_id,now_utc_epoch))
        db.execute("COMMIT")
    except (sqlite3.Error,ProposalRejected):
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise ProposalRejected("rehearsal_reservation_rejected") from None
    return {"schema":"rewetting-pilot-approval-rehearsal-v1",
            "status":"synthetic_reservation_only","request_sha256":expected_sha256,
            "plan_sha256":plan_expected.plan_sha256,"activation_run_id":activation.run_id,
            "trusted_owner_approval_verified":False,"authoritative_ledger_verified":False,
            "source_contact_authorized":False,"execution_allowed":False,
            "publication_allowed":False,"live_enabled":False}
