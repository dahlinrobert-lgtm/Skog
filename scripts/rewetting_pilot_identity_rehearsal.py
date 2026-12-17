"""Offline role/subject binding rehearsal. Test HMACs are NOT authentication.

Independent policy, revocation state, times and test keys are injected fixtures.
There is no actual issuer, MFA, trusted time, durable consumption or transport.
This module is deliberately not called by any live workflow or broker.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import hashlib
import hmac
import re
import threading

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_plan_only as base

DOMAIN = b"PM027-SYNTHETIC-IDENTITY-BINDING-V1\0"
SCOPE = "pm027-rewetting-readonly-fixture"
MAX_PROOF_BYTES = 4096


def _fixture_id(value):
    return type(value) is str and re.fullmatch(r"fixture-[a-z0-9][a-z0-9.-]{0,62}", value) is not None


@dataclass(frozen=True)
class Actor:
    issuer: str
    audience: str
    subject: str
    kind: str

    def __post_init__(self):
        approval.require(all(_fixture_id(v) for v in (self.issuer, self.audience, self.subject)),
                         "invalid_fixture_identity")
        approval.require(type(self.kind) is str and self.kind in ("service", "human"),
                         "invalid_fixture_actor_kind")


@dataclass(frozen=True)
class Policy:
    epoch: int
    requester: Actor
    approver: Actor

    def __post_init__(self):
        approval.require(type(self.epoch) is int and 0 < self.epoch <= approval.MAX_EPOCH,
                         "invalid_fixture_policy_epoch")
        approval.require(type(self.requester) is Actor and type(self.approver) is Actor,
                         "invalid_fixture_actor")
        approval.require(self.requester.kind == "service" and self.approver.kind == "human"
                         and self.requester.subject != self.approver.subject,
                         "fixture_role_separation_required")


@dataclass(frozen=True)
class Binding:
    request_sha256: str
    approval_id: str
    activation: approval.ActivationClaim
    window: approval.Window

    def __post_init__(self):
        approval.require(approval._hex(self.request_sha256, 64)
                         and approval._hex(self.approval_id, 32),
                         "invalid_fixture_request_binding")
        approval.require(type(self.activation) is approval.ActivationClaim
                         and type(self.window) is approval.Window,
                         "invalid_fixture_activation_window")


def _policy_digest(policy):
    approval.require(type(policy) is Policy, "invalid_fixture_policy")
    return base.sha256(base.canonical_json({"schema": "pm027-synthetic-policy-v1",
                                           "scope": SCOPE, **asdict(policy)}))


def _common(policy, binding):
    approval.require(type(policy) is Policy, "invalid_fixture_policy")
    approval.require(type(binding) is Binding, "invalid_fixture_binding")
    return {
        "schema": "pm027-synthetic-identity-proof-v1",
        "scope": SCOPE,
        "repository": base.REPOSITORY,
        "policy_epoch": policy.epoch,
        "policy_sha256": _policy_digest(policy),
        "request_sha256": binding.request_sha256,
        "approval_id": binding.approval_id,
        "activation": asdict(binding.activation),
        "window": asdict(binding.window),
        "synthetic_only": True,
    }


def requester_bytes(policy, binding):
    """Fixture workload claim, not a token or real credential."""
    return base.canonical_json({**_common(policy, binding), "role": "requester",
                                "actor": asdict(policy.requester),
                                "auth_context": "fixture_workload", "action": "request_only"})


def approver_bytes(policy, binding, requester_raw, decision):
    """Fixture personal-approval claim binds the precise requester proof bytes."""
    approval.require(type(requester_raw) is bytes and 0 < len(requester_raw) <= MAX_PROOF_BYTES,
                     "invalid_fixture_requester_proof")
    approval.require(type(decision) is str and decision in ("allow", "deny"),
                     "invalid_fixture_decision")
    return base.canonical_json({**_common(policy, binding), "role": "approver",
                                "actor": asdict(policy.approver),
                                "auth_context": "fixture_personal_mfa",
                                "requester_proof_sha256": base.sha256(requester_raw),
                                "action": decision})


def fixture_mac(key, role, raw):
    approval.require(type(key) is bytes and len(key) == 32 and
                     type(role) is str and role in ("requester", "approver") and
                     type(raw) is bytes and 0 < len(raw) <= MAX_PROOF_BYTES,
                     "invalid_fixture_mac_input")
    return hmac.new(key, DOMAIN + role.encode("ascii") + b"\0" + raw,
                    hashlib.sha256).hexdigest()


class SyntheticIdentityVerifier:
    """One local decision, without durable or cross-process replay protection."""

    def __init__(self, policy, binding, *, requester_test_key, approver_test_key):
        self._requester = requester_bytes(policy, binding)
        self._allow = approver_bytes(policy, binding, self._requester, "allow")
        self._deny = approver_bytes(policy, binding, self._requester, "deny")
        fixture_mac(requester_test_key, "requester", self._requester)
        fixture_mac(approver_test_key, "approver", self._allow)
        approval.require(not hmac.compare_digest(requester_test_key, approver_test_key),
                         "fixture_role_keys_must_differ")
        self._policy = policy
        self._binding = binding
        self._requester_key = requester_test_key
        self._approver_key = approver_test_key
        self._consumed = False
        self._lock = threading.Lock()

    def verify_once(self, requester_raw, requester_mac, owner_raw, owner_mac, *,
                    current_policy, approval_revoked, now_utc_epoch, request_raw,
                    plan_raw, plan_expected, census_raw, census_expected, network_decision):
        """Revalidate exact prior proposal; match both distinct HMAC fixture claims.

        Current policy/revocation/time are externally supplied *test values*.
        A correctly MACed fixture owner denial also consumes this local fixture.
        """
        with self._lock:
            approval.require(not self._consumed, "fixture_identity_decision_consumed")
            approval.require(type(current_policy) is Policy and current_policy == self._policy
                             and approval_revoked is False, "fixture_policy_stale_or_revoked")
            b = self._binding
            approval.validate_request(request_raw, b.request_sha256, plan_raw, plan_expected,
                                      census_raw, census_expected, decision=network_decision,
                                      activation=b.activation, window=b.window,
                                      now_utc_epoch=now_utc_epoch)
            for role, raw, mac, key in (
                    ("requester", requester_raw, requester_mac, self._requester_key),
                    ("approver", owner_raw, owner_mac, self._approver_key)):
                approval.require(approval._hex(mac, 64) and
                                 hmac.compare_digest(fixture_mac(key, role, raw), mac),
                                 "fixture_identity_mac_mismatch")
            approval.require(requester_raw == self._requester and owner_raw in (self._allow, self._deny),
                             "fixture_identity_binding_mismatch")
            decision = "allow" if owner_raw == self._allow else "deny"
            self._consumed = True
            return {
                "schema": "pm027-synthetic-identity-review-v1",
                "status": "synthetic_identity_binding_only" if decision == "allow" else "synthetic_denied",
                "fixture_decision": decision,
                "fixture_decision_consumed": True,
                "request_sha256": b.request_sha256,
                "requester_proof_sha256": base.sha256(requester_raw),
                "owner_proof_sha256": base.sha256(owner_raw),
                "policy_sha256": _policy_digest(self._policy),
                "requester_authenticated": False,
                "owner_authenticated": False,
                "personal_mfa_verified": False,
                "independent_persons_verified": False,
                "trusted_policy_verified": False,
                "trusted_revocation_verified": False,
                "trusted_clock_verified": False,
                "trusted_owner_approval_verified": False,
                "authoritative_ledger_verified": False,
                "independent_checkpoint_custody_verified": False,
                "source_contact_authorized": False,
                "execution_allowed": False,
                "live_enabled": False,
                "publication_allowed": False,
            }
