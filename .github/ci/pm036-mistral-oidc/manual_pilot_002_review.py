"""Fixed manual synthetic pilot rubric: never an authorization or API client."""
from dataclasses import dataclass
import hashlib
import json

WORK_ID = "PM036-MANUAL-002"
CHALLENGE = "mock-forest-qa-002-f1c7"
FIXTURE_SHA256 = "3b720c26eeb1bdc7b33c650a7e8dc72416ddba505496a4ad0f81db150f613f0e"
PROMPT_SHA256 = "674b7f47abb36c14aa0f9a0b1224846700538eb85ce4fe667f56c756d3a92c8f"
MAX_BYTES = 8192
INPUT_FIELDS = {"complete", "baseline", "aligned", "coverage", "score"}
ANSWER_FIELDS = {"id", "decision", "reason"}
FIELDS = {"status", "work_id", "challenge", "fixture_sha256", "answers", "extra_tests"}


@dataclass(frozen=True)
class Review:
    disposition: str
    reason: str
    raw_sha256: str | None = None
    criteria: tuple[tuple[str, str], ...] = ()
    provider_contacted: bool = False
    model_verified: bool = False
    usage_verified: bool = False
    cost_verified: bool = False
    independent_review_verified: bool = False
    grant_allowed: bool = False
    retry_allowed: bool = False
    dispatch_allowed: bool = False
    execution_allowed: bool = False
    integration_allowed: bool = False
    promotion_evidence: bool = False
    transport_qualified: bool = False


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _constant(_):
    raise ValueError("nonfinite")


def _json(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                      parse_constant=_constant)


def _values(row):
    return (all(type(row[k]) is bool or row[k] is None
                for k in ("complete", "baseline", "aligned"))
            and all(row[k] is None or type(row[k]) is int and 0 <= row[k] <= 100
                    for k in ("coverage", "score")))


def _matching(row):
    if not _values(row):
        raise ValueError("invalid input")
    return [
        (row["complete"] is not True, "HOLD", "incomplete_or_unknown"),
        (row["baseline"] is not True, "HOLD", "baseline_missing"),
        (row["aligned"] is not True, "HOLD", "alignment_unknown_or_mismatch"),
        (row["coverage"] is None or row["coverage"] < 90, "HOLD",
         "coverage_insufficient_or_unknown"),
        (row["score"] is None, "HOLD", "score_unknown"),
        (row["score"] is not None and row["score"] >= 60, "REVIEW_CANDIDATE",
         "threshold_met"),
        (True, "NO_ALERT", "below_threshold"),
    ]


def expected(row):
    """Fictitious deterministic rules; not a forest classifier."""
    return next((decision, reason) for match, decision, reason in _matching(row) if match)


def _input_key(row):
    return tuple(row[k] for k in sorted(INPUT_FIELDS))


def evaluate(raw, fixture_bytes, prompt_bytes):
    """Return advisory criteria only. No provenance, authorization or real telemetry."""
    if (type(fixture_bytes) is not bytes or type(prompt_bytes) is not bytes
            or sha(fixture_bytes) != FIXTURE_SHA256 or sha(prompt_bytes) != PROMPT_SHA256):
        return Review("HOLD", "material_pin_mismatch")
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_BYTES:
        return Review("HOLD", "response_size_or_type")
    pin = sha(raw)
    try:
        v = _json(raw)
    except (ValueError, UnicodeError, RecursionError):
        return Review("HOLD", "invalid_json", pin)
    if type(v) is not dict or set(v) != FIELDS:
        return Review("HOLD", "response_shape", pin)
    for k, expected_value in (("status", "UTKAST"), ("work_id", WORK_ID),
                              ("challenge", CHALLENGE), ("fixture_sha256", FIXTURE_SHA256)):
        if type(v[k]) is not str or v[k] != expected_value:
            return Review("HOLD", "response_binding", pin)
    fixture = _json(fixture_bytes)
    cases = fixture["cases"]
    answers, extras = v["answers"], v["extra_tests"]
    if (type(answers) is not list or len(answers) != len(cases)
            or type(extras) is not list or len(extras) != 2):
        return Review("HOLD", "answer_count", pin)
    criteria = []
    for case, row in zip(cases, answers):
        if (type(row) is not dict or set(row) != ANSWER_FIELDS
                or row["id"] != case["id"]
                or any(type(row[k]) is not str for k in ANSWER_FIELDS)):
            return Review("HOLD", "answer_shape_or_order", pin, tuple(criteria))
        outcome = "PASS" if (row["decision"], row["reason"]) == expected(case) else "FAIL"
        criteria.append((case["id"], outcome))
    seen = {_input_key(c) for c in cases}
    for i, row in enumerate(extras, 1):
        id_ = f"E0{i}"
        if (type(row) is not dict or set(row) != INPUT_FIELDS | ANSWER_FIELDS
                or row["id"] != id_ or any(type(row[k]) is not str for k in ANSWER_FIELDS)
                or not _values(row)):
            return Review("HOLD", "extra_shape_or_order", pin, tuple(criteria))
        key = _input_key(row)
        fresh = key not in seen
        seen.add(key)
        boundary = (all(row[k] is True for k in ("complete", "baseline", "aligned"))
                    and row["coverage"] in (89, 90) and row["score"] in (59, 60))
        priority = sum(match for match, _, _ in _matching(row)[:5]) >= 2
        ok = (fresh and (boundary if i == 1 else priority)
              and (row["decision"], row["reason"]) == expected(row))
        criteria.append((id_, "PASS" if ok else "FAIL"))
    if any(status != "PASS" for _, status in criteria):
        return Review("HOLD", "rubric_not_met", pin, tuple(criteria))
    return Review("RUBRIC_MATCH_DRAFT", "manual_review_still_required", pin, tuple(criteria))
