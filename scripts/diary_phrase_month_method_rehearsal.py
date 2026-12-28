"""D2.2e.5b synthetic phrase-month receipt join, not a browser or transport.

No URLs, network, subprocess, filesystem I/O, real dates from a source or
personal data. Receipt counts are invented; no physical hard-cap guarantee.
Reuse B3 coverage; the caller must independently pin the invented ticket.
"""
from calendar import monthrange
from dataclasses import dataclass, asdict
from datetime import date
import hashlib
import json
import re

from scripts import nature_snapshot_coverage_rehearsal as coverage
from scripts.nature_snapshot_continuity_rehearsal import Intent, new_ledger

MAX_ATTEMPTS = 12
MAX_WIRE = MAX_DECODED = 1024 * 1024
MAX_MS = 120_000
ORIGIN = "synthetic-origin"
HEX = re.compile(r"[0-9a-f]{64}")
TOKEN = re.compile(r"synthetic-[a-z0-9-]{1,48}")


@dataclass(frozen=True)
class Ticket:
    county: str
    phrase: str
    start: str
    end: str
    snapshot: str
    coverage_sha256: str
    observation_sha256: str
    pages: tuple[str, ...]


@dataclass(frozen=True)
class Attempt:
    number: int
    ticket_sha256: str
    kind: str
    method: str
    origin: str
    status: int
    start_ms: int
    end_ms: int
    reserve_wire: int
    reserve_decoded: int
    wire: int
    decoded: int
    # County postback confirms county; search/pager confirms full filter.
    echo: tuple = ()
    snapshot: str = ""
    page_sha256: str = ""
    explicit_zero: bool = False


@dataclass(frozen=True)
class Result:
    decision: str
    classification: str
    reason: str
    accounted_prefix_attempts: int
    accounted_prefix_wire: int
    accounted_prefix_decoded: int
    coverage_code: str = "NOT_REVIEWED"
    live_acquisition_allowed: bool = False
    actual_transport_verified: bool = False
    actual_source_consistency_verified: bool = False
    personal_data_processing_allowed: bool = False
    storage_allowed: bool = False
    cursor_advance_allowed: bool = False
    notification_allowed: bool = False
    deletion_allowed: bool = False
    customer_release_allowed: bool = False


class Hold(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Hold(reason)


def number(x, low, high):
    return type(x) is int and low <= x <= high


def token(x, pattern=TOKEN):
    return type(x) is str and pattern.fullmatch(x) is not None


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def ticket_bytes(t):
    need(type(t) is Ticket and token(t.county) and token(t.phrase)
         and token(t.snapshot) and token(t.coverage_sha256, HEX)
         and token(t.observation_sha256, HEX)
         and type(t.pages) is tuple and 1 <= len(t.pages) <= MAX_ATTEMPTS - 2
         and all(token(p, HEX) for p in t.pages)
         and len(set(t.pages)) == len(t.pages), "ticket_shape")
    need(type(t.start) is str and type(t.end) is str
         and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", t.start)
         and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", t.end), "calendar")
    start, end = date.fromisoformat(t.start), date.fromisoformat(t.end)
    need(start.day == 1 and (start.year, start.month) == (end.year, end.month)
         and end.day == monthrange(start.year, start.month)[1], "calendar")
    return json.dumps(asdict(t), sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def review(t, pin, plan, observation, pages, trace):
    """Join one invented route/accounting trace to exact independent page pins.

    A prefix receipt is not a meter. On a malformed trace or stop, prefix
    accounting only covers validated numeric items through the stop; any
    remaining activity is unqualified. No input is dispatched here.
    """
    attempts = wire = decoded = 0

    def result(reason, code="NOT_REVIEWED", consistent=False):
        return Result("HOLD", "synthetic_method_consistent" if consistent else "unverified",
                      reason, attempts, wire, decoded, code)

    try:
        need(token(pin, HEX) and digest(ticket_bytes(t)) == pin, "ticket_pin")
        need(type(plan) is coverage.Plan and plan.source == coverage.DIARY
             and plan.expected_revision == 0 and plan.counties == (t.county,)
             and plan.queries == (t.phrase,) and len(plan.units) == 1
             and digest(coverage.plan_bytes(plan)) == t.coverage_sha256
             and plan.units[0].pages == len(t.pages), "coverage_plan")
        need(type(observation) is bytes and 0 < len(observation) <= coverage.MAX_BYTES
             and digest(observation) == t.observation_sha256, "observation_pin")
        need(type(pages) is tuple and len(pages) == len(t.pages)
             and all(type(p) is coverage.Page and type(p.raw) is bytes
                     and 0 < len(p.raw) <= coverage.MAX_BYTES
                     and p.sha256 == wanted and digest(p.raw) == wanted
                     for p, wanted in zip(pages, t.pages)), "page_pins")
        need(type(trace) is tuple and 1 <= len(trace) <= MAX_ATTEMPTS + 1, "trace_bound")
        stage, page_index, previous_end = "form", 0, 0
        for a in trace:
            # Numeric shape and reported activity counted before semantic checks.
            need(type(a) is Attempt and number(a.number, 1, MAX_ATTEMPTS + 1)
                 and number(a.wire, 1, MAX_WIRE + 1)
                 and number(a.decoded, 0, MAX_DECODED + 1)
                 and number(a.reserve_wire, 1, MAX_WIRE)
                 and number(a.reserve_decoded, 0, MAX_DECODED), "attempt_shape")
            attempts += 1
            old_wire, old_decoded = wire, decoded
            wire += a.wire
            decoded += a.decoded
            need(attempts <= MAX_ATTEMPTS and old_wire + a.reserve_wire <= MAX_WIRE
                 and old_decoded + a.reserve_decoded <= MAX_DECODED, "reservation_budget")
            need(a.wire <= a.reserve_wire and a.decoded <= a.reserve_decoded
                 and wire <= MAX_WIRE and decoded <= MAX_DECODED, "reservation_breach")
            need(a.number == attempts and a.ticket_sha256 == pin
                 and type(a.origin) is str and a.origin == ORIGIN
                 and number(a.start_ms, previous_end, MAX_MS)
                 and number(a.end_ms, a.start_ms, MAX_MS), "trace_binding_or_time")
            previous_end = a.end_ms
            need(type(a.kind) is str and type(a.method) is str
                 and type(a.status) is int and type(a.echo) is tuple
                 and type(a.snapshot) is str and type(a.page_sha256) is str
                 and type(a.explicit_zero) is bool, "receipt_shape")
            need(stage != "done", "activity_after_terminal")
            expected_method = {"form": "GET", "county": "POST", "search": "POST",
                               "page": "POST", "asset": "GET"}.get(a.kind)
            need(expected_method is not None and a.method == expected_method
                 and a.status in ((200, 204) if a.kind == "asset" else (200,)), "transport_stop")
            if a.kind == "asset":
                need(stage != "form" and not a.echo and not a.snapshot
                     and not a.page_sha256 and not a.explicit_zero, "asset_binding")
                continue
            need(a.kind == stage, "stage_order")
            if stage == "form":
                need(not a.echo and not a.snapshot and not a.page_sha256
                     and not a.explicit_zero, "form_binding")
                stage = "county"
            elif stage == "county":
                need(a.echo == (t.county,) and not a.snapshot and not a.page_sha256
                     and not a.explicit_zero, "county_readback")
                stage = "search"
            else:
                need(a.echo == (t.county, t.phrase, t.start, t.end)
                     and a.snapshot == t.snapshot
                     and a.page_sha256 == t.pages[page_index]
                     and a.explicit_zero == (plan.units[0].total == 0 and page_index == 0),
                     "filter_snapshot_page_or_zero")
                page_index += 1
                stage = "done" if page_index == len(t.pages) else "page"
        need(stage == "done", "missing_terminal")
        i = Intent(plan.source, plan.run_id, plan.observed_at, t.observation_sha256,
                   plan.expected_revision)
        check = coverage.assess(new_ledger(coverage.DIARY), i, observation, plan,
                                t.coverage_sha256, pages)
        if check.code != "COMPLETE_SYNTHETIC" or check.decision.code != "BASELINE" or check.decision.new_transitions:
            return result("coverage_rejected", check.code)
        return result("fixture_only", check.code, True)
    except Hold as exc:
        return result(str(exc))
    except (ValueError, TypeError, AttributeError, IndexError, KeyError, OverflowError, RecursionError):
        return result("malformed")
