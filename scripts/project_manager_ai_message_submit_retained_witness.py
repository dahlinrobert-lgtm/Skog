"""Independent *reader path* and retained receipt rehearsal, never operational authority.

Only trusted disposable POSIX roots. The caller retains exact typed plan, anchor
and intent outside both roots. This is not a physically independent trust domain,
authenticated receipt, live writer lock, or a new submit/repair/retry route.
"""
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import tempfile

from project_manager_ai_message_broker_custody import CustodyError, canonical, digest, require
from project_manager_ai_message_broker_fixture import Head
from project_manager_ai_message_broker_witness import MAX_BYTES, _create
from project_manager_ai_message_submit_custody import (
    DIRECTORIES, MAX_RECORDS, ROOT_PREFIX, _bound,
)
from project_manager_ai_message_submit_fixture import _same

PILOT = "PM-036-PCP-DIRECT-RETURN-010"
WITNESS_PREFIX = "pm036-submit-retained-"


@dataclass(frozen=True)
class Anchor:
    sequence: int
    sha256: str
    primary: Head


@dataclass(frozen=True)
class Intent:
    binding: str
    prior: Anchor
    target: Head
    candidate: Anchor


@dataclass(frozen=True)
class Readout:
    reason: str
    anchor: Anchor | None = None
    primary: Head | None = None
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False
    actual_github_calls: int = 0


def _pin(expected, count):
    require(type(count) is int and 0 <= count <= len(expected.records), "primary_count")
    return expected.records[count - 1].candidate if count else expected.genesis


def _initial(expected):
    return Anchor(0, digest(canonical({"pilot": PILOT, "binding": expected.binding,
                                      "primary": asdict(expected.genesis)})), expected.genesis)


def initial_anchor(expected):
    """Pure genesis for a new disposable experiment; NOT a recovery reset."""
    return _initial(_bound(expected))


def _anchor(expected, anchor):
    require(type(anchor) is Anchor and type(anchor.sequence) is int
            and type(anchor.primary) is Head and type(anchor.sha256) is str
            and len(anchor.sha256) == 64 and all(c in "0123456789abcdef" for c in anchor.sha256)
            and type(anchor.primary.count) is int and 0 <= anchor.sequence <= anchor.primary.count
            and _same(anchor.primary, _pin(expected, anchor.primary.count)), "anchor_shape")
    require(anchor.sequence != 0 or _same(anchor, _initial(expected)), "anchor_genesis")
    return anchor


def _filename(sequence, kind="receipt"):
    return f"{kind}-{sequence:02d}.json"


def _receipt(expected, prior, target):
    _anchor(expected, prior)
    require(type(target) is Head and type(target.count) is int
            and prior.primary.count < target.count <= len(expected.records)
            and _same(target, _pin(expected, target.count)), "target_not_strict_forward")
    sequence = prior.sequence + 1
    fields = {"pilot": PILOT, "binding": expected.binding, "sequence": sequence,
              "prior": asdict(prior), "primary": asdict(target)}
    attempt = canonical({**fields, "kind": "attempt"})
    raw = canonical({**fields, "kind": "receipt", "attempt_sha256": digest(attempt)})
    require(0 < len(raw) <= MAX_BYTES and 0 < len(attempt) <= MAX_BYTES
            and sequence <= MAX_RECORDS, "receipt_capacity")
    return attempt, raw, Anchor(sequence, digest(raw), target)


def preview(expected, prior, target):
    """No reads or writes; retain exact candidate intent before witness append."""
    exact = _bound(expected)
    _, _, candidate = _receipt(exact, prior, target)
    return Intent(exact.binding, prior, target, candidate)


def _intent(expected, intent):
    require(type(intent) is Intent and type(intent.binding) is str, "intent_shape")
    attempt, raw, candidate = _receipt(expected, intent.prior, intent.target)
    require(intent.binding == expected.binding and _same(intent.candidate, candidate), "intent_binding")
    return attempt, raw


def _root(root, prefix):
    require(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "posix_fixture_only")
    path = Path(root).absolute()
    require(path.name.startswith(prefix) and path.parent.resolve() == Path(tempfile.gettempdir()).resolve()
            and path.is_dir() and not path.is_symlink(), "disposable_root_required")
    return path


def _names(path, limit, directories=False):
    found = set()
    try:
        with os.scandir(path) as items:
            for item in items:
                require(len(found) < limit and (item.is_dir(follow_symlinks=False) if directories
                        else item.is_file(follow_symlinks=False)), "inventory_extent_or_type")
                found.add(item.name)
    except OSError as error:
        raise CustodyError("inventory_unavailable") from error
    return found


def _read(path):
    # Trusted quiescent directories only; no claim about hostile path races.
    try:
        require(path.is_file() and not path.is_symlink(), "record_type")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        require(0 < len(raw) <= MAX_BYTES, "record_size")
        return raw
    except OSError as error:
        raise CustodyError("record_unavailable") from error


def _primary(path, expected):
    """Separate implementation: never invokes SubmitCustodyFixture.observe/_prefix/run_once."""
    root = _root(path, ROOT_PREFIX)
    require(_names(root, len(DIRECTORIES), True) == set(DIRECTORIES), "primary_dirs")
    found = set()
    for directory in DIRECTORIES:
        for name in _names(root / directory, MAX_RECORDS - len(found)):
            found.add((directory, name))
    prefix = expected.records[:len(found)]
    require(found == {(r.directory, r.name) for r in prefix}, "primary_nonprefix")
    for record in prefix:
        require(_read(root / record.directory / record.name) == record.raw, "primary_bytes")
    return _pin(expected, len(prefix))


def _witness(path, expected):
    root = _root(path, WITNESS_PREFIX)
    names = _names(root, 2 * MAX_RECORDS)
    complete, remainder = divmod(len(names), 2)
    exact_names = {_filename(i, k) for i in range(1, complete + 1)
                   for k in ("attempt", "receipt")}
    if remainder:
        exact_names.add(_filename(complete + 1, "attempt"))
    require(names == exact_names, "receipt_nonprefix")
    anchor = _initial(expected)
    pending = None
    for seq in range(1, complete + remainder + 1):
        attempt = _read(root / _filename(seq, "attempt"))
        # Only the planned count is taken as a candidate, never trusted as the
        # head. Reconstruct the exact entire attempt/receipt from the plan.
        try:
            count = json.loads(attempt)["primary"]["count"]
        except (ValueError, TypeError, KeyError, RecursionError, UnicodeError) as error:
            raise CustodyError("receipt_parse") from error
        target = _pin(expected, count)
        exact_attempt, exact_receipt, candidate = _receipt(expected, anchor, target)
        require(attempt == exact_attempt, "attempt_bytes")
        if seq > complete:
            pending = Intent(expected.binding, anchor, target, candidate)
        else:
            require(_read(root / _filename(seq)) == exact_receipt, "receipt_bytes")
            anchor = candidate
    return anchor, pending


class RetainedWitness:
    """A separate observer, not a second source of project authority.

    Call only after both writers have externally observed quiescence. The
    quiescent=True assertion is not a process lock or authenticated evidence.
    Receipt creation requires exclusive attempt marker, explicit pre-retained intent, exact witness prior
    and exact primary target. Reconciliation is read-only and never retries.
    """

    def __init__(self, primary_root, witness_root):
        self.primary = _root(primary_root, ROOT_PREFIX)
        self.witness = _root(witness_root, WITNESS_PREFIX)
        require(self.primary.resolve() != self.witness.resolve(), "separate_roots")

    def inspect(self, expected, retained, *, quiescent=False):
        """Read-only inspection; exact externally retained witness anchor required."""
        try:
            require(quiescent is True, "quiescence_required")
            exact = _bound(expected)
            _anchor(exact, retained)
            seen, pending = _witness(self.witness, exact)
            require(pending is None and _same(seen, retained), "retained_anchor_mismatch")
            primary = _primary(self.primary, exact)
        except (CustodyError, ValueError, TypeError, RecursionError, OSError):
            return Readout("divergent_or_unavailable")
        if primary.count < retained.primary.count:
            return Readout("primary_rollback", retained, primary)
        if not _same(primary, retained.primary):
            return Readout("unwitnessed_advance", retained, primary)
        return Readout("witnessed_prefix_visible" if retained.sequence else "genesis_visible_unresolved",
                       retained, primary)

    def retain_once(self, expected, intent, *, quiescent=False):
        """One exclusive local attempt and receipt creation. On ambiguous failure, stop."""
        require(quiescent is True, "quiescence_required")
        exact = _bound(expected)
        attempt, raw = _intent(exact, intent)
        prior, pending = _witness(self.witness, exact)
        require(pending is None and _same(prior, intent.prior), "retained_prior_mismatch")
        require(_same(_primary(self.primary, exact), intent.target), "primary_target_mismatch")
        _create(self.witness / _filename(intent.candidate.sequence, "attempt"), attempt)
        prior, pending = _witness(self.witness, exact)
        require(_same(prior, intent.prior) and _same(pending, intent), "attempt_marker_mismatch")
        require(_same(_primary(self.primary, exact), intent.target), "primary_changed_after_attempt")
        _create(self.witness / _filename(intent.candidate.sequence), raw)
        candidate, pending = _witness(self.witness, exact)
        require(pending is None and _same(candidate, intent.candidate), "candidate_receipt_mismatch")
        require(_same(_primary(self.primary, exact), intent.target), "primary_changed_after_receipt")
        return Readout("receipt_candidate_visible", intent.candidate, intent.target)

    def reconcile(self, expected, intent, *, quiescent=False):
        """Only exact pre-retained prior/candidate. No new anchor from disk."""
        try:
            require(quiescent is True, "quiescence_required")
            exact = _bound(expected)
            _intent(exact, intent)
            receipt, pending = _witness(self.witness, exact)
            require((_same(receipt, intent.prior) and (pending is None or _same(pending, intent)))
                    or (_same(receipt, intent.candidate) and pending is None), "unknown_receipt")
            primary = _primary(self.primary, exact)
        except (CustodyError, ValueError, TypeError, RecursionError, OSError):
            return Readout("divergent_or_unavailable")
        if primary.count < receipt.primary.count:
            return Readout("primary_rollback", receipt, primary)
        if not _same(primary, intent.target):
            return Readout("primary_target_unresolved", receipt, primary)
        if _same(receipt, intent.candidate):
            return Readout("receipt_candidate_visible", intent.candidate, primary)
        return Readout("attempt_visible_receipt_unresolved" if pending is not None else
                       "receipt_prior_unresolved", intent.prior, primary)
