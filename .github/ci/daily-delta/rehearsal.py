"""Offline-only synthetic comparison; no source, storage or production adapters."""
from copy import deepcopy
from datetime import date, timedelta
import gzip
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from harvest_payload_delta import canonical, digest, snapshot, create_delta, apply_delta

SCOPE = "synthetic-harvest-v1"


def packed(value):
    return len(gzip.compress(canonical(value), compresslevel=9, mtime=0))


def normalized(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("nonempty fixture expected")
    result = {}
    for fid, oid, body in rows:
        if type(fid) is not int or type(oid) is not int or fid in result:
            raise ValueError("invalid or duplicate identity")
        if set(body) != {"attributes", "geometry"}:
            raise ValueError("fixture schema mismatch")
        result[fid] = [fid, oid, deepcopy(body)]
    return dict(sorted(result.items()))


def append(history, day, status, rows=None):
    """Pure append: one scope, one terminal observation per day, no inferred days."""
    previous, objects = replay(history)
    if date.fromisoformat(day).isoformat() != day or (
        history and day <= history[-1]["day"]
    ):
        raise ValueError("out of order or duplicate date")
    if status not in ("complete", "partial", "failed"):
        raise ValueError("unknown status")
    event = {"day": day, "scope": SCOPE, "status": status,
             "previous": digest(history[-1]) if history else None,
             "state": None, "count": None, "changes": [], "objects": {}}
    if status == "complete":
        target = normalized(rows)
        event["state"] = digest(list(target.values()))
        event["count"] = len(target)
        for fid in sorted(previous.keys() | target.keys()):
            if fid not in target:
                event["changes"].append([fid, None])
            elif previous.get(fid) != target[fid]:
                _, oid, body = target[fid]
                keys = []
                for kind in ("attributes", "geometry"):
                    key = digest([kind, body[kind]])
                    keys.append(key)
                    if key not in objects:
                        event["objects"][key] = [kind, body[kind]]
                event["changes"].append([fid, [oid, *keys]])
    elif rows is not None:
        raise ValueError("noncomplete observation is metadata only")
    candidate = history + [event]
    replay(candidate)
    return candidate


def replay(history):
    """Rebuild and verify every accepted state; receipt hashes are not signatures."""
    state, objects, last = {}, {}, None
    for event in history:
        if event["scope"] != SCOPE or event["previous"] != (digest(last) if last else None):
            raise ValueError("scope or chain mismatch")
        day = event["day"]
        if date.fromisoformat(day).isoformat() != day or (last and day <= last["day"]):
            raise ValueError("invalid chronology")
        if event["status"] == "complete":
            fresh = event["objects"]
            for key, payload in fresh.items():
                if key in objects or digest(payload) != key:
                    raise ValueError("duplicate or corrupt object")
            objects.update(deepcopy(fresh))
            used, seen = set(), set()
            for fid, ref in event["changes"]:
                if type(fid) is not int or fid in seen:
                    raise ValueError("invalid or duplicate change")
                seen.add(fid)
                if ref is None:
                    if fid not in state:
                        raise ValueError("invalid removal")
                    del state[fid]
                    continue
                oid, ak, gk = ref
                if ak not in objects or gk not in objects:
                    raise ValueError("missing object")
                if objects[ak][0] != "attributes" or objects[gk][0] != "geometry":
                    raise ValueError("object kind mismatch")
                row = [fid, oid, {"attributes": objects[ak][1], "geometry": objects[gk][1]}]
                if state.get(fid) == row:
                    raise ValueError("redundant change")
                state[fid] = deepcopy(row)
                used.update((ak, gk))
            if not set(fresh) <= used:
                raise ValueError("unreferenced object")
            state = normalized(list(state.values()))
            if event["count"] != len(state) or event["state"] != digest(list(state.values())):
                raise ValueError("state mismatch")
        elif event["status"] in ("partial", "failed"):
            if event["state"] is not None or event["count"] is not None or event["changes"] or event["objects"]:
                raise ValueError("noncomplete state mutation")
        else:
            raise ValueError("unknown status")
        last = event
    return state, objects


def fixture():
    rng = random.Random(20261225)
    rows = []
    for fid in range(1, 22):
        geometry = [[rng.randrange(100000), rng.randrange(100000)] for _ in range(100)]
        geometry.append(geometry[0])
        rows.append([fid, fid, {"attributes": {"label": f"synthetic-{fid}", "status": "A"},
                               "geometry": geometry}])
    for offset in range(73):
        if offset == 36:
            rows[-1][2]["attributes"]["status"] = "B"
        yield (date(2026, 9, 20) + timedelta(days=offset)).isoformat(), deepcopy(rows)


def benchmark():
    history, previous, pool = [], None, {}
    sizes = dict(full=0, existing_payload_delta=0, factored=0)
    for day, rows in fixture():
        receipt = {"day": day, "scope": SCOPE, "status": "complete",
                   "state": digest(rows), "count": len(rows)}
        sizes["full"] += packed({"receipt": receipt, "rows": rows})
        target, target_objects = snapshot(rows, SCOPE, complete=True)
        if previous is None:
            restored = rows
            sizes["existing_payload_delta"] += packed(
                {"receipt": receipt, "manifest": target, "objects": target_objects})
            pool = target_objects
        else:
            delta = create_delta(previous, target, pool, target_objects)
            sizes["existing_payload_delta"] += packed({"receipt": receipt, "delta": delta})
            restored, pool = apply_delta(previous, pool, delta, digest(target))
        assert restored == rows
        previous = target
        history = append(history, day, "complete", rows)
        sizes["factored"] += packed(history[-1])
        assert list(replay(history)[0].values()) == rows
    return {"days": len(history), "full_rows": 73 * 21,
            "change_events": sum(len(e["changes"]) for e in history),
            "stored_attribute_blobs": sum(v[0] == "attributes" for e in history for v in e["objects"].values()),
            "stored_geometry_blobs": sum(v[0] == "geometry" for e in history for v in e["objects"].values()),
            "gzip_bytes_per_individual_daily_record": sizes,
            "status": "synthetic_only"}


class Rehearsal(unittest.TestCase):
    def setUp(self):
        self.rows = next(fixture())[1]
        self.first = append([], "2026-09-20", "complete", self.rows)

    def test_73_days(self):
        result = benchmark()
        self.assertEqual((result["days"], result["full_rows"], result["change_events"]), (73, 1533, 22))
        self.assertEqual((result["stored_attribute_blobs"], result["stored_geometry_blobs"]), (22, 21))
        self.assertLess(result["gzip_bytes_per_individual_daily_record"]["factored"],
                        result["gzip_bytes_per_individual_daily_record"]["existing_payload_delta"])

    def test_no_change_and_row_reorder(self):
        history = append(self.first, "2026-09-21", "complete", self.rows[::-1])
        self.assertEqual(history[-1]["changes"], [])
        self.assertEqual(history[-1]["objects"], {})
        self.assertEqual(history[-1]["state"], history[0]["state"])

    def test_partial_failed_gap_removal_reappearance(self):
        h = append(self.first, "2026-09-21", "partial")
        h = append(h, "2026-09-22", "failed")
        self.assertEqual(list(replay(h)[0].values()), self.rows)
        h = append(h, "2026-09-24", "complete", self.rows[:-1])
        self.assertEqual(h[-1]["changes"], [[21, None]])
        h = append(h, "2026-09-25", "complete", self.rows)
        self.assertEqual(h[-1]["objects"], {})
        self.assertEqual(list(replay(h)[0].values()), self.rows)
        self.assertNotIn("2026-09-23", [e["day"] for e in h])

    def test_reject_duplicate_and_unverified_empty(self):
        for rows in (self.rows + [self.rows[0]], []):
            with self.assertRaises(ValueError):
                append(self.first, "2026-09-21", "complete", rows)
        with self.assertRaises(ValueError):
            append(self.first, "2026-09-21", "partial", self.rows)
        with self.assertRaises(ValueError):
            append(self.first, "2026-09-20", "complete", self.rows)

    def test_corruption_and_missing_prefix(self):
        h = append(self.first, "2026-09-21", "complete", self.rows)
        for bad in (h[1:], [dict(h[0], objects={})] + h[1:],
                    [dict(h[0], state="bad")] + h[1:],
                    [h[0], dict(h[1], scope="other")]):
            with self.assertRaises(ValueError):
                replay(bad)

    def test_branch_rebuild_is_not_cumulative(self):
        h = append(self.first, "2026-09-21", "complete", self.rows)
        later = append(h, "2026-09-23", "complete", self.rows)
        rebuilt = append(self.first, "2026-09-23", "complete", self.rows)
        self.assertNotEqual(digest(later[-1]), digest(rebuilt[-1]))
        self.assertEqual(later[:len(h)], h)
        self.assertNotEqual(len(later), len(rebuilt))


if __name__ == "__main__":
    if sys.argv[1:] == ["--benchmark"]:
        print(json.dumps(benchmark(), indent=2))
    else:
        unittest.main()
