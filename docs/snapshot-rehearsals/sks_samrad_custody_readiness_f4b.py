"""Offline-only readiness cross-check of existing custody and separate national fixture.

No national migration, remote Git operations, source access or production authority.
"""
from dataclasses import asdict, dataclass

from scripts.samrad_archive_custody import git, identity
from scripts.samrad_archive_receipt import canonical, digest, sha, utc
from scripts.samrad_archive_writer import qualify_ruleset
from scripts.samrad_committed_history import read_committed_history
from scripts.samrad_receipt_ledger import recovery_status
from scripts.samrad_snapshot_reader import freshness

import sks_samrad_historical_membership_f4a as f4a
from sks_daily_semantic_parity_f3 import need

FORMAT="sks-existing-custody-readiness-fixture-v1"
BLOCKERS=(
    "native_configured_scope_not_national_reconciliation",
    "national_original_custody_and_scope_adapter_missing",
    "authenticated_plan_receipt_and_anchor_custody_missing",
    "trusted_shared_control_and_remote_cas_unqualified",
    "provider_delivery_and_rights_held",
    "customer_publication_held",
)


@dataclass(frozen=True)
class CustodyPins:
    seed: str
    scope_hash: str
    tail: str
    observed_head: str
    manifest_sha256: str
    archive_sha256: str
    latest_sha256: str
    ruleset_sha256: str
    observed_at: str
    max_age_seconds: int


@dataclass(frozen=True)
class Existing:
    status: str
    scope_hash: str
    observed_head: str
    tail: str
    members: int | None=None
    receipt_count: int | None=None
    last_checked_at: str | None=None
    latest_freshness: str | None=None
    source_total_reconciled: bool | None=None
    publication_authorized: bool=False


@dataclass(frozen=True)
class Review:
    status: str
    existing: Existing
    national_status: str | None
    national_observed_day: str | None
    blockers: tuple
    national_migration_authorized: bool=False
    production_authorized: bool=False
    dispatch_authorized: bool=False
    publication_authorized: bool=False


def custody_pin(pins):
    """Digest binds fixture assertions; not signature, authentication or approval."""
    need(type(pins) is CustodyPins,"custody_pins")
    identity(pins.seed);identity(pins.observed_head)
    for value in (pins.scope_hash,pins.tail,pins.manifest_sha256,pins.archive_sha256,
                  pins.latest_sha256,pins.ruleset_sha256):
        digest(value)
    utc(pins.observed_at)
    need(type(pins.max_age_seconds) is int and pins.max_age_seconds>0,"age")
    return sha(canonical([FORMAT,asdict(pins)]))


def inspect_existing(ledger,reader_repo,baseline_data,pins,pin,ruleset):
    """Exact local existing authoritative membership contract, not actual remote authority."""
    need(digest(pin)==custody_pin(pins),"independent_custody_pin")
    need(type(ruleset) is dict and sha(canonical(ruleset))==pins.ruleset_sha256,
         "ruleset_pin")
    qualify_ruleset(ruleset)
    need(git(reader_repo,"rev-parse","HEAD").decode("ascii").strip()==pins.observed_head,
         "reader_head")
    state=recovery_status(ledger,pins.seed,pins.scope_hash,pins.tail,pins.observed_head)
    if state["status"]!="settled_local_only":
        # No fallback to a legacy mirror or glob during a pending/diverged state.
        return Existing(state["status"],pins.scope_hash,pins.observed_head,pins.tail)
    result=read_committed_history(
        ledger,reader_repo,pins.seed,pins.scope_hash,pins.tail,pins.observed_head,
        baseline_data,{"manifest_sha256":pins.manifest_sha256,
                       "archive_sha256":pins.archive_sha256,"latest_sha256":pins.latest_sha256},
        pins.observed_at,pins.max_age_seconds)
    need(result["head"]==pins.observed_head and result["tail"]==pins.tail
         and result["publication_authorized"] is False
         and len(result["rows"])==result["seed_count"]+result["receipt_count"],
         "existing_membership")
    checked=result["rows"][-1][1]["checked_at"]
    age=freshness(checked,pins.observed_at,pins.max_age_seconds)
    # Repeat anchor/head observation after membership read; no distributed atomicity claim.
    need(recovery_status(ledger,pins.seed,pins.scope_hash,pins.tail,pins.observed_head)==state
         and git(reader_repo,"rev-parse","HEAD").decode("ascii").strip()==pins.observed_head,
         "existing_state_changed")
    return Existing("settled_local_only",pins.scope_hash,pins.observed_head,pins.tail,
                    len(result["rows"]),result["receipt_count"],checked,age,False)


def review(ledger,reader_repo,baseline_data,pins,pin,ruleset,
           control_path,budget_path,snapshot_path,control,plan,plan_pin,current,
           *,evidence=None,evidence_pin=None):
    """Review two separate fixture contracts; never adopt local history as national."""
    existing=inspect_existing(ledger,reader_repo,baseline_data,pins,pin,ruleset)
    if existing.status!="settled_local_only":
        return Review("HOLD",existing,None,None,("existing_custody_unsettled",)+BLOCKERS)
    national=f4a.project(control_path,budget_path,snapshot_path,control,plan,plan_pin,current,
                        evidence=evidence,proof=evidence_pin)
    need(national.publication_authorized is False and national.production_authorized is False
         and national.dispatch_authorized is False,"unexpected_fixture_authority")
    blockers=BLOCKERS
    if national.stale:
        blockers=("national_fixture_not_complete",)+blockers
    # Native receipt schema v1 hardcodes source_total_reconciled=false.
    # No mapping of a scope/hash or synthetic target into that receipt is allowed.
    return Review("HOLD",existing,national.status,national.observed_day,blockers)
