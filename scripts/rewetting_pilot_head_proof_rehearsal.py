"""Synthetic head proof binding, not an external witness or approval authority.

The key, challenge, expected head and UTC now are supplied test inputs. A
correct MAC alone is insufficient: compare exact independent expectation,
fresh challenge, scope and epoch. Process-local consumption is only a fixture.
No key provisioning, network, clock acquisition, storage writes or execution.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import re
import threading

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_plan_only as base

DOMAIN = b"PM027-SYNTHETIC-HEAD-PROOF-V1\0"
SCOPE = "pm027-rewetting-readonly-fixture"
MAX_PROOF_BYTES = 4096
MAX_FIXTURE_CHALLENGE_SECONDS = 10  # synthetic only, not a production clock policy


@dataclass(frozen=True)
class HeadExpectation:
    epoch: int
    generation: int
    journal_sha256: str
    request_sha256: str
    run_id: str
    challenge: str
    issued_at: int
    expires_at: int

    def __post_init__(self):
        approval.require(type(self.epoch) is int and 0 < self.epoch <= approval.MAX_EPOCH
                         and type(self.generation) is int and 0 <= self.generation <= 128,
                         "invalid_fixture_head")
        approval.require(approval._hex(self.journal_sha256,64) and
                         approval._hex(self.request_sha256,64) and
                         approval._hex(self.challenge,32), "invalid_fixture_head_binding")
        approval.require(type(self.run_id) is str and
                         re.fullmatch(r"[1-9][0-9]{0,19}",self.run_id) is not None,
                         "invalid_fixture_run")
        approval.require(approval._timestamp(self.issued_at) and
                         approval._timestamp(self.expires_at) and
                         0 < self.expires_at-self.issued_at <= MAX_FIXTURE_CHALLENGE_SECONDS,
                         "invalid_fixture_challenge_window")


def expected_bytes(expected):
    approval.require(type(expected) is HeadExpectation, "invalid_fixture_expectation")
    return base.canonical_json({
        "schema":"rewetting-synthetic-head-proof-v1",
        "scope":SCOPE,"repository":base.REPOSITORY,
        "epoch":expected.epoch,"generation":expected.generation,
        "journal_sha256":expected.journal_sha256,
        "request_sha256":expected.request_sha256,
        "run_id":expected.run_id,"run_attempt":"1",
        "challenge":expected.challenge,
        "issued_at":expected.issued_at,"expires_at":expected.expires_at,
        "synthetic_only":True,
    })


def fixture_mac(key, raw):
    """Test MAC; deliberately not an issuer, public endpoint or real key."""
    approval.require(type(key) is bytes and len(key)==32 and
                     type(raw) is bytes and 0<len(raw)<=MAX_PROOF_BYTES,
                     "invalid_fixture_mac_input")
    return hmac.new(key,DOMAIN+raw,hashlib.sha256).hexdigest()


class SyntheticHeadVerifier:
    """One bounded fixture challenge, never reused as a real authorization."""

    def __init__(self, expected, *, fixture_key):
        self._raw=expected_bytes(expected)
        self._key=fixture_key
        self._expected=expected
        fixture_mac(fixture_key,self._raw)  # validate fixture key format
        self._consumed=False
        self._lock=threading.Lock()

    def verify_once(self, raw, mac, *, now_utc_epoch):
        # No fallback to caller head, cached signature, missing time or
        # unsigned response. Check MAC before comparison, fixed diagnostics.
        with self._lock:
            approval.require(not self._consumed,"fixture_challenge_consumed")
            approval.require(approval._hex(mac,64) and
                             hmac.compare_digest(fixture_mac(self._key,raw),mac),
                             "fixture_mac_mismatch")
            approval.require(raw==self._raw,"fixture_head_binding_mismatch")
            approval.require(approval._timestamp(now_utc_epoch) and
                             self._expected.issued_at<=now_utc_epoch<self._expected.expires_at,
                             "fixture_head_challenge_expired")
            self._consumed=True
            return {
                "schema":"rewetting-synthetic-head-proof-review-v1",
                "status":"synthetic_head_binding_only",
                "head_proof_sha256":base.sha256(raw),
                "epoch":self._expected.epoch,
                "generation":self._expected.generation,
                "journal_sha256":self._expected.journal_sha256,
                "request_sha256":self._expected.request_sha256,
                "run_id":self._expected.run_id,
                "fixture_challenge_consumed":True,
                "witness_authenticated":False,
                "fresh_external_head_verified":False,
                "trusted_clock_verified":False,
                "independent_checkpoint_custody_verified":False,
                "authoritative_ledger_verified":False,
                "trusted_owner_approval_verified":False,
                "source_contact_authorized":False,
                "execution_allowed":False,
                "live_enabled":False,
                "publication_allowed":False,
            }
