"""Bounded in-memory compressed checkpoint rehearsal. No storage or source I/O."""
from dataclasses import asdict, dataclass
from datetime import date
import gzip
import json
import zlib

import sks_daily_route_policy_f1 as f1
import sks_samrad_national_delta_d1 as d1
from sks_daily_semantic_parity_f3 import Hold, need

MAX_DAYS = 60
MAX_COMPRESSED = 2 * 1024 * 1024
MAX_RAW = 8 * 1024 * 1024
FORMAT = "samrad-fixture-checkpoint-v1"


@dataclass(frozen=True)
class Witness:
    day: str
    sha256: str


@dataclass(frozen=True)
class Entry:
    kind: str
    data: bytes


def _json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def encode(kind, payload):
    need((kind == "full" and type(payload) is d1.Snapshot)
         or (kind == "delta" and type(payload) is d1.Delta), "entry_kind")
    raw = _json(dict(format=FORMAT, kind=kind, payload=asdict(payload)))
    need(len(raw) <= MAX_RAW, "raw_limit")
    compressed = gzip.compress(raw, compresslevel=6, mtime=0)
    need(len(compressed) <= MAX_COMPRESSED, "compressed_limit")
    return Entry(kind, compressed)


def _tuple_tree(value):
    return tuple(_tuple_tree(v) for v in value) if type(value) is list else value


def decode(entry):
    need(type(entry) is Entry and entry.kind in ("full", "delta")
         and type(entry.data) is bytes and 0 < len(entry.data) <= MAX_COMPRESSED, "entry")
    try:
        reader = zlib.decompressobj(wbits=31)
        raw = reader.decompress(entry.data, MAX_RAW + 1)
        need(len(raw) <= MAX_RAW and reader.eof and not reader.unused_data
             and not reader.unconsumed_tail, "gzip_boundary")
        obj = json.loads(raw)
        need(type(obj) is dict and set(obj) == {"format", "kind", "payload"}
             and obj["format"] == FORMAT and obj["kind"] == entry.kind
             and _json(obj) == raw, "envelope")
        p = obj["payload"].copy()
        p["context"] = f1.Context(**{k: _tuple_tree(v) for k,v in p["context"].items()})
        for key in ("counts", "rows", "added", "updated", "absent_from_snapshot"):
            if key in p:
                p[key] = _tuple_tree(p[key])
        payload = (d1.Snapshot if entry.kind == "full" else d1.Delta)(**p)
        # Exact canonical representation, including field membership and typed context.
        need(_json(dict(format=FORMAT, kind=entry.kind, payload=asdict(payload))) == raw,
             "payload_shape")
        return payload
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError, zlib.error):
        raise Hold("decode") from None


def guarded_plan(base, target):
    delta = d1.plan(base, target)
    added_layers = {key[0] for key, _ in delta.added}
    absent_layers = {key[0] for key in delta.absent_from_snapshot}
    # Conservative fixture HOLD, not a claim that same-layer churn is a rekey.
    need(not added_layers.intersection(absent_layers), "ambiguous_rekey_or_churn")
    need(not any(base.counts[i] > 0 and target.counts[i] == 0
                 for i in range(len(d1.LAYERS))), "layer_disappeared")
    return delta


def witnesses(snapshots):
    return tuple(Witness(s.context.delivery_day, s.sha256) for s in snapshots)


def _check_witnesses(expected):
    need(type(expected) is tuple and 0 < len(expected) <= MAX_DAYS, "history_limit")
    previous = ""
    for w in expected:
        need(type(w) is Witness and d1.digest_ok(w.sha256) and type(w.day) is str,
             "witness")
        try:
            need(date.fromisoformat(w.day).isoformat() == w.day and w.day > previous,
                 "witness_order")
        except ValueError:
            raise Hold("witness_order") from None
        previous = w.day


def build(snapshots, expected, *, interval):
    """interval in calendar days; all-full interval=1. No fabricated gap days."""
    _check_witnesses(expected)
    need(type(snapshots) is tuple and len(snapshots) == len(expected)
         and type(interval) is int and 1 <= interval <= MAX_DAYS, "history")
    entries = []
    previous = None
    checkpoint_day = None
    for target, witness in zip(snapshots, expected):
        d1._validate(target)
        need(Witness(target.context.delivery_day, target.sha256) == witness, "witness_binding")
        day = date.fromisoformat(witness.day)
        delta = guarded_plan(previous, target) if previous is not None else None
        if checkpoint_day is None or (day-checkpoint_day).days >= interval:
            entries.append(encode("full", target))
            checkpoint_day = day
        else:
            entries.append(encode("delta", delta))
        previous = target
    return tuple(entries)


def restore(entries, expected, index):
    """Replay nearest independently pinned checkpoint to exact requested observation."""
    _check_witnesses(expected)
    need(type(entries) is tuple and len(entries) == len(expected)
         and type(index) is int and 0 <= index < len(entries), "index")
    need(all(type(e) is Entry and e.kind in ("full","delta") for e in entries),
         "entry_kind")
    need(entries[0].kind == "full", "baseline")
    start = index
    while start > 0 and entries[start].kind != "full":
        start -= 1
    state = decode(entries[start])
    d1._validate(state)
    need(Witness(state.context.delivery_day, state.sha256) == expected[start], "checkpoint_binding")
    for pos in range(start+1, index+1):
        delta = decode(entries[pos])
        target = d1.replay(state, delta, expected_target_sha256=expected[pos].sha256)
        need(guarded_plan(state, target) == delta
             and target.context.delivery_day == expected[pos].day, "transition")
        state = target
    return state
