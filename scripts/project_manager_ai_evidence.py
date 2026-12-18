"""Synthetic append-only AI review evidence rehearsal, not operational authority.

Only immutable in-memory bytes; callers must preserve the trusted head externally.
No identity authentication, persistence, real provider calls, or promotion bridge.
"""
from dataclasses import dataclass
import hashlib
import json
import re

MAX_RECORDS = 256
MAX_BYTES = 16384
ZERO = "0" * 64
HASH = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}")
OUTCOMES = ("passed", "failed", "disputed", "critical")
METRICS = {"input_tokens", "output_tokens", "elapsed_ms", "cost_micros", "currency",
           "evidence_sha256"}
FIELDS = {
    "case": {"event_id", "case_id", "model_id", "scope", "level", "case_kind",
             "input_sha256", "rubric_sha256", "source_commit"},
    "review": {"event_id", "case_id", "case_sha256", "reviewer_id", "independent",
               "outcome", "output_sha256", "evidence_sha256", "metrics"},
    "incident": {"event_id", "case_id", "case_sha256", "reporter_id", "evidence_sha256"},
}


class LedgerError(ValueError):
    pass


@dataclass(frozen=True)
class Head:
    count: int
    sha256: str


EMPTY_HEAD = Head(0, ZERO)


@dataclass(frozen=True)
class Summary:
    head: Head
    case_count: int
    reviewed_count: int
    passed_count: int
    failed_count: int
    disputed_count: int
    critical_hold: bool
    promotion_evidence: bool = False


def _check(flag, message):
    if not flag:
        raise LedgerError(message)


def _ident(value):
    return type(value) is str and IDENT.fullmatch(value) is not None


def _hash(value):
    return type(value) is str and HASH.fullmatch(value) is not None and value != ZERO


def _canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False).encode("ascii")
    except (TypeError, ValueError, RecursionError, UnicodeError) as exc:
        raise LedgerError("invalid canonical data") from exc


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        _check(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _decode(raw):
    _check(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "record size/type")
    try:
        record = json.loads(raw.decode("ascii"), object_pairs_hook=_no_duplicates)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise LedgerError("invalid JSON") from exc
    _check(type(record) is dict and _canonical(record) == raw, "noncanonical record")
    return record


def _metrics(m):
    if m is None:
        return
    _check(type(m) is dict and set(m) == METRICS, "metrics schema")
    for field in ("input_tokens", "output_tokens", "elapsed_ms", "cost_micros"):
        v = m[field]
        _check(v is None or (type(v) is int and 0 <= v <= 10**15), "metric type/range")
    cost, currency = m["cost_micros"], m["currency"]
    _check((cost is None and currency is None) or
           (cost is not None and type(currency) is str and
            re.fullmatch(r"[A-Z]{3}", currency) is not None), "cost/currency pairing")
    _check(any(m[k] is not None for k in ("input_tokens", "output_tokens", "elapsed_ms",
                                          "cost_micros")), "no observed metric")
    _check(_hash(m["evidence_sha256"]), "metrics evidence required")


def _replay(records, head):
    _check(type(records) is tuple and len(records) <= MAX_RECORDS, "bounded immutable tuple")
    _check(type(head) is Head and type(head.count) is int and head.count == len(records)
           and type(head.sha256) is str and HASH.fullmatch(head.sha256), "head shape/count")
    cases, reviews, review_outputs, inputs, event_ids = {}, {}, set(), set(), set()
    incident_evidence = set()
    outcomes = dict.fromkeys(OUTCOMES, 0)
    previous = ZERO
    hold = False
    for sequence, raw in enumerate(records, 1):
        row = _decode(raw)
        _check(set(row) == {"schema", "sequence", "previous_sha256", "kind", "payload"},
               "record schema")
        _check(type(row["schema"]) is int and row["schema"] == 1 and
               type(row["sequence"]) is int and row["sequence"] == sequence and
               row["previous_sha256"] == previous, "sequence or chain mismatch")
        kind, p = row["kind"], row["payload"]
        _check(type(kind) is str and kind in FIELDS and type(p) is dict
               and set(p) == FIELDS[kind], "payload schema")
        _check(_ident(p["event_id"]) and _ident(p["case_id"])
               and p["event_id"] not in event_ids, "invalid or repeated event ID")
        event_ids.add(p["event_id"])
        digest = _digest(raw)
        if kind == "case":
            _check(not hold, "critical hold: new case denied")
            _check(p["case_id"] not in cases and _hash(p["input_sha256"])
                   and p["input_sha256"] not in inputs, "duplicate case or input")
            _check(_ident(p["model_id"]) and _ident(p["scope"]) and
                   type(p["level"]) is int and 0 <= p["level"] <= 4 and
                   p["case_kind"] == "synthetic_rehearsal", "case scope/level/kind")
            _check(_hash(p["rubric_sha256"]) and type(p["source_commit"]) is str
                   and COMMIT.fullmatch(p["source_commit"]), "case evidence")
            cases[p["case_id"]] = (digest, p)
            inputs.add(p["input_sha256"])
        else:
            case = cases.get(p["case_id"])
            _check(case is not None and p["case_sha256"] == case[0]
                   and _hash(p["evidence_sha256"]), "unregistered/wrong case or evidence")
            if kind == "review":
                _check(not hold, "critical hold: review denied")
                _check(p["case_id"] not in reviews and _hash(p["output_sha256"])
                       and p["output_sha256"] not in review_outputs, "duplicate review/output")
                _check(_ident(p["reviewer_id"]) and type(p["independent"]) is bool and
                       type(p["outcome"]) is str and p["outcome"] in OUTCOMES, "review shape")
                if p["outcome"] == "passed":
                    _check(p["independent"] is True and p["reviewer_id"] != case[1]["model_id"],
                           "self or nonindependent pass denied")
                _metrics(p["metrics"])
                reviews[p["case_id"]] = p["outcome"]
                review_outputs.add(p["output_sha256"])
                outcomes[p["outcome"]] += 1
                if p["outcome"] == "critical":
                    hold = True
            else:
                _check(_ident(p["reporter_id"]), "invalid incident reporter")
                incident_key = (p["case_id"], p["evidence_sha256"])
                _check(incident_key not in incident_evidence, "duplicate incident evidence")
                incident_evidence.add(incident_key)
                hold = True
        previous = digest
    _check(previous == head.sha256, "trusted head mismatch")
    return Summary(head, len(cases), len(reviews), outcomes["passed"], outcomes["failed"],
                   outcomes["disputed"], hold)


def verify(records, trusted_head):
    """Check a complete ordered chain against an independently retained head."""
    return _replay(records, trusted_head)


def append(records, trusted_head, kind, payload):
    """Return a new immutable candidate and head, never overwrite input history.

    The caller must attest payload provenance. The returned head is a candidate,
    not independently trusted or atomically committed; no live storage is used.
    """
    verify(records, trusted_head)
    _check(len(records) < MAX_RECORDS, "record limit")
    _check(type(kind) is str and kind in FIELDS and type(payload) is dict
           and set(payload) == FIELDS[kind], "payload schema")
    record = _canonical({"schema": 1, "sequence": trusted_head.count + 1,
                         "previous_sha256": trusted_head.sha256, "kind": kind,
                         "payload": payload})
    new_head = Head(trusted_head.count + 1, _digest(record))
    candidate = records + (record,)
    verify(candidate, new_head)
    return candidate, new_head
