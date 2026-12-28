"""D2.2f: bounded offline synthetic diary freshness/gap projection.

Replays the existing D2.2b evidence reducer, not its storage/collector.
Invented hours and limits only. No acquisition, customer release or alert.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json

from scripts import diary_incremental_cursor_rehearsal as d

EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)
MAX_TICK = 10000
MAX_AGE = 2  # fixture hours only, no production SLA or cadence
MAX_EVENTS = 48
MAX_BYTES = 16 * 1024 * 1024
MARKERS = ("pause", "resume", "missed", "derived")
COMPLETE = ("BASELINE", "WINDOW", "RECONCILE")
QUARANTINE = ("QUARANTINE_COVERAGE", "QUARANTINE_COUNTS")


@dataclass(frozen=True)
class Attempt:
    tick: int
    plan: bytes
    plan_pin: str
    pages: tuple[bytes, ...]
    receipt_pin: str


@dataclass(frozen=True)
class Marker:
    tick: int
    kind: str


@dataclass(frozen=True)
class Projection:
    scope_sha256: str
    stream_sha256: str
    as_of_tick: int
    status: str
    paused: bool
    gap_unresolved: bool
    last_complete_tick: int | None
    last_complete_receipt: str | None
    age_ticks: int | None
    last_attempt_tick: int | None
    last_attempt_code: str | None
    last_reconcile_tick: int | None
    last_reconcile_receipt: str | None
    last_derived_tick: int | None
    registration_cursor: int | None
    modification_cursor: int | None
    reconciled_fence: int | None
    revision: int
    sequence: int
    observed_versions: int
    observed_cases: int
    candidate_count: int
    case_history_sha256: str
    acquisition_allowed: bool = False
    notification_allowed: bool = False
    deletion_allowed: bool = False
    customer_release_allowed: bool = False


def tick_valid(tick):
    return type(tick) is int and 0 <= tick <= MAX_TICK


def timestamp(tick):
    d.require(tick_valid(tick), "fixture tick")
    return (EPOCH + timedelta(hours=tick)).strftime("%Y-%m-%dT%H:%M:%SZ")


def envelope_size(event):
    d.require(type(event) in (Attempt, Marker) and tick_valid(event.tick), "event shape")
    if type(event) is Marker:
        d.require(type(event.kind) is str and event.kind in MARKERS, "marker kind")
        return 0
    d.require(type(event.plan) is bytes and 0 < len(event.plan) <= d.MAX_RAW
              and d.token(event.plan_pin, d.HEX) and d.token(event.receipt_pin, d.HEX)
              and type(event.pages) is tuple and len(event.pages) <= d.MAX_PAGES
              and all(type(p) is bytes and 0 < len(p) <= d.MAX_RAW for p in event.pages),
              "attempt envelope")
    return len(event.plan) + sum(map(len, event.pages))


def event_pin(scope, event):
    """Fixture producer pin, not a signature or independently trusted authority.

    Bind marker and attempt to the exact declared scope and event order.
    Page arrival order is retained in this outer stream, unlike D2.2b's replay.
    """
    d.require(d.scope_valid(scope), "scope")
    envelope_size(event)
    body = {"scope": scope, "tick": event.tick}
    if type(event) is Marker:
        body.update(kind=event.kind)
    else:
        body.update(kind="attempt", plan_sha256=d.sha(event.plan),
                    plan_pin=event.plan_pin, pages=[d.sha(p) for p in event.pages],
                    receipt_pin=event.receipt_pin)
    return d.sha(d.raw(body))


def evaluate(scope, events, expected_pins, as_of):
    """Replay exact, externally supplied fixture pins; return no mutable state.

    Only baseline/window receipt can update latest scoped observation; reconcile
    is distinct. A gap cannot be erased by one recent observation, map rebuild,
    or resume marker. A recent post-gap window plus complete synthetic history
    reconciliation at the existing fence can close only the synthetic gap.
    """
    d.require(d.scope_valid(scope) and tick_valid(as_of), "scope/as-of")
    d.require(type(events) is tuple and len(events) <= MAX_EVENTS
              and type(expected_pins) is tuple and len(expected_pins) == len(events)
              and all(d.token(p, d.HEX) for p in expected_pins), "event envelope/pins")
    d.require(sum(envelope_size(e) for e in events) <= MAX_BYTES, "event byte bound")
    scope = json.loads(d.raw(scope))
    state, ledger = d.initial(scope), d.new_ledger(d.DIARY)
    previous = -1
    paused = gap = False
    last_complete = last_complete_pin = last_attempt = last_code = None
    last_reconcile = last_reconcile_pin = derived = recovery_window = None
    seen = set()

    for event, expected in zip(events, expected_pins):
        d.require(previous < event.tick <= as_of and event_pin(scope, event) == expected,
                  "event order, future or pin mismatch")
        previous = event.tick
        # A long wall-clock interval creates uncertainty even if a later
        # successful observation exists. No count of missing runs is fabricated.
        if last_complete is not None and event.tick - last_complete > MAX_AGE:
            gap, recovery_window = True, None
        if type(event) is Marker:
            if event.kind == "pause":
                d.require(not paused, "duplicate pause")
                paused, gap, recovery_window = True, True, None
            elif event.kind == "resume":
                d.require(paused, "resume without pause")
                paused = False
            elif event.kind == "missed":
                gap, recovery_window = True, None
            else:
                derived = event.tick
            continue

        d.require(not paused and state["seq"] < d.MAX_RUNS, "paused or attempt cap")
        plan = d.parse(event.plan)
        d.require(type(plan) is dict and plan.get("observed") == timestamp(event.tick)
                  and d.token(plan.get("run")) and plan["run"] not in seen,
                  "plan observation time or reused run")
        code, new, new_ledger, receipt = d.evidence(
            state, ledger, event.plan, event.plan_pin, event.pages)
        d.require(code in COMPLETE + QUARANTINE and d.sha(receipt) == event.receipt_pin,
                  "receipt/disposition mismatch")
        seen.add(plan["run"])
        state, ledger = new, new_ledger
        last_attempt, last_code = event.tick, code
        if code in QUARANTINE:
            gap, recovery_window = True, None
        elif code in ("BASELINE", "WINDOW"):
            last_complete, last_complete_pin = event.tick, event.receipt_pin
            if gap and code == "WINDOW":
                recovery_window = event.tick
        else:  # RECONCILE is already checked by D2.2b at the current cursor
            last_reconcile, last_reconcile_pin = event.tick, event.receipt_pin
            if gap and recovery_window is not None and recovery_window == last_complete:
                gap, recovery_window = False, None

    age = None if last_complete is None else as_of - last_complete
    if age is not None and age > MAX_AGE:
        gap = True
    if paused:
        status = "PAUSED"
    elif last_complete is None:
        status = "NO_BASELINE"
    elif age > MAX_AGE:
        status = "STALE"
    elif gap and last_code in QUARANTINE:
        status = "INCOMPLETE"
    elif gap:
        status = "RECOVERY_PENDING"
    else:
        status = "RECENT_SCOPE_ONLY"

    history = {k: state[k] for k in ("versions", "latest", "candidates")}
    stream_pin = d.sha(d.raw({"scope": scope, "pins": list(expected_pins)}))
    return Projection(d.sha(d.raw(scope)), stream_pin, as_of, status, paused, gap,
                      last_complete, last_complete_pin, age,
                      last_attempt, last_code, last_reconcile, last_reconcile_pin, derived,
                      state["registration_cursor"], state["modification_cursor"],
                      state["reconciled_fence"], state["revision"], state["seq"],
                      len(state["versions"]), len(state["latest"]), len(state["candidates"]),
                      d.sha(d.raw(history)))
