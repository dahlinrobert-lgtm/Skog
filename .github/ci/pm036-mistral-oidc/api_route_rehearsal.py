"""C1 native API envelope rehearsal. Inert data-only transport; no HTTP or authority."""
from dataclasses import dataclass
import hashlib
import json
import re

from delegation_order_rehearsal import prepare
from delegation_receipt_rehearsal import (
    ATTEMPT_FIELDS, _bounded_history, digest, observe,
)

ORIGIN = "https://api.mistral.ai"
FLASH = "mistral-5-0-flash"
NANO = "mistral-5-0-nano"
PROMPT = "Synthetic PM036 fixture: classify the fictional value 2 as even or odd. Return a JSON object."
CENSUS_SCOPE = b"PM036 synthetic model census fixture v1; Flash and Nano only"
INPUT_CAP, OUTPUT_CAP = 48, 24
MAX_MS = 30_000
# Intentionally fictional EUR micro-unit tariff. Not a provider price or FX rate.
TARIFF = (1_000_000, 2_000_000, 4)  # input/output per million; host micros
TARIFF_PIN = digest("pm036-mock-api-tariff-v1", TARIFF)
HEX = re.compile(r"[0-9a-f]{64}")
MOCK_ID = re.compile(r"mock-completion-[0-9]{3}")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _bad(_):
    raise ValueError("unsupported JSON value")


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _decode(raw, limit):
    if type(raw) is not bytes or not 1 <= len(raw) <= limit:
        raise ValueError("response size")
    # Bound nesting before the parser, including on the larger census envelope.
    depth, quoted, escaped = 0, False, False
    for byte in raw:
        if quoted:
            if escaped:
                escaped = False
            elif byte == 92:
                escaped = True
            elif byte == 34:
                quoted = False
        elif byte == 34:
            quoted = True
        elif byte in (91, 123):
            depth += 1
            if depth > 16:
                raise ValueError("JSON nesting")
        elif byte in (93, 125):
            depth -= 1
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                      parse_constant=_bad, parse_float=_bad)


def _shape(value, fields):
    return type(value) is dict and set(value) == set(fields)


def _integer(value, low=0, high=10**12):
    return type(value) is int and low <= value <= high


def _cost(inp, out):
    # Round up each component; never use floating point or exchange rates.
    return ((inp * TARIFF[0] + 999_999) // 1_000_000 +
            (out * TARIFF[1] + 999_999) // 1_000_000)


@dataclass(frozen=True)
class Request:
    method: str
    origin: str
    path: str
    body: bytes
    max_ms: int
    max_bytes: int
    request_sha256: str


@dataclass(frozen=True)
class MockExchange:
    """Injected inert observation, never a callable/HTTP adapter."""
    request_sha256: str
    origin: str
    path: str
    method: str
    outcome: str
    status: int | None
    elapsed_ms: int
    observed_at: int
    body: bytes
    redirected: bool = False


@dataclass(frozen=True)
class Result:
    disposition: str
    reason: str
    request_sha256: str | None = None
    payload_sha256: str | None = None
    output_sha256: str | None = None
    fixture_model: str | None = None
    fixture_input_tokens: int | None = None
    fixture_output_tokens: int | None = None
    fixture_model_cost_micros: int | None = None
    fixture_host_cost_micros: int | None = None
    fixture_currency: str | None = None
    fixture_candidate_ids: tuple = ()
    receipt_sha256: str | None = None
    provider_contacted: bool = False
    actual_model_verified: bool = False
    actual_usage_verified: bool = False
    actual_cost_verified: bool = False
    independent_authority_verified: bool = False
    transport_qualified: bool = False
    dispatch_allowed: bool = False
    retry_allowed: bool = False
    execution_allowed: bool = False
    integration_allowed: bool = False
    budget_reserved: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False


def _request(order, spec, kind):
    if kind == "census":
        if spec["input_sha256"] != sha(CENSUS_SCOPE):
            return None
        method, path, body, limit = "GET", "/v1/models", b"", 256 * 1024
    elif kind == "completion":
        if (spec["input_sha256"] != sha(PROMPT.encode("utf-8"))
                or spec["model"] != "mock-mistral-general"):
            return None
        method, path, limit = "POST", "/v1/chat/completions", 8192
        body = encode({"model": FLASH, "messages": [{"role": "user", "content": PROMPT}],
                       "n": 1, "stream": False, "max_tokens": OUTPUT_CAP,
                       "tool_choice": "none"})
    else:
        return None
    packet = dict(work_id=order.work_id, message_id=order.message_id, kind=kind,
                  origin=ORIGIN, method=method, path=path, body_sha256=sha(body),
                  max_ms=MAX_MS, max_bytes=limit, redirects=False, retry=False,
                  tariff_sha256=TARIFF_PIN)
    return Request(method, ORIGIN, path, body, MAX_MS, limit,
                   digest("pm036-mock-api-request-v1", packet))


def prepare_request(tasks, spec, *, prepared_at, order_history, kind, tariff_pin):
    """Prepare a fixture request from the existing order, not a dispatch object."""
    if type(kind) is not str or type(tariff_pin) is not str or tariff_pin != TARIFF_PIN:
        return None
    order = prepare(tasks, spec, now=prepared_at, history=order_history)
    if order.disposition != "UTKAST":
        return None
    if (kind == "completion" and
            (INPUT_CAP + OUTPUT_CAP > spec["model_tokens"]
             or _cost(INPUT_CAP, OUTPUT_CAP) > spec["model_cost_micros"]
             or _cost(INPUT_CAP, OUTPUT_CAP) + spec["review_cost_micros"] + TARIFF[2]
             > spec["total_cost_cap_micros"])):
        return None
    if kind == "census" and TARIFF[2] + spec["review_cost_micros"] > spec["total_cost_cap_micros"]:
        return None
    return _request(order, spec, kind)


def rehearse(tasks, spec, *, prepared_at, order_history, kind, tariff_pin, attempt,
             witness, witness_pin, consumed_messages, exchange, now, stop=False):
    """Join independently retained (but unauthenticated) fixture pins and observations.

    No persistence or actual clock. No caller executable, environment, credentials or
    networking. A match can be replayed and is never authority/real cost evidence.
    """
    def hold(reason, **info):
        return Result("HOLD", reason, **info)

    if stop is not False:
        return hold("stop")
    req = prepare_request(tasks, spec, prepared_at=prepared_at, order_history=order_history,
                          kind=kind, tariff_pin=tariff_pin)
    if req is None:
        return hold("request_scope_or_budget")
    order = prepare(tasks, spec, now=prepared_at, history=order_history)
    info = dict(request_sha256=req.request_sha256, payload_sha256=sha(req.body))
    if (not _integer(now) or not _bounded_history(consumed_messages)
            or order.message_id in consumed_messages):
        return hold("history_or_clock", **info)
    if (not _shape(attempt, ATTEMPT_FIELDS)
            or type(attempt["work_id"]) is not str or attempt["work_id"] != order.work_id
            or type(attempt["message_id"]) is not str or attempt["message_id"] != order.message_id
            or type(attempt["mode"]) is not str or attempt["mode"] != "fixture_only"
            or not _integer(attempt["ordinal"], 1, 1)
            or not _integer(attempt["attempt_at"], prepared_at, now)
            or attempt["attempt_at"] >= spec["expires_at"]):
        return hold("attempt_binding", **info)
    apin = digest("pm036-mock-attempt-v1", attempt)
    expected = dict(namespace="mock-api-attempt-witness-v1", request_sha256=req.request_sha256,
                    attempt_sha256=apin, message_id=order.message_id,
                    state="mock_spent", reserved_at=attempt["attempt_at"])
    if (not _shape(witness, expected)
            or any(type(witness[k]) is not type(v) or witness[k] != v for k, v in expected.items())
            or type(witness_pin) is not str or not HEX.fullmatch(witness_pin)
            or witness_pin != digest("pm036-mock-api-witness-v1", witness)):
        return hold("witness_binding", **info)
    if (type(exchange) is not MockExchange
            or any(type(getattr(exchange, k)) is not str or getattr(exchange, k) != v
                   for k, v in (("request_sha256", req.request_sha256), ("origin", req.origin),
                                ("method", req.method), ("path", req.path)))
            or exchange.redirected is not False
            or not _integer(exchange.observed_at, attempt["attempt_at"], now)
            or not _integer(exchange.elapsed_ms, 1, req.max_ms)
            or (exchange.observed_at - attempt["attempt_at"]) * 1000 > req.max_ms
            or exchange.elapsed_ms > (exchange.observed_at - attempt["attempt_at"]) * 1000
            or exchange.observed_at >= spec["expires_at"] or now >= spec["expires_at"]):
        return hold("transport_binding_or_time", **info)
    if type(exchange.outcome) is not str or exchange.outcome != "returned":
        return hold("fixture_transport_not_returned", **info)
    if not _integer(exchange.status, 200, 200):
        return hold("http_status", **info)
    try:
        data = _decode(exchange.body, req.max_bytes)
    except (ValueError, UnicodeError, RecursionError):
        return hold("invalid_response_json", **info)
    if kind == "census":
        # Deliberately reduced closed synthetic catalog. Real catalog parser not qualified.
        if (not _shape(data, ("object", "data")) or data["object"] != "list"
                or type(data["data"]) is not list or not 1 <= len(data["data"]) <= 2):
            return hold("census_shape", **info)
        seen = set()
        for row in data["data"]:
            if (not _shape(row, ("id", "capabilities")) or type(row["id"]) is not str
                    or row["id"] not in (FLASH, NANO) or row["id"] in seen
                    or not _shape(row["capabilities"], ("completion_chat",))
                    or row["capabilities"]["completion_chat"] is not True):
                return hold("census_scope", **info)
            seen.add(row["id"])
        info["fixture_candidate_ids"] = tuple(sorted(seen))
        if FLASH not in seen:
            return hold("flash_not_observed", **info)
        return Result("FIXTURE_CENSUS_DRAFT", "no_entitlement_evidence", **info)
    if (not _shape(data, ("id", "object", "created", "model", "choices", "usage"))
            or type(data["id"]) is not str or not MOCK_ID.fullmatch(data["id"])
            or data["object"] != "chat.completion" or data["model"] != FLASH
            or not _integer(data["created"], attempt["attempt_at"], exchange.observed_at)):
        return hold("completion_binding", **info)
    usage = data["usage"]
    if (not _shape(usage, ("prompt_tokens", "completion_tokens", "total_tokens"))
            or not all(_integer(v, 1, 10**9) for v in usage.values())
            or usage["prompt_tokens"] + usage["completion_tokens"] != usage["total_tokens"]):
        return hold("usage_unknown_or_inconsistent", **info)
    inp, out = usage["prompt_tokens"], usage["completion_tokens"]
    cost = _cost(inp, out)
    info.update(fixture_model=FLASH, fixture_input_tokens=inp, fixture_output_tokens=out,
                fixture_model_cost_micros=cost, fixture_host_cost_micros=TARIFF[2],
                fixture_currency=spec["currency"])
    if (inp > INPUT_CAP or out > OUTPUT_CAP or inp + out > spec["model_tokens"]
            or cost > spec["model_cost_micros"]
            or cost + spec["review_cost_micros"] + TARIFF[2] > spec["total_cost_cap_micros"]):
        return hold("fixture_budget_exceeded", **info)
    choices = data["choices"]
    if (type(choices) is not list or len(choices) != 1
            or not _shape(choices[0], ("index", "finish_reason", "message"))
            or not _integer(choices[0]["index"], 0, 0)
            or choices[0]["finish_reason"] != "stop"):
        return hold("completion_choice", **info)
    message = choices[0]["message"]
    if (not _shape(message, ("role", "content")) or message["role"] != "assistant"
            or type(message["content"]) is not str or not message["content"].strip()):
        return hold("completion_content", **info)
    try:
        raw = message["content"].encode("utf-8")
    except UnicodeError:
        return hold("completion_content", **info)
    # No reasoning, tool_calls, arbitrary structured chunks, or execution. The
    # application content is not interpreted here; a separate rubric is mandatory.
    output_pin = sha(raw)
    response = dict(attempt_sha256=apin, work_id=order.work_id,
                    message_id=order.message_id, provider=spec["provider"], model=spec["model"],
                    input_sha256=spec["input_sha256"], source_commit=spec["source_commit"],
                    status="returned", observed_at=exchange.observed_at, output_sha256=output_pin,
                    tokens=inp + out, cost_micros=cost, currency=spec["currency"])
    receipt = observe(tasks, spec, prepared_at=prepared_at, order_history=order_history,
                      attempt=attempt, response=response, review=None,
                      consumed_messages=consumed_messages, now=now)
    if receipt.disposition != "AWAIT_REVIEW":
        return hold("existing_receipt_hold", **info)
    return Result("AWAIT_REVIEW", "fixture_envelope_only", output_sha256=output_pin,
                  receipt_sha256=receipt.response_sha256, **info)
