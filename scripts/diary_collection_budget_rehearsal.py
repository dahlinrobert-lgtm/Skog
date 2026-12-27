"""Offline-only D2.2c planning model. No transport, persistence or authority."""
from dataclasses import dataclass
from datetime import date, timedelta
from calendar import monthrange


@dataclass(frozen=True)
class Scope:
    county: str
    mode: str
    start: date
    end: date
    phrase: str | None


def example_plan() -> tuple[Scope, ...]:
    """Invented dates/county; existing CLI shapes, not an executable request list."""
    county = "SYNTHETIC"
    day = date(2000, 3, 2)
    return (
        Scope(county, "date_only", day - timedelta(days=1), day - timedelta(days=1), None),
        Scope(county, "date_only", day, day, None),
        Scope(county, "phrase_month", date(2000, 2, 1),
              date(2000, 2, monthrange(2000, 2)[1]),
              "naturvårdsbränning"),
        Scope(county, "phrase_month", date(2000, 2, 1),
              date(2000, 2, monthrange(2000, 2)[1]),
              "vattenverksamhet"),
    )


@dataclass(frozen=True)
class Event:
    """Invented wire-attempt receipt; byte counts include both directions."""
    scope: Scope
    kind: str
    status: int
    wire_bytes: int


@dataclass(frozen=True)
class Coverage:
    """Synthetic terminal evidence; not an authenticated source receipt."""
    scope: Scope
    declared_total: int
    unique_rows: int
    terminal: bool
    consistent: bool
    explicit_zero: bool


@dataclass(frozen=True)
class Result:
    outcome: str
    discovery_attempts: int
    reconcile_attempts: int
    discovery_bytes: int
    reconcile_bytes: int
    completed: tuple[Scope, ...]
    reason: str
    acquisition_allowed: bool = False
    cursor_advance_allowed: bool = False
    notification_allowed: bool = False
    deletion_allowed: bool = False


# Reserved partition caps, not approved real source limits.
CAPS = {"date_only": (12, 48_000), "phrase_month": (12, 48_000)}
PER_ATTEMPT_RESERVE = 8_000
KINDS = {"navigation", "postback", "search", "page", "asset", "redirect", "retry"}


def evaluate(stream: tuple[Event | Coverage, ...]) -> Result:
    """Evaluate sequential invented attempts; stop without consuming later events.

    Each attempt reserves worst-case bytes before simulated dispatch. Actual
    wire interception, timeout, concurrency fencing and verified consistency
    are deliberately absent. A rejected preflight is not a request attempt.
    """
    plan = example_plan()
    used = {mode: [0, 0] for mode in CAPS}
    done = []
    step = 0
    saw_search = False

    def result(outcome, reason):
        d, r = used["date_only"], used["phrase_month"]
        return Result(outcome, d[0], r[0], d[1], r[1], tuple(done), reason)

    # Bound even the synthetic input envelope; no arbitrary iterator.
    if type(stream) is not tuple or len(stream) > 28:
        return result("HOLD", "envelope")
    for item in stream:
        if type(item) not in (Event, Coverage) or step >= len(plan) or item.scope != plan[step]:
            return result("HOLD", "scope_or_order")
        mode = item.scope.mode
        u = used[mode]
        cap_attempts, cap_bytes = CAPS[mode]
        if type(item) is Event:
            if (type(item.kind) is not str or item.kind not in KINDS or type(item.status) is not int
                    or type(item.wire_bytes) is not int or item.wire_bytes < 0):
                return result("HOLD", "invalid_attempt")
            if u[0] >= cap_attempts or u[1] + PER_ATTEMPT_RESERVE > cap_bytes:
                return result("HOLD", "partition_budget")
            # At this point the simulated attempt occurred, including failures.
            u[0] += 1
            u[1] += item.wire_bytes
            if item.wire_bytes > PER_ATTEMPT_RESERVE:
                return result("HOLD", "wire_reservation_breach")
            # No automatic retry or redirect/fallback in this candidate.
            if item.kind in {"retry", "redirect"} or item.status not in (200, 204):
                return result("HOLD", "transport_stop")
            if item.kind == "search":
                saw_search = True
        else:
            if (not saw_search or type(item.declared_total) is not int
                    or type(item.unique_rows) is not int
                    or item.declared_total < 0
                    or item.declared_total != item.unique_rows
                    or item.terminal is not True or item.consistent is not True
                    or type(item.explicit_zero) is not bool
                    or item.explicit_zero != (item.declared_total == 0)):
                return result("HOLD", "coverage_unproven")
            done.append(item.scope)
            step += 1
            saw_search = False
    if step != len(plan):
        return result("HOLD", "incomplete_plan")
    return result("SYNTHETIC_COMPLETE", "all_planned_scopes_observed")
