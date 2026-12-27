"""D1.1: entirely synthetic diary version/membership storage comparison.

Not a collector, B3/B4 admission, migration, production storage or raw custody.
All inputs are generated offline; format is a benchmark, not an API.
"""
import gzip
import hashlib
import json
from datetime import datetime, timedelta, timezone

COUNTIES = ("synthetic-a", "synthetic-b")
QUERIES = ("synthetic-term-a", "synthetic-term-b")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def fixture(count=1000):
    """20 attempts; skip day 8; two quarantines; overlapping query matches."""
    if type(count) is not int or count < 24 or count > 1000 or count % 2:
        raise ValueError("fixture count")
    source = {}
    for county in COUNTIES:
        for i in range(count // 2):
            key = (county, f"SYN-{i:04d}")
            token = hashlib.sha256(f"{county}/{i}".encode()).hexdigest()
            source[key] = {"title": f"Synthetic nature case {i} {token[:20]}",
                           "status": "open", "source_date": "2026-01-01",
                           "decision_date": None, "municipality": "synthetic-place",
                           "sender_recipient": "synthetic-entity-" + token[20:40],
                           "description": "synthetic-" + token}
    runs = []
    for attempt in range(20):
        day = attempt + (attempt >= 7)
        stamp = (datetime(2026, 1, 1, tzinfo=timezone.utc) +
                 timedelta(days=day)).strftime("%Y-%m-%dT%H:%M:%SZ")
        if attempt in (3, 10, 16):
            for i in range(4):
                source[COUNTIES[0], f"SYN-{i:04d}"]["status"] = f"synthetic-{attempt}"
        if attempt == 5:
            source[COUNTIES[1], "SYN-0000"]["municipality"] = "synthetic-corrected"
        if attempt == 9:
            source[COUNTIES[0], "SYN-NEW"] = dict(source[COUNTIES[0], "SYN-0001"],
                                                title="Synthetic new case")
        if attempt == 15:
            source[COUNTIES[0], "SYN-0000"]["status"] = "synthetic-3"
        rows, units = [], []
        for county in COUNTIES:
            for query in QUERIES:
                selected = [(key, val) for key, val in sorted(source.items())
                            if key[0] == county
                            and (key[1] != "SYN-0002" or attempt not in (4, 5))
                            and (query == QUERIES[0] or key[1].endswith(("0", "2", "NEW")))]
                counts = []
                for start in range(0, len(selected), 100):
                    batch = selected[start:start+100]
                    counts.append(len(batch))
                    for ordinal, (key, val) in enumerate(batch):
                        rows.append({"county": key[0], "case": key[1], "query": query,
                                     "page": len(counts), "ordinal": ordinal,
                                     "projection": dict(val)})
                units.append({"county": county, "query": query, "counts": counts})
        # A partial page and an explicit failed attempt. Retain evidence but
        # neither can advance case state; successful runs are independently scoped.
        if attempt == 6:
            rows.pop()
        runs.append({"receipt": {"run_id": f"synthetic-run-{attempt:02d}",
                                 "stamp": stamp, "units": units,
                                 "request_ok": attempt != 12},
                     "rows": rows})
    return runs


def classify(run):
    """Synthetic count/identity consistency only, not a B3 coverage proof."""
    receipt = run["receipt"]
    slots = set()
    for unit in receipt["units"]:
        for page, count in enumerate(unit["counts"], 1):
            for ordinal in range(count):
                slot = unit["county"], unit["query"], page, ordinal
                if slot in slots:
                    return "QUARANTINE"
                slots.add(slot)
    seen, values = set(), {}
    for row in run["rows"]:
        slot = row["county"], row["query"], row["page"], row["ordinal"]
        key = row["county"], row["case"]
        if slot in seen or slot not in slots:
            return "QUARANTINE"
        seen.add(slot)
        if key in values and values[key] != row["projection"]:
            return "QUARANTINE"
        values[key] = row["projection"]
    return "COMPLETE" if receipt["request_ok"] is True and seen == slots else "QUARANTINE"


def unique_attempts(runs):
    seen = {}
    previous = ""
    for run in runs:
        receipt = run["receipt"]
        run_id, stamp = receipt["run_id"], receipt["stamp"]
        pin = digest(run)
        if run_id in seen:
            if seen[run_id] != pin:
                raise ValueError("run collision")
            continue
        if stamp <= previous:
            raise ValueError("nonmonotonic new run")
        datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
        seen[run_id], previous = pin, stamp
        yield run


def pack(runs):
    versions, attempts = {}, []
    for run in unique_attempts(runs):
        refs = []
        for row in run["rows"]:
            value = [row["county"], row["case"], row["projection"]]
            pin = digest(value)
            if pin in versions and versions[pin] != value:
                raise ValueError("version collision")
            versions[pin] = value
            refs.append([pin, row["query"], row["page"], row["ordinal"]])
        attempts.append({"receipt": run["receipt"], "refs": refs,
                         "pin": digest(run), "disposition": classify(run)})
    return {"schema": "synthetic-diary-delta-v1", "versions": versions,
            "attempts": attempts}


def restore(archive, expected_pins):
    """Rebuild exact observations against independent synthetic run pins."""
    if archive["schema"] != "synthetic-diary-delta-v1":
        raise ValueError("schema")
    versions, result, used = archive["versions"], [], set()
    if len(archive["attempts"]) != len(expected_pins):
        raise ValueError("attempt count")
    for attempt, expected in zip(archive["attempts"], expected_pins):
        rows = []
        for pin, query, page, ordinal in attempt["refs"]:
            if pin not in versions:
                raise ValueError("missing version")
            value = versions[pin]
            if pin not in used and digest(value) != pin:
                raise ValueError("version digest")
            used.add(pin)
            county, case, projection = value
            rows.append({"county": county, "case": case, "query": query,
                         "page": page, "ordinal": ordinal, "projection": projection})
        run = {"receipt": attempt["receipt"], "rows": rows}
        if digest(run) != expected or attempt["pin"] != expected:
            raise ValueError("observation digest")
        if classify(run) != attempt["disposition"]:
            raise ValueError("disposition")
        result.append(run)
    if used != set(versions) or len(list(unique_attempts(result))) != len(result):
        raise ValueError("orphan version or repeated run")
    return result


def fold(runs):
    """Materialization from observations; absence is never a deletion."""
    state, events, receipts = {}, [], []
    revision = 0
    for run in unique_attempts(runs):
        receipt = run["receipt"]
        disposition = classify(run)
        receipts.append([receipt["run_id"], receipt["stamp"], disposition])
        if disposition != "COMPLETE":
            continue
        grouped = {}
        for row in run["rows"]:
            key = row["county"], row["case"]
            value, matches = grouped.setdefault(key, (row["projection"], set()))
            matches.add(row["query"])
        for key, (value, matches) in sorted(grouped.items()):
            old = state.get(key)
            if old is None:
                events.append((receipt["run_id"], key, "first_seen",
                               revision == 0, None, digest(value)))
            elif old["value"] != value:
                events.append((receipt["run_id"], key, "changed", False,
                               digest(old["value"]), digest(value)))
            state[key] = {"value": value, "queries": sorted(matches),
                          "last_seen": receipt["stamp"],
                          "first_seen": old["first_seen"] if old else receipt["stamp"],
                          "count": old["count"] + 1 if old else 1}
        revision += 1
    return state, events, receipts, revision


def benchmark():
    runs = fixture()
    pins = [digest(run) for run in runs]
    full = canonical({"schema": "synthetic-diary-full-v1", "attempts": [
        {"run": run, "pin": pin, "disposition": classify(run)}
        for run, pin in zip(runs, pins)]})
    packed = pack(runs)
    delta = canonical(packed)
    recovered = restore(json.loads(delta), pins)
    if any(canonical(a) != canonical(b) for a, b in zip(runs, recovered)):
        raise AssertionError("observation parity")
    expected = fold(runs)
    if fold(recovered) != expected:
        raise AssertionError("materialization parity")
    full_gzip = gzip.compress(full, compresslevel=6, mtime=0)
    delta_gzip = gzip.compress(delta, compresslevel=6, mtime=0)
    if gzip.decompress(full_gzip) != full or gzip.decompress(delta_gzip) != delta:
        raise AssertionError("gzip roundtrip")
    state, events, receipts, revision = expected
    return {"attempts": len(runs), "admitted": revision,
            "quarantined": len(runs)-revision, "rows": sum(len(r["rows"]) for r in runs),
            "versions": len(packed["versions"]), "current_cases": len(state),
            "baseline_first_seen": sum(e[2] == "first_seen" and e[3] for e in events),
            "later_first_seen": sum(e[2] == "first_seen" and not e[3] for e in events),
            "changed": sum(e[2] == "changed" for e in events),
            "full_bytes": len(full), "delta_bytes": len(delta),
            "full_gzip_bytes": len(full_gzip), "delta_gzip_bytes": len(delta_gzip),
            "full_sha256": hashlib.sha256(full).hexdigest(),
            "delta_sha256": hashlib.sha256(delta).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(benchmark(), sort_keys=True, indent=2))
