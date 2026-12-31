"""Pure fixture-only route selection; no transport, state, publication or CLI."""
from dataclasses import dataclass
from datetime import date

ORDER = ("ZIP", "FILE", "REST")
PRODUCTS = ("samrad", "planned_harvest", "completed_harvest")
FAILURES = ("RESOURCE_UNAVAILABLE", "DOMAIN_UNAVAILABLE", "DENIED", "RATE_LIMIT",
            "UNKNOWN", "INVALID", "COMPLETE")


@dataclass(frozen=True)
class Context:
    product: str
    delivery_day: str
    scope: str
    version: str
    profile: str
    layers: tuple[str, ...]


@dataclass(frozen=True)
class Route:
    name: str
    domain: str
    fixture_qualified: bool


@dataclass(frozen=True)
class Receipt:
    context: Context
    expected_counts: tuple[int, ...]
    observed_counts: tuple[int, ...]
    identity_ok: bool
    comparable: bool
    original_preserved: bool


@dataclass(frozen=True)
class Observation:
    route: str
    status: str
    receipt: Receipt | None = None


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    fixture_route: str | None = None
    retain_previous: bool = True
    production_authorized: bool = False
    snapshot_written: bool = False


def token(value):
    return type(value) is str and 0 < len(value) <= 128 and value.isascii() and all(
        c.isalnum() or c in "._:-" for c in value)


def context_ok(value):
    if type(value) is not Context or not all(token(v) for v in (
            value.product, value.delivery_day, value.scope, value.version, value.profile)):
        return False
    try:
        if date.fromisoformat(value.delivery_day).isoformat() != value.delivery_day:
            return False
    except ValueError:
        return False
    return (value.product in PRODUCTS and value.scope == "national"
            and type(value.layers) is tuple and 0 < len(value.layers) <= 3
            and all(token(v) for v in value.layers) and len(set(value.layers)) == len(value.layers)
            and (value.product != "samrad" or value.layers == ("points", "lines", "areas")))


def receipt_ok(receipt, context):
    if type(receipt) is not Receipt or not context_ok(receipt.context) or receipt.context != context:
        return False
    if not all(v is True for v in (receipt.identity_ok, receipt.comparable, receipt.original_preserved)):
        return False
    for counts in (receipt.expected_counts, receipt.observed_counts):
        if (type(counts) is not tuple or len(counts) != len(context.layers)
                or not all(type(v) is int and v >= 0 for v in counts)):
            return False
    return receipt.expected_counts == receipt.observed_counts


def evaluate(context, routes, observations=(), *, already_committed=False):
    """Replay ordered synthetic observations against a fixed route preference.

    A route choice is only a fixture nomination. Qualification, domain,
    outage classifications and counts are supplied fixture assertions, not
    authenticated evidence. No callbacks are invoked and no data are written.
    """
    def hold(reason):
        return Decision("KEEP_LAST_GOOD", reason)

    if not context_ok(context) or type(already_committed) is not bool:
        return hold("invalid_context")
    if (type(routes) is not tuple or len(routes) != len(ORDER)
            or not all(type(r) is Route and token(r.domain)
                       and type(r.fixture_qualified) is bool for r in routes)
            or tuple(r.name for r in routes) != ORDER):
        return hold("invalid_routes")
    if (type(observations) is not tuple or len(observations) > len(ORDER)
            or not all(type(o) is Observation and type(o.route) is str
                       and type(o.status) is str and o.status in FAILURES for o in observations)):
        return hold("invalid_observations")
    if already_committed:
        return hold("already_committed" if not observations else "unexpected_after_commit")
    if not routes[0].fixture_qualified:
        return hold("primary_unqualified")
    blocked = set()
    index = 0
    for route in routes:
        if not route.fixture_qualified or route.domain in blocked:
            continue
        if index == len(observations):
            return Decision("NEXT_FIXTURE_ONLY", "ordered_route", route.name)
        obs = observations[index]
        index += 1
        if obs.route != route.name:
            return hold("unexpected_route")
        if obs.status == "COMPLETE":
            if index != len(observations):
                return hold("unexpected_after_complete")
            if not receipt_ok(obs.receipt, context):
                return hold("receipt_not_comparable")
            return Decision("CANDIDATE_ONLY", "fixture_receipt_matches", route.name)
        if obs.receipt is not None:
            return hold("unexpected_receipt")
        if obs.status == "RESOURCE_UNAVAILABLE":
            continue
        if obs.status == "DOMAIN_UNAVAILABLE":
            blocked.add(route.domain)
            continue
        # A denial, throttling, unknown timeout or invalid payload may not
        # initiate an alternate route (including on a different domain).
        return hold("stop_" + obs.status.lower())
    return hold("routes_exhausted" if index == len(observations) else "unexpected_route")
