"""Synthetic composition of two existing custody fixtures; no real authority."""
from dataclasses import dataclass
from pathlib import Path
import os

import enrollment_custody_rehearsal as custody
from enrollment_admission_rehearsal import rehearse

NAMESPACE = "mock-enrollment-custody-01"


@dataclass(frozen=True)
class Scope:
    namespace: str
    witness_path: Path
    ledger_path: Path


@dataclass(frozen=True)
class Observation:
    reason: str
    witness_state: str = "unknown"
    ledger_state: str = "unknown"
    disposition: str = "HOLD"
    enrollment_allowed: bool = False
    token_request_allowed: bool = False
    api_allowed: bool = False
    spend_allowed: bool = False
    independent_authority_verified: bool = False


def _bound(scope, namespace, witness_path, ledger_path):
    # Test-only caller-retained expected paths; not authenticated store identities.
    try:
        if type(scope) is not Scope or type(namespace) is not str:
            return False
        if scope.namespace != NAMESPACE or namespace != scope.namespace:
            return False
        if not (type(scope.witness_path) is type(Path()) and
                type(scope.ledger_path) is type(Path())):
            return False
        w, l = Path(witness_path).absolute(), Path(ledger_path).absolute()
        if (w != scope.witness_path or l != scope.ledger_path or
                w.is_symlink() or l.is_symlink() or
                w.resolve() == l.resolve() or os.path.samefile(w, l)):
            return False
        return True
    except (OSError, TypeError, ValueError):
        return False


def reconcile(scope, *, namespace, witness_path, ledger_path):
    """Read-only observation; never infer completion or repair from a disk copy."""
    if not _bound(scope, namespace, witness_path, ledger_path):
        return Observation("scope_unknown")
    w = custody.inspect(witness_path).state
    l = custody.inspect(ledger_path).state
    if w == "spent" and l == "spent":
        return Observation("both_spent_outcome_unknown", w, l)
    if w == "spent":
        return Observation("reserved_unresolved_no_retry", w, l)
    if w == "unused" and l == "unused":
        return Observation("both_unused_fixture_only", w, l)
    return Observation("divergent_or_unavailable", w, l)


def attempt(scope, packet, *, namespace, witness_path, ledger_path, now, stop=False):
    """Consume the separate fixture *before* touching enrollment ledger.

    No actual handoff. No automatic retry, finalization or adoption.
    """
    if stop is not False:
        return Observation("stop")
    if not _bound(scope, namespace, witness_path, ledger_path):
        return Observation("scope_unknown")
    if (rehearse(packet, now=now, custody="unused").reason
            != "synthetic_consumption_only" or packet != custody.FIXTURE):
        return Observation("fixture_rejected")
    # Read preflight advisory only, CAS in witness is the actual local arbitration.
    pre = reconcile(scope, namespace=namespace, witness_path=witness_path,
                    ledger_path=ledger_path)
    if pre.reason != "both_unused_fixture_only":
        return pre
    w = custody.consume(witness_path, packet, now=now)
    if not w.synthetic_commit_observed:
        return Observation("witness_not_confirmed", w.state)
    # This marker is already committed; any later error leaves the attempt spent.
    l = custody.consume(ledger_path, packet, now=now)
    if l.synthetic_commit_observed:
        return Observation("synthetic_two_commits_observed", "spent", "spent")
    return Observation("reserved_unresolved_no_retry", "spent", l.state)
