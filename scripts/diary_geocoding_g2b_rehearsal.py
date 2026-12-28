"""Pure synthetic case/action relation and immutable observation rehearsal.

No provider access, real schema assumptions, coordinate admission or alerts.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re


@dataclass(frozen=True, order=True)
class Key:
    source: str
    version: str
    layer: str
    object_id: str


@dataclass(frozen=True, order=True)
class CaseNumber:
    authority: str
    year: int
    number: str


@dataclass(frozen=True)
class Case:
    key: Key
    number: CaseNumber
    hint: str


@dataclass(frozen=True)
class Action:
    key: Key
    hint: str
    status: str


@dataclass(frozen=True)
class Geometry:
    key: Key
    action: Key
    semantics: str
    crs: str


@dataclass(frozen=True)
class Receipt:
    assertion_id: str
    case: Key
    action: Key
    asserted_number: CaseNumber
    kind: str


@dataclass(frozen=True)
class Review:
    review_id: str
    receipt_sha: str
    decision: str


@dataclass(frozen=True)
class Batch:
    scope: str
    sequence: int
    previous_pin: str
    complete: bool
    cases: tuple
    actions: tuple
    geometries: tuple
    receipts: tuple
    reviews: tuple


@dataclass(frozen=True)
class Link:
    case: Key
    action: Key
    receipt_sha: str
    review_id: str
    geometry_context: tuple


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    links: tuple = ()


@dataclass(frozen=True)
class Entry:
    batch: Batch
    pin: str
    links: tuple


def digest(record):
    return hashlib.sha256(json.dumps(asdict(record), sort_keys=True,
                                     separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def token(value):
    return type(value) is str and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", value) is not None


def pin_ok(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def key_ok(key):
    return (type(key) is Key and all(token(v) for v in asdict(key).values())
            and key.source.startswith("synthetic-"))


def number_ok(number):
    return (type(number) is CaseNumber and token(number.authority)
            and number.authority.startswith("synthetic-")
            and type(number.year) is int and 2000 <= number.year <= 2099
            and type(number.number) is str
            and re.fullmatch(r"[0-9]{1,12}", number.number) is not None)


def index(rows, cls, key_name):
    if type(rows) is not tuple or any(type(row) is not cls for row in rows):
        raise ValueError("record_type")
    result = {}
    for row in rows:
        key = getattr(row, key_name)
        if key in result:
            raise ValueError("duplicate_identity")
        result[key] = row
    return result


GEOMETRY = {
    "action_point": "SITE_METADATA_ONLY",
    "action_line": "SITE_METADATA_ONLY",
    "action_polygon": "SITE_METADATA_ONLY",
    "named_area_reference": "REFERENCE_ONLY",
    "label_point": "REFERENCE_ONLY",
    "uncertain": "UNCERTAIN",
}


def evaluate(batch, expected_pin):
    """Confirm only synthetic explicit relationships, never actual geometry/status/rights."""
    def hold(reason):
        return Result("HOLD", reason)

    try:
        if (type(batch) is not Batch or not token(batch.scope)
                or not batch.scope.startswith("synthetic-")
                or type(batch.sequence) is not int or batch.sequence < 1
                or type(batch.previous_pin) is not str
                or (batch.previous_pin and not pin_ok(batch.previous_pin))
                or type(batch.complete) is not bool or not batch.complete
                or not pin_ok(expected_pin) or digest(batch) != expected_pin):
            return hold("coverage_or_identity")
        cases = index(batch.cases, Case, "key")
        actions = index(batch.actions, Action, "key")
        geometries = index(batch.geometries, Geometry, "key")
        receipts = index(batch.receipts, Receipt, "assertion_id")
        reviews = index(batch.reviews, Review, "review_id")
        if (any(not key_ok(k) or k.layer != "case" or not number_ok(c.number)
                or not token(c.hint) for k, c in cases.items())
                or len({c.number for c in cases.values()}) != len(cases)
                or any(not key_ok(k) or k.layer != "action" or not token(a.hint)
                       or a.status not in ("unknown", "planned", "reported_complete")
                       for k, a in actions.items())
                or set(cases) & set(actions)):
            return hold("entity_identity")
        contexts = {k: [] for k in actions}
        for k, g in geometries.items():
            if (not key_ok(k) or g.action not in actions
                    or k.layer not in ("point", "line", "polygon", "reference")
                    or (k.source, k.version) != (g.action.source, g.action.version)
                    or g.semantics not in GEOMETRY
                    or g.crs not in ("EPSG:3006", "EPSG:4326", "unknown")
                    or (g.semantics.startswith("action_")
                        and (k.layer != g.semantics.removeprefix("action_")
                             or g.crs == "unknown"))
                    or (g.semantics in ("named_area_reference", "label_point")
                        and k.layer != "reference")):
                return hold("geometry_identity_or_semantics")
            contexts[g.action].append((k, GEOMETRY[g.semantics]))
        by_receipt = {}
        for r in reviews.values():
            if (not token(r.review_id) or not pin_ok(r.receipt_sha)
                    or r.decision != "agree" or r.receipt_sha in by_receipt):
                return hold("review_conflict")
            by_receipt[r.receipt_sha] = r
        links = []
        pairs = set()
        for r in receipts.values():
            pair = (r.case, r.action)
            rp = digest(r)
            review = by_receipt.pop(rp, None)
            if (not token(r.assertion_id) or r.case not in cases or r.action not in actions
                    or not number_ok(r.asserted_number)
                    or r.asserted_number != cases[r.case].number
                    or r.kind != "explicit_case_relation" or pair in pairs
                    or review is None or review.review_id == r.assertion_id):
                return hold("relation_or_review")
            pairs.add(pair)
            links.append(Link(r.case, r.action, rp, review.review_id,
                              tuple(sorted(contexts[r.action]))))
        if by_receipt:
            return hold("orphan_review")
        if not links:
            return Result("UNLOCATED", "no_explicit_relation")
        return Result("SYNTHETIC_LINKS_ONLY", "explicit_reviewed_receipts",
                      tuple(sorted(links, key=lambda x: (x.case, x.action))))
    except (TypeError, ValueError, AttributeError, KeyError, OverflowError):
        return hold("malformed_or_duplicate")


def admit(history, batch, expected_pin):
    """Return immutable history + decision; incomplete runs cannot remove history.

    Pure in-memory chain, not a durable store or independent authenticity proof.
    No baseline or later alerts, even for newly asserted relations.
    """
    if type(history) is not tuple:
        return history, Result("HOLD", "history_type")
    previous = ""
    scope = None
    for sequence, entry in enumerate(history, 1):
        if type(entry) is not Entry or type(entry.batch) is not Batch:
            return history, Result("HOLD", "history_entry")
        old = evaluate(entry.batch, entry.pin)
        if (old.decision == "HOLD" or entry.links != old.links
                or entry.batch.sequence != sequence or entry.batch.previous_pin != previous
                or (scope is not None and entry.batch.scope != scope)):
            return history, Result("HOLD", "history_chain")
        previous, scope = entry.pin, entry.batch.scope
    result = evaluate(batch, expected_pin)
    if result.decision == "HOLD":
        return history, result
    if (batch.sequence != len(history) + 1 or batch.previous_pin != previous
            or (scope is not None and batch.scope != scope)):
        return history, Result("HOLD", "sequence_or_scope")
    return history + (Entry(batch, expected_pin, result.links),), result
