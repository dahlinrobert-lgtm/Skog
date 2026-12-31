"""MRR-006a2: matched in-memory gzip archive experiment over generated observations."""
from datetime import date, timedelta
import gzip
import hashlib
import json
import zlib

from scripts import sgu_mineral_rights_synthetic_delta as d

MODES = ("full", "delta", "checkpoint7", "checkpoint30")
INTERVAL = {"full": 1, "delta": 0, "checkpoint7": 7, "checkpoint30": 30}
MAX_ATTEMPTS = 60
MAX_FRAME = 4 * d.MAX_BYTES
MAX_ANCHOR = 16384


def need(valid, reason):
    if not valid:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def generated(count=800, days=45, churn_per_mille=5):
    """Fixed fictional rows and scenarios, not actual SGU cardinality or churn."""
    need(type(count) is int and 20 <= count <= 900 and count % 2 == 0
         and type(days) is int and 8 <= days <= 59
         and type(churn_per_mille) is int and 1 <= churn_per_mille <= 100, "dimensions")
    rows = {}
    for i in range(count):
        layer = d.LAYERS[i % 2]
        row = dict(layer=layer, synthetic_id=f"SYN-{i}", status="synthetic-pending",
                   geometry_sha256=sha(f"geometry/{i}".encode()),
                   application_date="2020-01-01", decision_date=None,
                   valid_from=None, valid_until=None)
        rows[d._key(row)] = row
    original = sorted(rows)
    attempts = []
    for day in range(days):
        if day == 10:
            continue  # no observation
        if day:
            for j in range(max(1, count * churn_per_mille // 1000)):
                key = original[(day * 97 + j) % count]
                if key not in rows:
                    continue
                new = dict(rows[key])
                if j % 2:
                    new["geometry_sha256"] = sha(f"geometry/{key}/{day}".encode())
                else:
                    new["status"] = ("synthetic-active" if new["status"] == "synthetic-pending"
                                     else "synthetic-pending")
                    new["decision_date"] = str(date(2026, 1, 1) + timedelta(days=day))
                rows[key] = new
        if day == 17:
            rows.pop(original[0], None)
        if day == 21:
            key = (d.LAYERS[0], "SYN-900001")
            rows[key] = dict(rows[original[1]], layer=key[0], synthetic_id=key[1])
        ordered = [rows[k] for k in sorted(rows)]
        counts = {layer: sum(r["layer"] == layer for r in ordered) for layer in d.LAYERS}
        # Retain exact generated rejected observations too; do not advance baseline.
        if day == 25:
            counts[d.LAYERS[0]] += 1
        obs = d._raw(dict(schema=d.SCHEMA, scope=d.SCOPE,
                          day=str(date(2026, 1, 1) + timedelta(days=day)),
                          complete=day != 16, counts=counts,
                          source_sha256=sha(f"synthetic-source/{day}".encode()), rows=ordered))
        attempts.append(obs)
        if day == 5:
            attempts.append(obs)  # exact same-day replay
    return tuple(attempts)


def anchor(attempts):
    need(type(attempts) is tuple and 1 <= len(attempts) <= MAX_ATTEMPTS
         and all(type(b) is bytes and 0 < len(b) <= d.MAX_BYTES for b in attempts), "attempt bounds")
    return d._raw({"sha256": [sha(b) for b in attempts]})


def _decode(raw):
    try:
        value = json.loads(raw.decode("utf-8"))
        need(d._raw(value) == raw, "noncanonical")
        return value
    except (ValueError, UnicodeError, TypeError, RecursionError):
        raise ValueError("invalid canonical fixture") from None


def _unzip(blob):
    need(type(blob) is bytes and 0 < len(blob) <= MAX_FRAME, "compressed bound")
    obj = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        raw = obj.decompress(blob, MAX_FRAME + 1)
    except zlib.error:
        raise ValueError("gzip integrity") from None
    need(0 < len(raw) <= MAX_FRAME and obj.eof and not obj.unused_data
         and not obj.unconsumed_tail, "gzip limit/truncation/trailing data")
    return raw


def _frame(index, accepted, mode, current, receipt):
    result = receipt["result"]
    meta = {k: v for k, v in receipt.items() if k != "delta"}
    patch = receipt["delta"]
    meta["change_counts"] = None if patch is None else {k: len(v) for k, v in patch.items()}
    if result == "HOLD":
        kind, payload = "hold", current.decode("utf-8")
    elif result == "REPLAY":
        kind, payload = "replay", None
    elif result == "BASELINE" or (result == "DELTA" and INTERVAL[mode] and accepted % INTERVAL[mode] == 0):
        kind, payload = "checkpoint", current.decode("utf-8")
    elif result == "DELTA":
        kind, payload = "delta", patch
    else:
        raise ValueError("unexpected disposition")
    return dict(index=index, kind=kind, receipt=meta, payload=payload)


def pack(attempts, mode):
    """New immutable in-memory tuple; no deletion, disk, live input or transport."""
    need(mode in MODES, "mode")
    anchor(attempts)
    previous = None
    accepted = 0
    frames = []
    for i, current in enumerate(attempts):
        receipt = d.compare(previous, current)
        frame = _frame(i, accepted, mode, current, receipt)
        raw = d._raw(frame)
        need(len(raw) <= MAX_FRAME, "frame bound")
        frames.append(gzip.compress(raw, compresslevel=6, mtime=0))
        if receipt["result"] in ("BASELINE", "DELTA"):
            accepted += 1
            previous = current
    return tuple(frames)


def audit(frames, mode, anchor_bytes, anchor_sha256):
    """Verify every original attempt and exact regenerated receipt, not just latest state."""
    need(mode in MODES and type(anchor_bytes) is bytes and 0 < len(anchor_bytes) <= MAX_ANCHOR
         and sha(anchor_bytes) == anchor_sha256, "anchor pin")
    pins = _decode(anchor_bytes)
    need(type(pins) is dict and set(pins) == {"sha256"} and type(pins["sha256"]) is list
         and 1 <= len(pins["sha256"]) <= MAX_ATTEMPTS
         and all(d._sha(p) for p in pins["sha256"]), "anchor shape")
    need(type(frames) is tuple and len(frames) == len(pins["sha256"]), "frame count")
    previous = None
    accepted = held = repeats = chain = longest = checkpoints = 0
    restored = []
    for i, (blob, expected_hash) in enumerate(zip(frames, pins["sha256"], strict=True)):
        frame = _decode(_unzip(blob))
        need(type(frame) is dict and set(frame) == {"index", "kind", "receipt", "payload"}
             and type(frame["index"]) is int and frame["index"] == i, "frame order")
        kind = frame["kind"]
        if kind in ("hold", "checkpoint"):
            need(type(frame["payload"]) is str, "full payload")
            current = frame["payload"].encode("utf-8")
        elif kind == "replay":
            need(previous is not None and frame["payload"] is None, "replay predecessor")
            current = previous
        elif kind == "delta":
            need(previous is not None and type(frame["receipt"]) is dict, "delta predecessor")
            receipt = {k: v for k, v in frame["receipt"].items() if k != "change_counts"}
            receipt["delta"] = frame["payload"]
            current = d.replay(previous, receipt, expected_hash)
            need(current is not None, "delta replay")
        else:
            raise ValueError("frame kind")
        need(0 < len(current) <= d.MAX_BYTES and sha(current) == expected_hash, "attempt pin")
        receipt = d.compare(previous, current)
        expected = _frame(i, accepted, mode, current, receipt)
        need(d._raw(expected) == d._raw(frame), "frame equivalence")
        restored.append(current)
        if kind == "checkpoint":
            checkpoints += 1
            chain = 0
        elif kind == "delta":
            chain += 1
            longest = max(longest, chain)
        if receipt["result"] in ("BASELINE", "DELTA"):
            accepted += 1
            previous = current
        elif receipt["result"] == "HOLD":
            held += 1
        else:
            repeats += 1
    return tuple(restored), dict(accepted=accepted, held=held, repeats=repeats,
                                 checkpoints=checkpoints, max_delta_chain=longest)


def benchmark(count=800, days=45, churn_per_mille=5):
    attempts = generated(count, days, churn_per_mille)
    witness = anchor(attempts)
    witness_sha = sha(witness)
    measures = {}
    retained7 = restored7 = hashes7 = None
    for mode in MODES:
        # Repack the audited seven-observation archive, not original inputs.
        frames = pack(restored7 if mode == "checkpoint30" else attempts, mode)
        restored, stats = audit(frames, mode, witness, witness_sha)
        need(restored == attempts, "exact full-history reconstruction")
        if mode == "checkpoint7":
            retained7, restored7 = frames, restored
            hashes7 = tuple(sha(b) for b in frames)
        if mode == "checkpoint30":
            need(tuple(sha(b) for b in retained7) == hashes7, "original archive changed")
        measures[mode] = dict(compressed_bytes=sum(map(len, frames)),
                              anchor_bytes=len(witness),
                              total_bytes=sum(map(len, frames))+len(witness),
                              **stats)
    return dict(synthetic_initial_rows=count, nominal_days=days,
                churn_per_mille=churn_per_mille, attempts=len(attempts),
                input_canonical_bytes=sum(map(len, attempts)),
                witness_sha256=witness_sha, modes=measures,
                repack_7_to_30_verified=True, original_7_retained=True,
                both_archives_bytes=measures["checkpoint7"]["compressed_bytes"] +
                                    measures["checkpoint30"]["compressed_bytes"] + len(witness),
                actual_storage_verified=False, production_authorized=False)


if __name__ == "__main__":
    print(json.dumps([benchmark(churn_per_mille=p) for p in (5, 40)], sort_keys=True))
