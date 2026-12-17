"""Integrated synthetic identity, clock, journal, checkpoint and head proof.

Separate test files/schema; never migrate or open production storage. The
retained witness is a process-local model, not an external authority. All
identity, policy, keys, time and revocation inputs are synthetic, and all
receipts deny actual execution. Unknown storage outcomes latch a local hold.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict
import sqlite3
import threading

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_clock_rehearsal as clock
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_head_proof_rehearsal as headproof
from scripts import rewetting_pilot_identity_rehearsal as identity
from scripts import rewetting_pilot_plan_only as base

JOURNAL_SQL = """CREATE TABLE integrated_fixture_journal(
    seq INTEGER PRIMARY KEY,
    request_sha256 TEXT UNIQUE NOT NULL,
    plan_sha256 TEXT UNIQUE NOT NULL,
    run_id TEXT UNIQUE NOT NULL,
    nonce TEXT UNIQUE NOT NULL,
    approval_id TEXT UNIQUE NOT NULL,
    challenge TEXT UNIQUE NOT NULL,
    policy_epoch INTEGER NOT NULL,
    custody_epoch INTEGER NOT NULL,
    policy_sha256 TEXT NOT NULL,
    requester_sha256 TEXT NOT NULL,
    approver_sha256 TEXT NOT NULL,
    identity_receipt_sha256 TEXT NOT NULL,
    head_proof_sha256 TEXT NOT NULL,
    timing_sha256 TEXT NOT NULL,
    decision TEXT NOT NULL
)"""
CHECKPOINT_SQL = """CREATE TABLE integrated_fixture_checkpoint(
    id INTEGER PRIMARY KEY CHECK(id=1),
    generation INTEGER NOT NULL,
    journal_sha256 TEXT NOT NULL
)"""


def _digest(obj):
    return base.sha256(base.canonical_json(obj))


def _state(journal, checkpoint):
    durable._schema(journal, "integrated_fixture_journal", JOURNAL_SQL)
    durable._schema(checkpoint, "integrated_fixture_checkpoint", CHECKPOINT_SQL)
    rows = journal.execute("SELECT * FROM integrated_fixture_journal ORDER BY seq LIMIT ?",
                           (durable.MAX_ROWS+1,)).fetchall()
    approval.require(len(rows) <= durable.MAX_ROWS, "integrated_fixture_capacity")
    for pos, r in enumerate(rows, 1):
        approval.require(type(r[0]) is int and r[0] == pos
                         and all(approval._hex(r[i],64) for i in (1,2,9,10,11,12,13,14))
                         and all(approval._hex(r[i],32) for i in (4,5,6))
                         and type(r[3]) is str and r[3].isascii() and r[3].isdecimal()
                         and 0 < len(r[3]) <= 20 and r[3][0] != "0"
                         and all(type(r[i]) is int and 0 < r[i] <= approval.MAX_EPOCH for i in (7,8))
                         and r[15] in ("allow","deny"), "invalid_integrated_fixture_row")
    head = (len(rows), durable._digest(rows))
    pins = checkpoint.execute("SELECT id,generation,journal_sha256 FROM integrated_fixture_checkpoint LIMIT 2").fetchall()
    approval.require(pins == [(1,*head)], "integrated_checkpoint_mismatch")
    return rows, head


def initialize_fixture(journal, checkpoint):
    """Exclusive fresh setup; never invoked by reserve or recovery."""
    journal, checkpoint = durable._paths(journal, checkpoint)
    approval.require(not journal.exists() and not checkpoint.exists(), "integrated_fixture_exists")
    for path, sql in ((journal,JOURNAL_SQL),(checkpoint,CHECKPOINT_SQL)):
        with path.open("xb"):
            pass
        with closing(durable._connect(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(sql)
            if path == checkpoint:
                db.execute("INSERT INTO integrated_fixture_checkpoint VALUES (1,0,?)", (durable._digest([]),))
            db.execute("COMMIT")


def _observe(journal_path, checkpoint_path):
    with closing(durable._connect(journal_path)) as journal, closing(durable._connect(checkpoint_path)) as checkpoint:
        journal.execute("BEGIN IMMEDIATE")
        checkpoint.execute("BEGIN IMMEDIATE")
        return _state(journal,checkpoint)[1]


def _fault(phase):
    """Private fault seam for local crash/acknowledgement tests."""


class IntegratedWitness:
    """Retained, serialized fixture head and sticky hold; no real recovery.

    Creation is genesis-only. Destroying this object and restoring both
    files loses the model's anti-rollback memory, as a negative control shows.
    A supervising fixture can explicitly mark an unknown worker outcome.
    """
    def __init__(self, journal, checkpoint, *, policy, custody_epoch,
                 requester_test_key, approver_test_key, head_test_key):
        self._setup(journal,checkpoint,policy=policy,custody_epoch=custody_epoch,
                    requester_test_key=requester_test_key,approver_test_key=approver_test_key,
                    head_test_key=head_test_key,expected_head=(0,durable._digest([])))

    def _setup(self, journal, checkpoint, *, policy, custody_epoch,
               requester_test_key, approver_test_key, head_test_key, expected_head):
        approval.require(type(expected_head) is tuple and len(expected_head)==2
                         and type(expected_head[0]) is int and 0<=expected_head[0]<=durable.MAX_ROWS
                         and approval._hex(expected_head[1],64),"invalid_integrated_fixture_pin")
        approval.require(type(policy) is identity.Policy
                         and type(custody_epoch) is int and 0 < custody_epoch <= approval.MAX_EPOCH,
                         "invalid_integrated_fixture_policy")
        keys = (requester_test_key,approver_test_key,head_test_key)
        approval.require(all(type(key) is bytes and len(key)==32 for key in keys)
                         and len(set(keys))==3, "integrated_fixture_keys_must_differ")
        self._paths=durable._paths(journal,checkpoint)
        self._policy=policy
        self._epoch=custody_epoch
        self._keys=keys
        self._head=expected_head
        self._held=False
        self._lock=threading.Lock()
        approval.require(_observe(*self._paths)==self._head,"integrated_fixture_pin_mismatch")

    @classmethod
    def _from_fixture_pin(cls,journal,checkpoint,*,expected_head,**kwargs):
        """Private local reattachment; caller must validate the third fixture history.

        Not enrollment, trusted recovery, or rollback-proof authority.
        """
        obj=cls.__new__(cls)
        obj._setup(journal,checkpoint,expected_head=expected_head,**kwargs)
        return obj

    def snapshot(self):
        with self._lock:
            return self._head,self._held

    def mark_unknown(self):
        """Supervisor fixture simulates an unknown worker outcome; no clearing."""
        with self._lock:
            self._held=True

    def _prepare(self, binding, requester_raw, requester_mac, owner_raw, owner_mac, *,
                request_raw, plan_raw, plan_expected, census_raw, census_expected,
                network_decision, samples, current_policies, revoked,
                head_expectation, head_raw, head_mac):
        """Pure fixture validation; caller serializes access to retained head."""
        approval.require(not self._held,"integrated_fixture_held")
        approval.require(type(binding) is identity.Binding
                         and type(head_expectation) is headproof.HeadExpectation
                         and type(current_policies) is tuple and len(current_policies)==3
                         and type(revoked) is tuple and len(revoked)==3,
                         "invalid_integrated_fixture_inputs")
        timing=clock.rehearse(request_raw,binding.request_sha256,plan_raw,plan_expected,
                              census_raw,census_expected,decision=network_decision,
                              activation=binding.activation,window=binding.window,samples=samples)
        # Expected head is compared to the independently retained fixture,
        # never adopted from caller proofs or restored files.
        prior=self._head
        approval.require((head_expectation.generation,head_expectation.journal_sha256)==prior
                         and head_expectation.epoch==self._epoch
                         and head_expectation.request_sha256==binding.request_sha256
                         and head_expectation.run_id==binding.activation.run_id,
                         "integrated_expected_head_mismatch")
        approval.require(head_expectation.issued_at<=samples[0].earliest_utc_epoch
                         and samples[0].latest_utc_epoch<head_expectation.expires_at,
                         "integrated_head_interval_mismatch")
        head_review=headproof.SyntheticHeadVerifier(head_expectation,fixture_key=self._keys[2]).verify_once(
            head_raw,head_mac,now_utc_epoch=samples[0].latest_utc_epoch)
        receipt=identity.SyntheticIdentityVerifier(
            self._policy,binding,requester_test_key=self._keys[0],
            approver_test_key=self._keys[1]).verify_once(
                requester_raw,requester_mac,owner_raw,owner_mac,current_policy=current_policies[0],
                approval_revoked=revoked[0],now_utc_epoch=samples[0].latest_utc_epoch,
                request_raw=request_raw,plan_raw=plan_raw,plan_expected=plan_expected,
                census_raw=census_raw,census_expected=census_expected,network_decision=network_decision)
        # Receipt built internally by the verifier, not supplied by caller.
        outcome=receipt["fixture_decision"]
        row=(prior[0]+1,binding.request_sha256,plan_expected.plan_sha256,
             binding.activation.run_id,binding.activation.nonce,binding.approval_id,
             head_expectation.challenge,self._policy.epoch,self._epoch,
             receipt["policy_sha256"],_digest(asdict(self._policy.requester)),
             _digest(asdict(self._policy.approver)),_digest(receipt),
             head_review["head_proof_sha256"],timing["sample_sha256"],outcome)
        return row

    def _result(self, row, successor, current_policies, revoked):
        """Deterministic expected receipt (no storage mutation)."""
        outcome=row[15]
        later_ok=all(type(p) is identity.Policy and p==self._policy and r is False
                     for p,r in zip(current_policies[1:],revoked[1:],strict=True))
        status=("synthetic_consumed_then_held" if not later_ok else
                "synthetic_terminal_denial" if outcome=="deny" else "synthetic_integrated_consumption_only")
        return {
            "schema":"pm027-synthetic-integrated-rehearsal-v1",
            "status":status,"fixture_decision":outcome,"fixture_consumed":True,
            "generation":successor[0],"journal_sha256":successor[1],
            "request_sha256":row[1],"approval_id":row[5],
            "policy_epoch":self._policy.epoch,"custody_epoch":self._epoch,
            "identity_receipt_sha256":row[12],"head_proof_sha256":row[13],
            "timing_sha256":row[14],
            "requester_authenticated":False,"owner_authenticated":False,
            "personal_mfa_verified":False,"independent_persons_verified":False,
            "trusted_policy_verified":False,"trusted_revocation_verified":False,
            "trusted_clock_verified":False,"trusted_owner_approval_verified":False,
            "witness_authenticated":False,"fresh_external_head_verified":False,
            "witness_durable_verified":False,"independent_checkpoint_custody_verified":False,
            "authoritative_ledger_verified":False,"source_contact_authorized":False,
            "execution_allowed":False,"live_enabled":False,"publication_allowed":False,
        }

    def reserve(self, binding, requester_raw, requester_mac, owner_raw, owner_mac, *,
                request_raw, plan_raw, plan_expected, census_raw, census_expected,
                network_decision, samples, current_policies, revoked,
                head_expectation, head_raw, head_mac):
        """Verify own expected binding, then durably record even a signed denial.

        Policy and revocation tuples correspond to the three hypothetical
        clock phases. Before-reservation invalidity rejects without mutation.
        Later revocation or unknown policy consumes the decision but holds.
        """
        with self._lock:
            row=self._prepare(binding,requester_raw,requester_mac,owner_raw,owner_mac,
                              request_raw=request_raw,plan_raw=plan_raw,plan_expected=plan_expected,
                              census_raw=census_raw,census_expected=census_expected,
                              network_decision=network_decision,samples=samples,
                              current_policies=current_policies,revoked=revoked,
                              head_expectation=head_expectation,head_raw=head_raw,head_mac=head_mac)
            prior=self._head
            duplicate=False
            try:
                paths=durable._paths(*self._paths)
                with closing(durable._connect(paths[0])) as journal, closing(durable._connect(paths[1])) as checkpoint:
                    journal.execute("BEGIN IMMEDIATE")
                    checkpoint.execute("BEGIN IMMEDIATE")
                    rows,observed=_state(journal,checkpoint)
                    approval.require(observed==prior,"integrated_local_head_mismatch")
                    approval.require(len(rows)<durable.MAX_ROWS,"integrated_fixture_capacity")
                    duplicate=any(any(old[i]==row[i] for i in range(1,7)) for old in rows)
                    if not duplicate:
                        journal.execute("INSERT INTO integrated_fixture_journal VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",row)
                        successor=(row[0],durable._digest(rows+[row]))
                        _fault("before_journal_commit")
                        journal.execute("COMMIT")
                        _fault("after_journal_commit")
                        cas=checkpoint.execute("UPDATE integrated_fixture_checkpoint SET generation=?,journal_sha256=? "
                                               "WHERE id=1 AND generation=? AND journal_sha256=?",(*successor,*prior))
                        approval.require(cas.rowcount==1,"integrated_checkpoint_cas_failed")
                        _fault("before_checkpoint_commit")
                        checkpoint.execute("COMMIT")
                        _fault("after_checkpoint_commit")
                if not duplicate:
                    approval.require(_observe(*paths)==successor,"integrated_readback_mismatch")
                    _fault("before_witness_advance")
                    self._head=successor
                    _fault("after_witness_advance")
            except (sqlite3.Error,OSError,RuntimeError,approval.ProposalRejected):
                self._held=True
                raise approval.ProposalRejected("integrated_storage_hold") from None
            approval.require(not duplicate,"integrated_fixture_duplicate_consumption")
            result=self._result(row,successor,current_policies,revoked)
            if result["status"]=="synthetic_consumed_then_held":
                self._held=True
            return result
