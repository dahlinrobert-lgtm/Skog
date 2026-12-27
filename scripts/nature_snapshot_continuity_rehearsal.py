"""Pure, synthetic-only observation/transition contract; no live I/O or activation.

The immutable return value models a proposed commit, not durable storage or
an atomic compare-and-swap implementation. Use only explicit synthetic fixtures.
"""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import re

MAX_BYTES = 65_536
MAX_RECORDS = 256
SOURCES = ("synthetic-project-layer", "synthetic-diary-search")
ID = re.compile(r"synthetic-[a-z0-9-]{1,48}")
DIGEST = re.compile(r"[0-9a-f]{64}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
FIELDS = {"schema", "source", "run_id", "observed_at", "complete", "expected_count", "records"}


@dataclass(frozen=True)
class Intent:
    source: str
    run_id: str
    observed_at: str
    sha256: str
    expected_revision: int


@dataclass(frozen=True)
class Observation:
    intent: Intent
    raw: bytes
    disposition: str


@dataclass(frozen=True)
class Transition:
    run_id: str
    observed_at: str
    key: str
    kind: str
    before: str | None
    after: str | None


@dataclass(frozen=True)
class Ledger:
    source: str
    revision: int = 0
    baseline_exists: bool = False
    # Canonically sorted, immutable key/content pairs.
    state: tuple[tuple[str, str], ...] = ()
    observations: tuple[Observation, ...] = ()
    transitions: tuple[Transition, ...] = ()


@dataclass(frozen=True)
class Decision:
    code: str
    ledger: Ledger
    new_transitions: tuple[Transition, ...] = ()


def new_ledger(source: str) -> Ledger:
    if source not in SOURCES:
        raise ValueError("synthetic source required")
    return Ledger(source)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _nonfinite(_):
    raise ValueError("nonfinite JSON")


def _stamp(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError("canonical UTC required")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def _id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _parse(intent: Intent, raw: bytes):
    if (
        intent.source not in SOURCES or not _id(intent.run_id)
        or type(intent.expected_revision) is not int or intent.expected_revision < 0
        or not isinstance(intent.sha256, str) or not DIGEST.fullmatch(intent.sha256)
        or type(raw) is not bytes or not 1 <= len(raw) <= MAX_BYTES
        or hashlib.sha256(raw).hexdigest() != intent.sha256
    ):
        raise ValueError("invalid intent or bytes")
    _stamp(intent.observed_at)
    body = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_nonfinite)
    if (
        type(body) is not dict or set(body) != FIELDS
        or type(body["schema"]) is not int or body["schema"] != 1
        or body["source"] != intent.source or body["run_id"] != intent.run_id
        or body["observed_at"] != intent.observed_at
        or type(body["complete"]) is not bool
        or type(body["expected_count"]) is not int
        or not 0 <= body["expected_count"] <= MAX_RECORDS
        or type(body["records"]) is not list or len(body["records"]) > MAX_RECORDS
    ):
        raise ValueError("invalid body or envelope mismatch")
    records = {}
    for row in body["records"]:
        if (
            type(row) is not dict or set(row) != {"id", "value"}
            or not _id(row["id"]) or not _id(row["value"])
            or row["id"] in records
        ):
            raise ValueError("invalid or duplicate synthetic record")
        records[row["id"]] = row["value"]
    # This is a declared synthetic completeness signal, never proof of live coverage.
    complete = body["complete"] and body["expected_count"] == len(records)
    # Conservative empty-project guard: an empty source response cannot erase everything.
    if intent.source == "synthetic-project-layer" and not records:
        complete = False
    return records, complete


def propose(ledger: Ledger, intent: Intent, raw: bytes) -> Decision:
    """Validate an input and derive a new immutable ledger, or leave it unchanged.

    The caller must pass the latest trusted Ledger. CAS below is simulated,
    not a synchronization primitive. Late evidence is held for separate replay.
    """
    if not isinstance(ledger, Ledger) or ledger.source not in SOURCES:
        raise ValueError("trusted synthetic ledger required")
    if not isinstance(intent, Intent) or intent.source != ledger.source:
        return Decision("HOLD_SOURCE", ledger)
    try:
        records, complete = _parse(intent, raw)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return Decision("HOLD_INVALID", ledger)
    for prior in ledger.observations:
        if prior.intent.run_id == intent.run_id:
            if prior.intent == intent and prior.raw == raw:
                return Decision("REPLAY", ledger)
            return Decision("HOLD_RUN_CONFLICT", ledger)
    if intent.expected_revision != ledger.revision:
        return Decision("HOLD_STALE_REVISION", ledger)
    if ledger.observations and _stamp(intent.observed_at) <= _stamp(ledger.observations[-1].intent.observed_at):
        return Decision("HOLD_LATE_OBSERVATION", ledger)
    if not complete:
        disposition = "QUARANTINED_INCOMPLETE"
        baseline = ledger.baseline_exists
        state = ledger.state
        delta = ()
    elif not ledger.baseline_exists:
        disposition = "BASELINE"
        baseline = True
        state = tuple(sorted(records.items()))
        delta = ()
    else:
        disposition = "OBSERVED"
        baseline = True
        previous = dict(ledger.state)
        changes = []
        for key in sorted(records):
            before, after = previous.get(key), records[key]
            if before != after:
                changes.append(Transition(intent.run_id, intent.observed_at, key,
                                          "added" if before is None else "updated", before, after))
        if ledger.source == "synthetic-project-layer":
            for key in sorted(previous.keys() - records.keys()):
                changes.append(Transition(intent.run_id, intent.observed_at, key,
                                          "removed_from_source", previous[key], None))
            state = tuple(sorted(records.items()))
        else:
            # Search-window absence is never a removal or inferred cancellation.
            previous.update(records)
            state = tuple(sorted(previous.items()))
        delta = tuple(changes)
    receipt = Observation(intent, raw, disposition)
    result = Ledger(ledger.source, ledger.revision + 1, baseline, state,
                    ledger.observations + (receipt,), ledger.transitions + delta)
    return Decision(disposition, result, delta)
