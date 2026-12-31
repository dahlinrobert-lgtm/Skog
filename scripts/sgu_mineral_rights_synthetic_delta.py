"""MRR-006a1: bounded synthetic delta and exact replay; no live schema or storage."""
from datetime import date
import hashlib
import json
import re

from scripts.completed_snapshot_store import canonical_hash

SCHEMA = "synthetic-mrr-v1"
SCOPE = "synthetic-national"
LAYERS = ("synthetic-a", "synthetic-b")
MAX_ROWS = 1000
MAX_BYTES = 2 * 1024 * 1024
DATES = ("application_date", "decision_date", "valid_from", "valid_until")
MATERIAL = ("status", "geometry_sha256") + DATES
ROW_KEYS = {"layer", "synthetic_id", *MATERIAL}
OBS_KEYS = {"schema", "scope", "day", "complete", "counts", "source_sha256", "rows"}


class _Hold(ValueError):
    pass


def _require(condition, reason):
    if not condition:
        raise _Hold(reason)


def _sha(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _day(value):
    _require(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value), "date")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise _Hold("date") from None


def _raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _key(row):
    return row["layer"], row["synthetic_id"]


def _row(row):
    _require(type(row) is dict and set(row) == ROW_KEYS, "row_shape")
    _require(type(row["layer"]) is str and row["layer"] in LAYERS
             and type(row["synthetic_id"]) is str
             and re.fullmatch(r"SYN-[0-9]{1,6}", row["synthetic_id"]), "identity")
    _require(type(row["status"]) is str and row["status"] in
             ("synthetic-pending", "synthetic-active", "synthetic-closed")
             and _sha(row["geometry_sha256"]), "material")
    for field in DATES:
        if row[field] is not None:
            _day(row[field])


def _observation(raw):
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "input_bound")
    try:
        obs = json.loads(raw.decode("utf-8"))
        _require(_raw(obs) == raw, "noncanonical")
    except (UnicodeError, ValueError, RecursionError, TypeError) as exc:
        if isinstance(exc, _Hold):
            raise
        raise _Hold("encoding") from None
    _require(type(obs) is dict and set(obs) == OBS_KEYS, "observation_shape")
    _require(obs["schema"] == SCHEMA and obs["scope"] == SCOPE, "scope_schema")
    _day(obs["day"])
    _require(obs["complete"] is True, "incomplete")
    _require(_sha(obs["source_sha256"]), "source_identity")
    counts = obs["counts"]
    _require(type(counts) is dict and set(counts) == set(LAYERS)
             and all(type(n) is int and 0 <= n <= MAX_ROWS for n in counts.values()), "counts")
    rows = obs["rows"]
    _require(type(rows) is list and len(rows) <= MAX_ROWS, "rows_bound")
    found = dict.fromkeys(LAYERS, 0)
    by_key = {}
    for row in rows:
        _row(row)
        key = _key(row)
        _require(key not in by_key, "duplicate_identity")
        by_key[key] = row
        found[key[0]] += 1
    _require(found == counts, "count_mismatch")
    _require(list(by_key) == sorted(by_key), "row_order")
    return obs, by_key


def _receipt(result, reason, manifest=None, delta=None):
    return dict(result=result, reason=reason, manifest=manifest, delta=delta,
                production_authorized=False, publication_authorized=False,
                legal_removal_authorized=False, source_activation=False,
                customer_events=[])


def _manifest(previous, current, previous_raw, current_raw, gap):
    return dict(schema=SCHEMA, scope=SCOPE, previous_day=previous["day"] if previous else None,
                day=current["day"], previous_sha256=_digest(previous_raw) if previous else None,
                current_sha256=_digest(current_raw), gap_days=gap,
                source_sha256=current["source_sha256"], counts=current["counts"])


def compare(previous_raw, current_raw):
    """Compare two complete canonical generated observations; no persisted state."""
    try:
        current, current_map = _observation(current_raw)
        if previous_raw is None:
            return _receipt("BASELINE", "initial_no_alerts",
                            _manifest(None, current, None, current_raw, None))
        try:
            previous, previous_map = _observation(previous_raw)
        except _Hold:
            raise _Hold("previous_invalid") from None
        days = (_day(current["day"]) - _day(previous["day"])).days
        _require(days >= 0, "out_of_order")
        if days == 0:
            _require(previous_raw == current_raw, "same_day_conflict")
            return _receipt("REPLAY", "same_observation",
                            _manifest(previous, current, previous_raw, current_raw, 0))
        before, after = set(previous_map), set(current_map)
        patch = {
            "added": [current_map[k] for k in sorted(after-before)],
            "updated": [{"previous_row_sha256": canonical_hash(previous_map[k]),
                         "row": current_map[k],
                         "fields": [f for f in MATERIAL if previous_map[k][f] != current_map[k][f]]}
                        for k in sorted(before & after) if previous_map[k] != current_map[k]],
            # This is archive absence, not legal revocation or a customer event.
            "absent": [{"key": list(k), "previous_row_sha256": canonical_hash(previous_map[k])}
                       for k in sorted(before-after)],
        }
        return _receipt("DELTA", "complete_synthetic_comparison",
                        _manifest(previous, current, previous_raw, current_raw, days-1), patch)
    except _Hold as exc:
        return _receipt("HOLD", str(exc))


def replay(previous_raw, receipt, expected_sha256):
    """Restore exact synthetic observation, with separately supplied target pin.

    Return bytes only on complete verification. The pin is a caller fixture
    identity, not authentication or a durable independent witness.
    """
    try:
        previous, rows = _observation(previous_raw)
        _require(type(receipt) is dict and receipt.get("result") == "DELTA"
                 and _sha(expected_sha256), "replay_shape")
        # Bound the patch representation before processing it; this API accepts
        # only generated receipt structures, not untrusted transport input.
        _require(len(_raw(receipt)) <= 2 * MAX_BYTES, "replay_bound")
        manifest = receipt["manifest"]
        patch = receipt["delta"]
        _require(type(manifest) is dict and type(patch) is dict
                 and set(patch) == {"added", "updated", "absent"}
                 and all(type(v) is list and len(v) <= MAX_ROWS for v in patch.values())
                 and manifest.get("previous_sha256") == _digest(previous_raw)
                 and manifest.get("current_sha256") == expected_sha256, "replay_pin")
        for item in patch["absent"]:
            key = tuple(item["key"])
            _require(key in rows and item["previous_row_sha256"] == canonical_hash(rows[key]),
                     "replay_absent")
            del rows[key]
        for item in patch["updated"]:
            row = item["row"]
            _row(row)
            key = _key(row)
            _require(key in rows and item["previous_row_sha256"] == canonical_hash(rows[key]),
                     "replay_update")
            rows[key] = row
        for row in patch["added"]:
            _row(row)
            key = _key(row)
            _require(key not in rows, "replay_added")
            rows[key] = row
        current = _raw(dict(schema=SCHEMA, scope=SCOPE, day=manifest["day"], complete=True,
                            counts=manifest["counts"], source_sha256=manifest["source_sha256"],
                            rows=[rows[k] for k in sorted(rows)]))
        _require(_digest(current) == expected_sha256, "replay_target")
        # Exact deterministic regeneration rejects extra keys, altered field
        # lists, duplicate operations, false flags or changed manifest metadata.
        _require(_raw(compare(previous_raw, current)) == _raw(receipt), "replay_equivalence")
        return current
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        return None
