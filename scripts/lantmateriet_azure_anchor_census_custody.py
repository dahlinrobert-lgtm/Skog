"""Offline-only drafting and comparison of two exact ARM census scopes.

Reuses the phase-A plan and reducer; no transport, login, permission check,
resource selection, issuance of owner approval or authoritative checkpoint.
The two phases require separate future owner decisions, never one combined run.
"""
from dataclasses import dataclass
from hashlib import sha256

from scripts.lantmateriet_azure_anchor_census_plan import (
    Scope, Rejected, _canonical, plan_digest, reduce_observations, MAX_REQUESTS,
)

_SCHEMA = "synthetic-property-custody-pair-v1"


@dataclass(frozen=True)
class CustodyPair:
    workload: Scope
    custody: Scope

    def __post_init__(self):
        a,b = self.workload,self.custody
        if type(a) is not Scope or type(b) is not Scope:
            raise Rejected("two exact candidate scopes required")
        # A separate subscription/account is a design prerequisite, not proof.
        # Account names are globally unique within this public Azure profile.
        if (a.subscription.lower() == b.subscription.lower()
                or a.account_id.rsplit("/",1)[1].lower() == b.account_id.rsplit("/",1)[1].lower()
                or (a.tenant.lower(),a.principal.lower()) == (b.tenant.lower(),b.principal.lower())
                or a.nonce == b.nonce or a.expires > b.not_before):
            raise Rejected("distinct candidate domains and ordered windows required")


def pair_digest(pair):
    """Private draft binding only; a change requires renewed review."""
    if type(pair) is not CustodyPair:
        raise Rejected("exact custody pair required")
    return sha256(_canonical({"schema":_SCHEMA,"workload":plan_digest(pair.workload),
        "custody":plan_digest(pair.custody),"max_requests_each":MAX_REQUESTS,
        "separate_owner_decisions_required":True,"live_authorized":False})).hexdigest()


def _review_flags(report):
    """Extract fixed tri-state observations, never infer effective permissions."""
    rows = {r["operation"]:r["metadata"] for r in report["rows"]
            if r["status"] == "observed_unverified"}
    a,c = rows.get("account",{}),rows.get("container",{})
    checks = {
        "shared_key_disabled":a.get("shared_key_allowed"),
        "anonymous_blob_access_disabled":a.get("public_blob_access_allowed"),
        "https_only":a.get("https_only"),
        "container_private":c.get("public_access"),
        "immutability_policy_present":c.get("has_immutability_policy"),
    }
    # Null means unobserved, not success. Container flag does not give lock
    # state, policy horizon, or exact version WORM.
    for k in ("shared_key_disabled","anonymous_blob_access_disabled"):
        checks[k] = None if checks[k] is None else not checks[k]
    v=checks["container_private"]
    checks["container_private"] = None if v is None else v == "None"
    return checks


def review_pair(pair, expected_pair_digest, workload_observations, custody_observations=()):
    """Compare separately supplied ordered phase-A observation prefixes.

    No raw responses, resource IDs, identity IDs, nonce or plan digest in
    result. A complete first phase is necessary, never sufficient for a
    separate owner-approved second phase. No authority claim even on success.
    """
    if pair_digest(pair) != expected_pair_digest:
        raise Rejected("private candidate pair binding mismatch")
    a=reduce_observations(pair.workload,workload_observations)
    complete=a["coverage"] == "all_responses_observed_unverified"
    if type(custody_observations) not in (tuple,list):
        raise Rejected("invalid custody observations")
    if custody_observations and not complete:
        raise Rejected("custody phase requires complete workload prefix and separate review")
    b=reduce_observations(pair.custody,custody_observations)
    flags=_review_flags(b)
    status=("adverse_custody_metadata" if False in flags.values()
            else "incomplete_or_unknown" if b["coverage"] != "all_responses_observed_unverified"
            or None in flags.values() else "metadata_review_required")
    return {"schema":"property_custody_pair_review_v1",
            "different_candidate_accounts":True,"different_candidate_subscriptions":True,
            "different_candidate_tenants":pair.workload.tenant.lower()!=pair.custody.tenant.lower(),
            "workload":a,"custody":b,"custody_metadata":flags,"candidate_status":status,
            "separate_owner_decisions_required":True,"administrative_independence_verified":False,
            "effective_permissions_verified":False,"exact_version_worm_verified":False,
            "fresh_head_custody_verified":False,"independent_restore_domain_verified":False,
            "person_independence_verified":False,"owner_authorized":False,"live_dispatch":False,
            "release":False,"decision":"HOLD"}
