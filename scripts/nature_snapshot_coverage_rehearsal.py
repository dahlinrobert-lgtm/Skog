"""Synthetic, pure source-coverage gate before continuity B; no live I/O.

The plan and page digests are caller-provided fixture pins, not authenticated
provider assertions. No durable admission or production authority is granted.
"""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import re

from scripts.nature_snapshot_continuity_rehearsal import (
    MAX_BYTES, MAX_RECORDS, Intent, Ledger, Decision, propose,
)

PROJECT = "synthetic-project-layer"
DIARY = "synthetic-diary-search"
MAX_PAGES = 32
ID = re.compile(r"synthetic-[a-z0-9-]{1,48}")
HEX = re.compile(r"[0-9a-f]{64}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
PAGE_FIELDS = {
    "schema", "source", "run_id", "observed_at", "plan_sha256",
    "observation_sha256", "county", "query", "page", "pages", "total",
    "request_ok", "terminal", "records",
}
OBS_FIELDS = {"schema", "source", "run_id", "observed_at", "complete", "expected_count", "records"}


@dataclass(frozen=True)
class Unit:
    county: str
    query: str
    pages: int
    total: int


@dataclass(frozen=True)
class Plan:
    source: str
    run_id: str
    observed_at: str
    expected_revision: int
    counties: tuple[str, ...]
    queries: tuple[str, ...]
    units: tuple[Unit, ...]
    unique_count: int


@dataclass(frozen=True)
class Page:
    sha256: str
    raw: bytes


@dataclass(frozen=True)
class Assessment:
    code: str
    decision: Decision
    # Exact supplied evidence retained in memory for review, not durable custody.
    plan_sha256: str
    observation: bytes
    pages: tuple[Page, ...]


def _id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def _integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _dict(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _reject(_):
    raise ValueError("nonfinite")


def _json(raw, fields):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_BYTES:
        raise ValueError("bounds")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_dict, parse_constant=_reject)
    if type(obj) is not dict or set(obj) != fields or type(obj["schema"]) is not int or obj["schema"] != 1:
        raise ValueError("schema")
    return obj


def _rows(rows):
    if type(rows) is not list or len(rows) > MAX_RECORDS:
        raise ValueError("record bound")
    result = {}
    for row in rows:
        if (type(row) is not dict or set(row) != {"id", "value"}
                or not _id(row["id"]) or not _id(row["value"]) or row["id"] in result):
            raise ValueError("invalid or duplicate row")
        result[row["id"]] = row["value"]
    return result


def plan_bytes(plan):
    """Canonical representation of an independently pinned synthetic scope."""
    if not isinstance(plan, Plan):
        raise ValueError("plan")
    if (plan.source not in (PROJECT, DIARY) or not _id(plan.run_id)
            or not isinstance(plan.observed_at, str) or not STAMP.fullmatch(plan.observed_at)
            or not _integer(plan.expected_revision, 0, 2**31 - 1)
            or not _integer(plan.unique_count, 0, MAX_RECORDS)):
        raise ValueError("plan identity")
    datetime.strptime(plan.observed_at, "%Y-%m-%dT%H:%M:%SZ")
    for axis in (plan.counties, plan.queries):
        if (type(axis) is not tuple or not 1 <= len(axis) <= MAX_PAGES
                or not all(_id(x) for x in axis) or len(set(axis)) != len(axis)):
            raise ValueError("axis")
    if plan.source == PROJECT:
        if (plan.counties != ("synthetic-project",) or plan.queries != ("synthetic-layer",)
                or plan.unique_count == 0):
            raise ValueError("project scope")
    if type(plan.units) is not tuple or not 1 <= len(plan.units) <= MAX_PAGES:
        raise ValueError("units")
    expected = {(c, q) for c in plan.counties for q in plan.queries}
    actual = set()
    pages = 0
    total = 0
    for unit in plan.units:
        if (not isinstance(unit, Unit) or not _id(unit.county) or not _id(unit.query)
                or not _integer(unit.pages, 1, MAX_PAGES)
                or not _integer(unit.total, 0, MAX_RECORDS)
                or (unit.total == 0 and unit.pages != 1)):
            raise ValueError("unit")
        key = (unit.county, unit.query)
        if key in actual:
            raise ValueError("duplicate unit")
        actual.add(key)
        pages += unit.pages
        total += unit.total
    if actual != expected or pages > MAX_PAGES or plan.unique_count > total:
        raise ValueError("scope mismatch")
    if plan.source == PROJECT and plan.unique_count != total:
        raise ValueError("project count")
    body = {
        "schema": 1, "source": plan.source, "run_id": plan.run_id,
        "observed_at": plan.observed_at, "expected_revision": plan.expected_revision,
        "counties": plan.counties, "queries": plan.queries, "unique_count": plan.unique_count,
        "units": [(u.county, u.query, u.pages, u.total) for u in plan.units],
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def assess(ledger: Ledger, intent: Intent, raw: bytes, plan: Plan,
           pinned_plan_sha256: str, pages: tuple[Page, ...]) -> Assessment:
    """Only proven synthetic coverage can reach B's complete path.

    Incomplete or invalid evidence never invokes the reducer. Valid incomplete
    inputs return exact bytes in a quarantine candidate, not an accepted
    complete observation. No persistent writes are performed.
    """
    def result(code, decision=None, retain=False):
        return Assessment(code, decision or Decision(code, ledger),
                          pinned_plan_sha256 if retain else "",
                          raw if retain else b"", pages if retain else ())
    try:
        if (not isinstance(intent, Intent) or not isinstance(ledger, Ledger)
                or ledger.source != intent.source
                or not _integer(intent.expected_revision, 0, 2**31 - 1)
                or not isinstance(pinned_plan_sha256, str) or not HEX.fullmatch(pinned_plan_sha256)
                or _digest(plan_bytes(plan)) != pinned_plan_sha256
                or (plan.source, plan.run_id, plan.observed_at, plan.expected_revision)
                != (intent.source, intent.run_id, intent.observed_at, intent.expected_revision)
                or type(raw) is not bytes or not 1 <= len(raw) <= MAX_BYTES
                or _digest(raw) != intent.sha256
                or type(pages) is not tuple or len(pages) > MAX_PAGES):
            raise ValueError("pin or identity")
        obs = _json(raw, OBS_FIELDS)
        if ((obs["source"], obs["run_id"], obs["observed_at"])
                != (plan.source, plan.run_id, plan.observed_at)
                or type(obs["complete"]) is not bool
                or not _integer(obs["expected_count"], 0, MAX_RECORDS)
                or obs["expected_count"] != plan.unique_count):
            raise ValueError("observation envelope")
        observed = _rows(obs["records"])
        units = {(u.county, u.query): u for u in plan.units}
        seen = {}
        failed = False
        by_unit = {key: {} for key in units}
        for receipt in pages:
            if (not isinstance(receipt, Page) or type(receipt.raw) is not bytes
                    or not 1 <= len(receipt.raw) <= MAX_BYTES
                    or not isinstance(receipt.sha256, str) or not HEX.fullmatch(receipt.sha256)
                    or _digest(receipt.raw) != receipt.sha256):
                raise ValueError("page digest")
            page = _json(receipt.raw, PAGE_FIELDS)
            if ((page["source"], page["run_id"], page["observed_at"],
                 page["plan_sha256"], page["observation_sha256"]) !=
                    (plan.source, plan.run_id, plan.observed_at, pinned_plan_sha256, intent.sha256)
                    or not _id(page["county"]) or not _id(page["query"])):
                raise ValueError("page identity")
            key = (page["county"], page["query"])
            unit = units.get(key)
            if (unit is None or not _integer(page["page"], 1, unit.pages)
                    or not _integer(page["pages"], 1, MAX_PAGES) or page["pages"] != unit.pages
                    or not _integer(page["total"], 0, MAX_RECORDS) or page["total"] != unit.total
                    or type(page["request_ok"]) is not bool or type(page["terminal"]) is not bool):
                raise ValueError("page scope")
            pk = (*key, page["page"])
            if pk in seen:
                raise ValueError("duplicate page")
            seen[pk] = page["request_ok"]
            rows = _rows(page["records"])
            if not page["request_ok"]:
                if rows or page["terminal"]:
                    raise ValueError("failed page claims results")
                failed = True
                continue
            if page["terminal"] != (page["page"] == unit.pages):
                raise ValueError("terminal mismatch")
            if len(rows) == 0 and unit.total != 0:
                raise ValueError("unexpected empty page")
            current = by_unit[key]
            if current.keys() & rows.keys():
                raise ValueError("duplicate within unit")
            current.update(rows)
            if len(current) > unit.total:
                raise ValueError("unit overflow")
        union = {}
        owners = {}
        for (county, _), records in by_unit.items():
            for key, value in records.items():
                if key in union and (union[key] != value or owners[key] != county):
                    raise ValueError("conflicting duplicate or cross-county identity")
                union[key] = value
                owners[key] = county
        if union != observed:
            raise ValueError("page union differs from observation")
        expected_pages = {(u.county, u.query, p) for u in plan.units for p in range(1, u.pages + 1)}
        if failed or set(seen) != expected_pages or not obs["complete"]:
            return result("QUARANTINE_COVERAGE", retain=True)
        if (any(len(by_unit[key]) != u.total for key, u in units.items())
                or len(union) != plan.unique_count):
            return result("QUARANTINE_COUNTS", retain=True)
        # B enforces its own calendar validity, identity, replay and revision.
        decision = propose(ledger, intent, raw)
        if decision.code not in ("BASELINE", "OBSERVED", "REPLAY"):
            return result(decision.code, decision, retain=True)
        return result("COMPLETE_SYNTHETIC", decision, retain=True)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return result("HOLD_EVIDENCE")
