"""In-memory Samråd national ZIP fixture delta. No real storage or source access."""
from dataclasses import dataclass
import hashlib
import json
import re

import sks_daily_route_policy_f1 as f1
import sks_daily_semantic_parity_f3 as f3

LAYERS = ("points", "lines", "areas")
FORMAT = "samrad-national-fixture-delta-v1"


@dataclass(frozen=True)
class Snapshot:
    context: f1.Context
    original_sha256: str
    counts: tuple
    rows: tuple
    sha256: str


@dataclass(frozen=True)
class Delta:
    base_sha256: str
    target_sha256: str
    context: f1.Context
    original_sha256: str
    counts: tuple
    added: tuple
    updated: tuple
    absent_from_snapshot: tuple


def digest_ok(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def context_ok(context):
    return (f1.context_ok(context) and context.product == "samrad"
            and context.layers == LAYERS)


def _build(context, original_sha256, counts, rows):
    f3.need(context_ok(context) and digest_ok(original_sha256), "context_or_original")
    envelope = [FORMAT, context.product, context.delivery_day, context.scope,
                context.version, context.profile, context.layers,
                original_sha256, counts, rows]
    sha = hashlib.sha256(json.dumps(envelope, ensure_ascii=True,
                         separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return Snapshot(context, original_sha256, counts, rows, sha)


def freeze(delivery, original_sha256, *, original_preserved):
    """Fixture assertions only: no custody/actual completeness proof. Baseline has no events."""
    f3.need(type(delivery) is f3.Delivery and context_ok(delivery.context)
            and delivery.route == "ZIP", "context_or_route")
    f3.need(original_preserved is True and digest_ok(original_sha256), "original")
    rows = tuple(sorted(f3.index(delivery, delivery.context).items()))
    return _build(delivery.context, original_sha256, delivery.expected_counts, rows)


def _validate(snapshot):
    # Reject tampered or malformed projections by round-tripping F3's exact row contract.
    f3.need(type(snapshot) is Snapshot and context_ok(snapshot.context)
            and type(snapshot.rows) is tuple and len(snapshot.rows) <= f3.MAX_ROWS
            and digest_ok(snapshot.sha256) and digest_ok(snapshot.original_sha256), "state")
    records = []
    try:
        for i, item in enumerate(snapshot.rows):
            key, value = item
            layer, stable = key
            (case, status, area), coords = value
            family = f3.FAMILIES[layer]
            coordinates = (list(coords) if family == "Point" else
                           [list(v) for v in coords])
            if family == "Polygon":
                coordinates = [coordinates]
            records.append(dict(layer=layer, stable_id=stable, object_id=i+1,
                                attrs=dict(case=case, status=status, area_m2=area),
                                geometry=dict(type=family, coordinates=coordinates, crs=3006)))
        delivery = f3.Delivery("ZIP", snapshot.context, snapshot.counts, True, tuple(records))
        canonical = freeze(delivery, snapshot.original_sha256, original_preserved=True)
    except (TypeError, KeyError, ValueError, IndexError):
        raise f3.Hold("state") from None
    f3.need(canonical == snapshot, "state")
    return dict(canonical.rows)


def _comparable(base, target):
    f3.need(context_ok(base) and context_ok(target)
            and (base.product, base.scope, base.profile, base.layers)
            == (target.product, target.scope, target.profile, target.layers)
            and base.delivery_day < target.delivery_day, "incomparable")


def plan(base, target):
    """Pure candidate; missing identity means absent in this observation, never legal deletion."""
    a, b = _validate(base), _validate(target)
    _comparable(base.context, target.context)
    return Delta(base.sha256, target.sha256, target.context, target.original_sha256,
                 target.counts,
                 tuple((k, b[k]) for k in sorted(b.keys() - a.keys())),
                 tuple((k, b[k]) for k in sorted(a.keys() & b.keys()) if a[k] != b[k]),
                 tuple(sorted(a.keys() - b.keys())))


def replay(base, delta, *, expected_target_sha256):
    """Require independent fixture target digest; reject malformed/non-minimal delta."""
    a = _validate(base)
    f3.need(type(delta) is Delta and delta.base_sha256 == base.sha256
            and digest_ok(expected_target_sha256)
            and delta.target_sha256 == expected_target_sha256, "binding")
    _comparable(base.context, delta.context)
    f3.need(all(type(items) is tuple and len(items) <= f3.MAX_ROWS for items in
                (delta.added, delta.updated, delta.absent_from_snapshot)), "delta_shape")
    try:
        for key in delta.absent_from_snapshot:
            f3.need(key in a, "absence")
            del a[key]
        for key, value in delta.updated:
            f3.need(key in a and a[key] != value, "update")
            a[key] = value
        for key, value in delta.added:
            f3.need(key not in a, "addition")
            a[key] = value
        result = _build(delta.context, delta.original_sha256, delta.counts,
                        tuple(sorted(a.items())))
        _validate(result)
    except (TypeError, KeyError, ValueError, IndexError):
        raise f3.Hold("delta_invalid") from None
    f3.need(result.sha256 == expected_target_sha256 and plan(base, result) == delta,
            "delta_binding")
    return result
