"""Inert synthetic delegation-order preparation; no authorization or transport."""
from dataclasses import dataclass
import hashlib
import json
import re

from delegation_selection_rehearsal import (
    classify_batch, WORK_ID, HEX64, MAX_BATCH, MAX_AGE, _pin,
)

MODELS = frozenset({"mock-mistral-fast", "mock-mistral-general", "mock-mistral-code"})
MESSAGE_ID = re.compile(r"mock-msg-[0-9a-f]{64}")
PINS = ("parent_prompt_sha256", "rubric_sha256", "data_release_sha256",
        "terms_sha256", "owner_scope_sha256")
BUDGET = ("model_tokens", "review_tokens", "model_cost_micros",
          "review_cost_micros", "total_token_cap", "total_cost_cap_micros")
FIELDS = frozenset(PINS + BUDGET + (
    "work_id", "input_sha256", "source_commit", "reviewer", "subtask_slot",
    "provider", "model", "currency", "issued_at", "expires_at",
))


@dataclass(frozen=True)
class Order:
    disposition: str
    reason: str
    work_id: str | None = None
    message_id: str | None = None
    canonical_metadata: str | None = None
    owner_review_required: bool = True
    dispatch_allowed: bool = False
    execution_allowed: bool = False
    budget_reserved: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False
    transport_qualified: bool = False
    provider_contacted: bool = False


def _history_valid(history):
    if type(history) is not dict or set(history) != {"work_ids", "message_ids"}:
        return False
    for name, pattern in (("work_ids", WORK_ID), ("message_ids", MESSAGE_ID)):
        values = history[name]
        if (type(values) not in (tuple, list) or len(values) > 64
                or any(type(v) is not str or not pattern.fullmatch(v) for v in values)
                or len(set(values)) != len(values)):
            return False
    return True


def prepare(tasks, spec, *, now, history):
    """Prepare a fixture-only draft from a recomputed eligible candidate.

    Caller history and pins are unauthenticated rehearsal inputs, not a ledger.
    Absence of a prior entry is not permission to send.
    """
    def hold(reason):
        return Order("HOLD", reason)

    if type(spec) is not dict or set(spec) != FIELDS:
        return hold("invalid_spec")
    if not _history_valid(history):
        return hold("unknown_history")
    if type(spec["work_id"]) is not str or not WORK_ID.fullmatch(spec["work_id"]):
        return hold("invalid_work_id")
    advice = classify_batch(tasks, now=now)
    chosen = [a for a in advice if a.work_id == spec["work_id"]]
    if len(chosen) != 1 or chosen[0].disposition != "PROPOSE_MISTRAL":
        return hold("candidate_not_eligible")
    task = next(t for t in tasks if t["work_id"] == spec["work_id"])
    if any(type(spec[k]) is not str or spec[k] != task[k]
           for k in ("input_sha256", "source_commit", "reviewer")):
        return hold("candidate_binding")
    if not all(_pin(spec[k], HEX64) for k in PINS):
        return hold("unknown_or_invalid_pin")
    if (spec["provider"] != "mock-mistral" or type(spec["provider"]) is not str
            or type(spec["model"]) is not str or spec["model"] not in MODELS
            or type(spec["currency"]) is not str or spec["currency"] != "EUR"):
        return hold("unknown_model_or_currency")
    if type(spec["subtask_slot"]) is not int or not 1 <= spec["subtask_slot"] <= MAX_BATCH:
        return hold("invalid_slot")
    if (any(type(spec[k]) is not int or not 0 <= spec[k] <= 10**9 for k in BUDGET)
            or min(spec["model_tokens"], spec["review_tokens"]) <= 0
            or spec["model_tokens"] + spec["review_tokens"] > spec["total_token_cap"]
            or spec["model_cost_micros"] + spec["review_cost_micros"] > spec["total_cost_cap_micros"]):
        return hold("unknown_or_excess_budget")
    start, end = spec["issued_at"], spec["expires_at"]
    if (type(start) is not int or type(end) is not int
            or not task["observed_at"] <= start <= now < end <= 10**12
            or end - start > MAX_AGE or end - task["observed_at"] > MAX_AGE):
        return hold("stale_or_invalid_window")
    # Include the exact selector input and order, not caller-provided advice.
    packet = {"schema": "pm036-mock-order-v1", "task": task, "order": spec,
              "status": "UTKAST", "authority": "none"}
    canonical = json.dumps(packet, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    mid = "mock-msg-" + hashlib.sha256(canonical.encode("ascii")).hexdigest()
    if mid in history["message_ids"] or spec["work_id"] in history["work_ids"]:
        return hold("duplicate_or_unresolved_work")
    return Order("UTKAST", "owner_review_required", spec["work_id"], mid, canonical)
