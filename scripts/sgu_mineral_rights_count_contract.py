"""MRR-003a: offline synthetic contract only; no provider adapter or I/O.

Count-only capability is unverified. These fixture shapes are not an SGU schema.
"""
import json

COLLECTIONS = tuple("ut-metaller-industrimineral-" + suffix for suffix in
                    ("ansokta", "beviljade", "forbud", "forfallna"))
MAX_FIXTURE_BYTES = 4096
MAX_COUNT = 2**63 - 1


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("nonfinite")


def _count(body):
    if type(body) is not bytes or not 0 < len(body) <= MAX_FIXTURE_BYTES:
        raise ValueError("body bounds")
    value = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_pairs,
                       parse_constant=_invalid_constant)
    if type(value) is not dict or set(value) != {
        "type", "features", "numberMatched", "numberReturned"
    }:
        raise ValueError("fixture schema")
    if value["type"] != "FeatureCollection" or value["features"] != []:
        raise ValueError("not count-only")
    returned, matched = value["numberReturned"], value["numberMatched"]
    if type(returned) is not int or returned != 0:
        raise ValueError("unexpected returned count")
    if type(matched) is not int or not 0 <= matched <= MAX_COUNT:
        raise ValueError("unknown or invalid matched count")
    return matched


def rehearse(rows, *, synthetic_scope_bound=False):
    """Fixed order, one fixture per layer, all-or-none; never a source PASS.

    The scope flag is simulated, not evidence of provider request binding.
    Rows are normalized tuples (collection, status, complete, body).
    No raw values are retained in a HOLD result.
    """
    hold = {"result": "HOLD", "counts": None, "source_activation": False,
            "live_authorized": False}
    if synthetic_scope_bound is not True or type(rows) is not list:
        return hold
    if len(rows) != len(COLLECTIONS):
        return hold
    counts = {}
    try:
        for expected, row in zip(COLLECTIONS, rows):
            if type(row) is not tuple or len(row) != 4:
                return hold
            collection, status, complete, body = row
            if (collection != expected or type(status) is not int
                    or status != 200 or complete is not True):
                return hold
            counts[expected] = _count(body)
    except (ValueError, RecursionError):
        return hold
    return {"result": "SYNTHETIC_PASS", "counts": counts,
            "source_activation": False, "live_authorized": False}
