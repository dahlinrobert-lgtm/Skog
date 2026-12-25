"""Offline-only synthetic response correlation and attribution (no API calls)."""
from dataclasses import dataclass
import hashlib
import json

from delegation_order_rehearsal import prepare, MESSAGE_ID
from delegation_selection_rehearsal import HEX64, _pin

ATTEMPT_FIELDS = {"work_id", "message_id", "attempt_at", "ordinal", "mode"}
RESPONSE_FIELDS = {"attempt_sha256", "work_id", "message_id", "provider", "model",
                   "input_sha256", "source_commit", "status", "observed_at",
                   "output_sha256", "tokens", "cost_micros", "currency"}
REVIEW_FIELDS = {"response_sha256", "reviewer", "rubric_sha256", "reviewed_at",
                 "decision", "tokens", "cost_micros", "currency"}
STATUSES = ("returned", "failed", "timeout", "unknown")


def digest(domain, payload):
    raw = json.dumps({"schema": domain, "payload": payload},
                     sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Receipt:
    disposition: str
    reason: str
    work_id: str | None = None
    message_id: str | None = None
    mock_model: str | None = None
    fixture_response_status: str | None = None
    review_status: str | None = None
    model_tokens: int | None = None
    model_cost_micros: int | None = None
    review_tokens: int | None = None
    review_cost_micros: int | None = None
    fixture_currency: str | None = None
    response_sha256: str | None = None
    provider_contacted: bool = False
    actual_usage_verified: bool = False
    actual_model_verified: bool = False
    actual_review_verified: bool = False
    dispatch_allowed: bool = False
    retry_allowed: bool = False
    execution_allowed: bool = False
    integration_allowed: bool = False
    budget_reserved: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False
    transport_qualified: bool = False


def _shape(v, fields):
    return type(v) is dict and set(v) == fields


def _same(v, expected, keys):
    return all(type(v[k]) is type(expected[k]) and v[k] == expected[k] for k in keys)


def _number(v):
    return type(v) is int and 0 <= v <= 10**12


def _bounded_history(v):
    return (type(v) in (tuple, list) and len(v) <= 64
            and all(type(x) is str and MESSAGE_ID.fullmatch(x) for x in v)
            and len(set(v)) == len(v))


def observe(tasks, spec, *, prepared_at, order_history, attempt, response,
            review, consumed_messages, now):
    """Correlate only fixture claims; no persistent consumption or trust proof.

    The caller must supply independently retained packets in a real design;
    this function cannot establish their provenance or actual cost.
    """
    def hold(reason, **kwargs):
        return Receipt("HOLD", reason, **kwargs)

    order = prepare(tasks, spec, now=prepared_at, history=order_history)
    if order.disposition != "UTKAST":
        return hold("order_not_eligible")
    if not _bounded_history(consumed_messages):
        return hold("history_unknown")
    if order.message_id in consumed_messages:
        return hold("duplicate_response")
    if (not _number(now) or not _shape(attempt, ATTEMPT_FIELDS)
            or not _same(attempt, {"work_id": order.work_id, "message_id": order.message_id,
                                   "ordinal": 1, "mode": "fixture_only"},
                         ("work_id", "message_id", "ordinal", "mode"))
            or not _number(attempt["attempt_at"])
            or not prepared_at <= attempt["attempt_at"] <= now
            or attempt["attempt_at"] >= spec["expires_at"]):
        return hold("attempt_binding")
    if not _shape(response, RESPONSE_FIELDS):
        return hold("response_shape")
    expected = {"attempt_sha256": digest("pm036-mock-attempt-v1", attempt),
                "work_id": order.work_id, "message_id": order.message_id,
                **{k: spec[k] for k in ("provider", "model", "input_sha256", "source_commit")}}
    if not _same(response, expected, expected):
        return hold("response_binding")
    status = response["status"]
    if (type(status) is not str or status not in STATUSES
            or not _number(response["observed_at"])
            or not attempt["attempt_at"] <= response["observed_at"] <= now
            or (status == "returned" and not _pin(response["output_sha256"], HEX64))
            or (status != "returned" and response["output_sha256"] is not None)):
        return hold("response_semantics")
    # Retain individually valid fixture measurements even on failure, expiry or
    # overrun. Unknown/malformed measurements are never replaced with zero.
    currency_ok = type(response["currency"]) is str and response["currency"] == spec["currency"]
    mt = response["tokens"] if _number(response["tokens"]) else None
    mc = response["cost_micros"] if currency_ok and _number(response["cost_micros"]) else None
    info = dict(work_id=order.work_id, message_id=order.message_id,
                mock_model=spec["model"], fixture_response_status=status,
                model_tokens=mt, model_cost_micros=mc,
                fixture_currency=spec["currency"] if currency_ok else None)
    if status != "returned":
        return hold("provider_fixture_" + status, **info)
    model_reason = None
    if mt is None or mc is None:
        model_reason = "model_usage_unknown"
    elif mt > spec["model_tokens"] or mc > spec["model_cost_micros"]:
        model_reason = "model_budget_exceeded"
    elif response["observed_at"] >= spec["expires_at"] or now >= spec["expires_at"]:
        model_reason = "expired"
    # Only canonicalize bounded primitive claims, never arbitrary caller objects.
    if any(type(response[k]) not in (str, int, bool, type(None))
           or (type(response[k]) is str and len(response[k]) > 32)
           or (type(response[k]) is int and abs(response[k]) > 10**12)
           for k in ("tokens", "cost_micros", "currency")):
        return hold(model_reason or "response_semantics", **info)
    rpin = digest("pm036-mock-response-v1", response)
    info["response_sha256"] = rpin
    if review is None:
        if model_reason:
            return hold(model_reason, **info)
        return Receipt("AWAIT_REVIEW", "separate_review_required", **info)
    if not _shape(review, REVIEW_FIELDS):
        return hold(model_reason or "review_shape", **info)
    if not _same(review, {"response_sha256": rpin, "reviewer": spec["reviewer"],
                         "rubric_sha256": spec["rubric_sha256"]},
                 ("response_sha256", "reviewer", "rubric_sha256")):
        return hold(model_reason or "review_binding", **info)
    decision = review["decision"]
    if (type(decision) is not str or decision not in ("pass", "reject", "unknown")
            or not _number(review["reviewed_at"])
            or not response["observed_at"] <= review["reviewed_at"] <= now):
        return hold(model_reason or "review_semantics", **info)
    rt = review["tokens"] if _number(review["tokens"]) else None
    rc = (review["cost_micros"] if type(review["currency"]) is str
          and review["currency"] == spec["currency"] and _number(review["cost_micros"]) else None)
    info.update(review_status=decision, review_tokens=rt, review_cost_micros=rc)
    if model_reason:
        return hold(model_reason, **info)
    if rt is None or rc is None:
        return hold("review_usage_unknown", **info)
    if (rt > spec["review_tokens"] or rc > spec["review_cost_micros"]
            or mt + rt > spec["total_token_cap"] or mc + rc > spec["total_cost_cap_micros"]):
        return hold("review_or_total_budget_exceeded", **info)
    if decision != "pass":
        return hold("review_not_passed", **info)
    return Receipt("REVIEWED_FIXTURE_DRAFT", "no_authority", **info)
