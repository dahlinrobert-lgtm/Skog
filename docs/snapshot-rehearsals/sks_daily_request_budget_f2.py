"""Pure fixture request reservations shared across SKS products and routes."""
from dataclasses import dataclass

import sks_daily_route_policy_f1 as f1

MAX_LEDGER = 4096
MAX_INT = 10**12


@dataclass(frozen=True)
class Limits:
    minute: int
    hour: int
    day: int
    product_day: int
    day_bytes: int
    product_day_bytes: int


@dataclass(frozen=True)
class Request:
    key: str
    product: str
    route: str
    at: int
    max_bytes: int
    timeout: int


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    journal: tuple[Request, ...]
    production_authorized: bool = False
    snapshot_written: bool = False


def positive(n):
    return type(n) is int and 0 < n <= MAX_INT


def tick(n):
    return type(n) is int and 0 <= n <= MAX_INT


def valid_request(r):
    return (type(r) is Request and f1.token(r.key)
            and type(r.product) is str and r.product in f1.PRODUCTS
            and type(r.route) is str and r.route in f1.ORDER
            and tick(r.at) and positive(r.max_bytes) and positive(r.timeout))


def reserve(context, routes, observations, limits, journal, request, *,
            now, window_start, window_end, already_committed=False, provider_hold=False):
    """Reserve one fixture call before dispatch, never refund on failure.

    The caller supplies complete trusted synthetic journal history and clock.
    No OS time, durable state, locks, network, callbacks or actual authorization.
    """
    def hold(reason):
        return Result("HOLD", reason, journal if type(journal) is tuple else ())

    if (type(limits) is not Limits or not all(positive(v) for v in (
            limits.minute, limits.hour, limits.day, limits.product_day,
            limits.day_bytes, limits.product_day_bytes))
            or not limits.minute <= limits.hour <= limits.day
            or limits.product_day > limits.day or limits.product_day_bytes > limits.day_bytes):
        return hold("invalid_limits")
    if (not all(tick(v) for v in (now, window_start, window_end))
            or not 0 < window_end - window_start <= 86400
            or not window_start <= now < window_end
            or type(provider_hold) is not bool):
        return hold("invalid_window")
    if (type(journal) is not tuple or len(journal) >= MAX_LEDGER
            or not all(valid_request(r) and r.at <= now for r in journal)
            or len({r.key for r in journal}) != len(journal)
            or any(a.at > b.at for a,b in zip(journal, journal[1:]))):
        return hold("invalid_journal")
    if provider_hold:
        return hold("provider_hold")
    choice = f1.evaluate(context, routes, observations, already_committed=already_committed)
    if choice.status != "NEXT_FIXTURE_ONLY":
        return hold("route_hold")
    if (not valid_request(request) or request.at != now
            or request.product != context.product or request.route != choice.fixture_route
            or request.key in {r.key for r in journal}):
        return hold("invalid_request")
    if request.timeout > window_end - now:
        return hold("deadline")
    # Shared sliding windows; endpoints are (now-window, now]. Midnight or
    # switching source product/route cannot erase provider-level reservations.
    for seconds, cap, reason in ((60, limits.minute, "provider_minute"),
                                 (3600, limits.hour, "provider_hour"),
                                 (86400, limits.day, "provider_day")):
        if sum(r.at > now-seconds for r in journal) >= cap:
            return hold(reason)
    daily = tuple(r for r in journal if r.at > now-86400)
    product = tuple(r for r in daily if r.product == context.product)
    if len(product) >= limits.product_day:
        return hold("product_day")
    if sum(r.max_bytes for r in daily) + request.max_bytes > limits.day_bytes:
        return hold("provider_bytes")
    if sum(r.max_bytes for r in product) + request.max_bytes > limits.product_day_bytes:
        return hold("product_bytes")
    return Result("RESERVED_FIXTURE_ONLY", "reserved", journal + (request,))
