"""D1.3 bounded disposable synthetic canonical diary archive experiment.
Not B3/B4 admission, production format, raw-source custody or migration.
"""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
from time import perf_counter
import zlib

from scripts import diary_delta_storage_rehearsal as d

COUNTIES = tuple(f"synthetic-{x}" for x in "abcd")
QUERIES = tuple(f"synthetic-term-{x}" for x in "abc")
MAX_CASES = 2000
MAX_ATTEMPTS = 60
MAX_ROWS = 3000
MAX_RAW = 64 * 1024 * 1024
MAX_COMPRESSED = 32 * 1024 * 1024
MAX_INDEX = 1024 * 1024
INTERVALS = (7, 30)
FMT = "synthetic-d1.3-v1"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(n, lo, hi):
    return type(n) is int and lo <= n <= hi


def bounded_read(path, limit):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), "fixture path")
    with path.open("rb") as f:
        blob = f.read(limit + 1)
    need(0 < len(blob) <= limit, "file bound")
    return blob


def write_new(path, blob):
    with Path(path).open("xb") as f:
        f.write(blob)


def unzip(blob, limit=MAX_RAW):
    """Single gzip member with explicit compressed and decompressed byte bounds."""
    need(type(blob) is bytes and 0 < len(blob) <= MAX_COMPRESSED, "compressed bound")
    need(number(limit, 1, MAX_RAW), "decode limit")
    obj = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        result = obj.decompress(blob, limit + 1)
    except zlib.error as e:
        raise ValueError("gzip integrity") from e
    need(len(result) <= limit and obj.eof and not obj.unconsumed_tail
         and not obj.unused_data, "gzip limit, truncation or trailing member")
    return result


def decode(raw):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_RAW, "JSON byte bound")
    try:
        value = json.loads(raw)
        need(d.canonical(value) == raw, "noncanonical JSON")
        return value
    except (ValueError, RecursionError, TypeError, OverflowError) as e:
        raise ValueError("invalid canonical fixture JSON") from e


def generated(count=1600, attempts=45, churn_per_mille=5):
    """Heterogeneous synthetic titles/projections, overlaps, corrections and gaps."""
    need(number(count, 32, MAX_CASES) and count % 4 == 0
         and number(attempts, 8, MAX_ATTEMPTS) and number(churn_per_mille, 1, 100),
         "fixture dimensions")
    source = {}
    per = count // 4
    for county in COUNTIES:
        for i in range(per):
            key = (county, f"SYN-{i:04d}")
            token = sha(f"{county}/{i}".encode())
            # Repeated wording plus deterministic variable high-entropy chunks.
            n = (1, 2, 4, 8)[i % 4]
            desc = "synthetic description " + " ".join(
                sha(f"{token}:{j}".encode()) for j in range(n))
            source[key] = {"title": f"Synthetic nature case {i} {token[:16]}",
                           "status": "open", "source_date": "2026-01-01",
                           "decision_date": None, "municipality": "synthetic-place",
                           "sender_recipient": "synthetic-entity-" + token[16:32],
                           "description": desc}
    original_keys = sorted(source)
    base_value = dict(source[original_keys[0]])
    for i in range(attempts):
        if i:
            changes = max(1, count * churn_per_mille // 1000)
            for j in range(changes):
                k = original_keys[(i * 97 + j * 13) % count]
                source[k]["status"] = f"synthetic-revision-{i}"
                if j % 4 == 0:
                    source[k]["municipality"] = f"synthetic-place-{i % 9}"
            if i in (5, 25):
                k = (COUNTIES[i % 4], f"SYN-NEW-{i:02d}")
                source[k] = dict(base_value, title=f"Synthetic newly registered {i}")
            if i == 6:
                source[original_keys[0]]["status"] = "synthetic-corrected"
            if i == 7:
                source[original_keys[0]] = dict(base_value)
        stamp = (d.datetime(2026, 1, 1, tzinfo=d.timezone.utc)
                 + d.timedelta(days=i + (i >= 8))).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows, units = [], []
        for county in COUNTIES:
            candidates = [(k, v) for k, v in sorted(source.items())
                          if k[0] == county and not (i in (3, 4) and k == original_keys[0])]
            for qidx, query in enumerate(QUERIES):
                selected = [(k, v) for k, v in candidates
                            if qidx == 0 or (qidx == 1 and k[1].endswith(("0", "2")))
                            or (qidx == 2 and k[1].endswith("5"))]
                counts = []
                for start in range(0, len(selected), 100):
                    batch = selected[start:start+100]
                    counts.append(len(batch))
                    for ordinal, (k, v) in enumerate(batch):
                        rows.append({"county": k[0], "case": k[1], "query": query,
                                     "page": len(counts), "ordinal": ordinal,
                                     "projection": dict(v)})
                units.append({"county": county, "query": query, "counts": counts})
        if i in (0, 33):
            rows.pop()
        yield {"receipt": {"run_id": f"synthetic-run-{i:02d}", "stamp": stamp,
                           "units": units, "request_ok": i != 11}, "rows": rows}


def validate_receipt(r):
    need(type(r) is dict and set(r) == {"run_id", "stamp", "units", "request_ok"}
         and type(r["run_id"]) is str and r["run_id"].startswith("synthetic-run-")
         and len(r["run_id"]) <= 32 and type(r["stamp"]) is str and len(r["stamp"]) == 20
         and type(r["request_ok"]) is bool and type(r["units"]) is list
         and len(r["units"]) == len(COUNTIES) * len(QUERIES), "receipt shape")
    d.datetime.strptime(r["stamp"], "%Y-%m-%dT%H:%M:%SZ")
    slots, total = set(), 0
    for u in r["units"]:
        need(type(u) is dict and set(u) == {"county", "query", "counts"}
             and u["county"] in COUNTIES and u["query"] in QUERIES
             and type(u["counts"]) is list and len(u["counts"]) <= 6
             and all(number(n, 1, 100) for n in u["counts"]), "unit bounds")
        key = (u["county"], u["query"])
        need(key not in slots, "duplicate unit")
        slots.add(key)
        total += sum(u["counts"])
    need(total <= MAX_ROWS, "total slot bound")


def validate_value(county, case, projection):
    need(county in COUNTIES and type(case) is str and case.startswith("SYN-") and len(case) <= 24
         and type(projection) is dict and set(projection) == {
             "title", "status", "source_date", "decision_date", "municipality",
             "sender_recipient", "description"}
         and all(type(v) is str and len(v) <= 2048
                 for k, v in projection.items() if k != "decision_date")
         and (projection["decision_date"] is None or
              (type(projection["decision_date"]) is str and len(projection["decision_date"]) <= 32)),
         "synthetic value bound")


def validate_run(run):
    need(type(run) is dict and set(run) == {"receipt", "rows"} and type(run["rows"]) is list
         and len(run["rows"]) <= MAX_ROWS, "run shape")
    validate_receipt(run["receipt"])
    for row in run["rows"]:
        need(type(row) is dict and set(row) == {"county", "case", "query", "page", "ordinal", "projection"}
             and row["query"] in QUERIES and number(row["page"], 1, 6)
             and number(row["ordinal"], 0, 99), "row shape")
        validate_value(row["county"], row["case"], row["projection"])


def validate_pack(archive, count):
    need(type(archive) is dict and set(archive) == {"schema", "versions", "attempts"}
         and archive["schema"] == "synthetic-diary-delta-v1"
         and type(archive["versions"]) is dict and len(archive["versions"]) <= count * MAX_ROWS
         and type(archive["attempts"]) is list and len(archive["attempts"]) == count, "segment shape")
    for pin, value in archive["versions"].items():
        need(type(pin) is str and len(pin) == 64 and type(value) is list and len(value) == 3,
             "version shape")
        validate_value(*value)
    for a in archive["attempts"]:
        need(type(a) is dict and set(a) == {"receipt", "refs", "pin", "disposition"}
             and type(a["refs"]) is list and len(a["refs"]) <= MAX_ROWS
             and a["disposition"] in ("COMPLETE", "QUARANTINE"), "attempt shape")
        validate_receipt(a["receipt"])
        for ref in a["refs"]:
            need(type(ref) is list and len(ref) == 4 and type(ref[0]) is str
                 and ref[0] in archive["versions"] and ref[1] in QUERIES
                 and number(ref[2], 1, 6) and number(ref[3], 0, 99), "ref shape")


def initial():
    return {"state": {}, "events": [], "receipts": [], "revision": 0}


def apply(state, run):
    """Incremental copy of D1.1 semantics, checked against unchanged fold."""
    receipt = run["receipt"]
    disposition = d.classify(run)
    state["receipts"].append([receipt["run_id"], receipt["stamp"], disposition])
    if disposition != "COMPLETE":
        return
    grouped = {}
    for row in run["rows"]:
        key = (row["county"], row["case"])
        value, matches = grouped.setdefault(key, (row["projection"], set()))
        matches.add(row["query"])
    for key, (value, queries) in sorted(grouped.items()):
        keystr = "/".join(key)
        old = state["state"].get(keystr)
        if old is None:
            state["events"].append([receipt["run_id"], list(key), "first_seen",
                                    state["revision"] == 0, None, d.digest(value)])
        elif old["value"] != value:
            state["events"].append([receipt["run_id"], list(key), "changed", False,
                                    d.digest(old["value"]), d.digest(value)])
        state["state"][keystr] = {"value": value, "queries": sorted(queries),
                                  "last_seen": receipt["stamp"],
                                  "first_seen": old["first_seen"] if old else receipt["stamp"],
                                  "count": old["count"] + 1 if old else 1}
    state["revision"] += 1


def oracle(runs):
    state, events, receipts, revision = d.fold(runs)
    return {"state": {"/".join(k): v for k, v in state.items()},
            "events": [[e[0], list(e[1]), *e[2:]] for e in events],
            "receipts": receipts, "revision": revision}


def file_write(directory, name, obj):
    raw = d.canonical(obj)
    need(len(raw) <= MAX_RAW, "encoded raw bound")
    compressed = gzip.compress(raw, compresslevel=6, mtime=0)
    need(len(compressed) <= MAX_COMPRESSED, "encoded compressed bound")
    write_new(directory / name, compressed)
    return {"name": name, "raw": len(raw), "gzip": len(compressed), "sha": sha(compressed)}


def file_read(directory, entry, name):
    need(type(entry) is dict and set(entry) == {"name", "raw", "gzip", "sha"}
         and entry["name"] == name and number(entry["raw"], 1, MAX_RAW)
         and number(entry["gzip"], 1, MAX_COMPRESSED), "index entry")
    blob = bounded_read(directory / name, MAX_COMPRESSED)
    need(len(blob) == entry["gzip"] and sha(blob) == entry["sha"], "compressed identity")
    raw = unzip(blob, entry["raw"])
    need(len(raw) == entry["raw"], "raw length")
    return decode(raw)


def index_write(directory, mode, interval, attempts, segments, checkpoints):
    index = {"format": FMT, "mode": mode, "interval": interval, "attempts": attempts,
             "segments": segments, "checkpoints": checkpoints}
    write_new(directory / "index.json", d.canonical(index))


def index_read(directory, anchor):
    ix = decode(bounded_read(directory / "index.json", MAX_INDEX))
    need(type(ix) is dict and set(ix) == {"format", "mode", "interval", "attempts", "segments", "checkpoints"}
         and ix["format"] == FMT and ix["attempts"] == len(anchor["runs"])
         and ix["mode"] in ("full", "delta", "whole")
         and number(ix["interval"], 1, MAX_ATTEMPTS)
         and type(ix["segments"]) is list and type(ix["checkpoints"]) is dict, "index")
    interval, n = ix["interval"], ix["attempts"]
    need((ix["mode"] == "full" and interval == 1) or
         (ix["mode"] == "delta" and interval in INTERVALS) or
         (ix["mode"] == "whole" and interval == n), "index mode")
    ranges = [(a, min(a + interval, n)) for a in range(0, n, interval)]
    need(len(ix["segments"]) == len(ranges), "segment count")
    for entry, (a, b) in zip(ix["segments"], ranges):
        need(entry["start"] == a and entry["end"] == b, "segment range")
    cp = set(str(i) for i in range(interval, n + 1, interval)) if ix["mode"] == "delta" else set()
    need(set(ix["checkpoints"]) == cp and cp <= set(anchor["checkpoints"]), "checkpoint index")
    return ix


def anchor_read(path, trusted_pin):
    raw = bounded_read(path, MAX_INDEX)
    need(sha(raw) == trusted_pin, "external anchor mismatch")
    a = decode(raw)
    need(type(a) is dict and set(a) == {"format", "runs", "checkpoints", "final"}
         and a["format"] == FMT and type(a["runs"]) is list
         and number(len(a["runs"]), 8, MAX_ATTEMPTS)
         and all(type(x) is str and len(x) == 64 for x in a["runs"])
         and type(a["checkpoints"]) is dict, "anchor shape")
    return a


def build_full(directory, anchor_path, count, attempts, churn):
    directory.mkdir()
    segments, pins, cps = [], [], {}
    state, raw_rows, elapsed = initial(), 0, 0.0
    for i, run in enumerate(generated(count, attempts, churn)):
        start = perf_counter()
        validate_run(run)
        pin = d.digest(run)
        pins.append(pin)
        raw_rows += len(run["rows"])
        entry = file_write(directory, f"seg-{i:02d}.gz",
                           {"run": run, "pin": pin, "disposition": d.classify(run)})
        segments.append({"start": i, "end": i+1, "file": entry})
        apply(state, run)
        if any((i+1) % interval == 0 for interval in INTERVALS):
            cps[str(i+1)] = d.digest(state)
        elapsed += perf_counter() - start
    index_write(directory, "full", 1, attempts, segments, {})
    anchor = {"format": FMT, "runs": pins, "checkpoints": cps, "final": d.digest(state)}
    body = d.canonical(anchor)
    write_new(anchor_path, body)
    return sha(body), raw_rows, elapsed


def read_segment(directory, mode, seg, anchor):
    a, b = seg["start"], seg["end"]
    obj = file_read(directory, seg["file"], f"seg-{a:02d}.gz")
    if mode == "full":
        need(type(obj) is dict and set(obj) == {"run", "pin", "disposition"}, "full shape")
        run = obj["run"]
        validate_run(run)
        need(d.digest(run) == obj["pin"] == anchor["runs"][a]
             and d.classify(run) == obj["disposition"], "full observation pin")
        return [run]
    validate_pack(obj, b-a)
    runs = d.restore(obj, anchor["runs"][a:b])
    for run in runs:
        validate_run(run)
    return runs


def runs_read(directory, anchor, start=0, stop=None):
    ix = index_read(directory, anchor)
    stop = ix["attempts"] if stop is None else stop
    need(number(start, 0, ix["attempts"]) and number(stop, start, ix["attempts"]), "read range")
    for seg in ix["segments"]:
        if seg["end"] <= start or seg["start"] >= stop:
            continue
        runs = read_segment(directory, ix["mode"], seg, anchor)
        for i, run in enumerate(runs, seg["start"]):
            if start <= i < stop:
                yield run


def build_delta(directory, original, anchor, interval, checkpoints=True):
    n = len(anchor["runs"])
    need((checkpoints and interval in INTERVALS) or (not checkpoints and interval == n), "archive plan")
    directory.mkdir()
    segments, cps, batch = [], {}, []
    state = initial()
    for i, run in enumerate(runs_read(original, anchor)):
        batch.append(run)
        apply(state, run)
        if len(batch) == interval or i+1 == n:
            start = i+1-len(batch)
            packed = d.pack(batch)
            entry = file_write(directory, f"seg-{start:02d}.gz", packed)
            segments.append({"start": start, "end": i+1, "file": entry})
            batch = []
        if checkpoints and (i+1) % interval == 0:
            need(d.digest(state) == anchor["checkpoints"][str(i+1)], "checkpoint anchor")
            cps[str(i+1)] = file_write(directory, f"cp-{i+1:02d}.gz", state)
    need(d.digest(state) == anchor["final"], "source final anchor")
    index_write(directory, "delta" if checkpoints else "whole", interval, n, segments, cps)


def restore_state(directory, anchor, use_checkpoint=False):
    ix = index_read(directory, anchor)
    state, start = initial(), 0
    if use_checkpoint and ix["checkpoints"]:
        start = max(map(int, ix["checkpoints"]))
        state = file_read(directory, ix["checkpoints"][str(start)], f"cp-{start:02d}.gz")
        need(d.digest(state) == anchor["checkpoints"][str(start)], "checkpoint anchor")
    for i, run in enumerate(runs_read(directory, anchor, start), start + 1):
        apply(state, run)
        if not use_checkpoint and str(i) in ix["checkpoints"]:
            saved = file_read(directory, ix["checkpoints"][str(i)], f"cp-{i:02d}.gz")
            need(saved == state and d.digest(saved) == anchor["checkpoints"][str(i)],
                 "historical checkpoint anchor")
    need(d.digest(state) == anchor["final"], "final projection anchor")
    return state, start


def storage(directory, anchor):
    ix = index_read(directory, anchor)
    seg = [s["file"] for s in ix["segments"]]
    cp = list(ix["checkpoints"].values())
    names = {x["name"] for x in seg + cp} | {"index.json"}
    need({p.name for p in directory.iterdir()} == names, "unexpected file")
    return {"segment_count": len(seg), "checkpoint_count": len(cp),
            "segment_raw_bytes": sum(x["raw"] for x in seg),
            "segment_gzip_bytes": sum(x["gzip"] for x in seg),
            "checkpoint_raw_bytes": sum(x["raw"] for x in cp),
            "checkpoint_gzip_bytes": sum(x["gzip"] for x in cp),
            "index_bytes": (directory / "index.json").stat().st_size,
            "actual_file_bytes": sum(p.stat().st_size for p in directory.iterdir())}


def archive_pins(directory):
    return {p.name: sha(bounded_read(p, MAX_COMPRESSED)) for p in directory.iterdir()}


def grouped_full_control(directory, full, anchor, interval):
    """Matched gzip grouping control, payload-only (no index/checkpoints).
    Explicitly not another storage design or retention format.
    """
    directory.mkdir()
    batch, entries = [], []
    n = len(anchor["runs"])
    for i, run in enumerate(runs_read(full, anchor)):
        batch.append({"run": run, "pin": anchor["runs"][i], "disposition": d.classify(run)})
        if len(batch) == interval or i+1 == n:
            start = i+1-len(batch)
            entry = file_write(directory, f"seg-{start:02d}.gz",
                               {"schema": "synthetic-full-group-v1", "attempts": batch})
            restored = file_read(directory, entry, entry["name"])
            need(restored["schema"] == "synthetic-full-group-v1"
                 and len(restored["attempts"]) == len(batch), "group control shape")
            for j, attempt in enumerate(restored["attempts"], start):
                validate_run(attempt["run"])
                need(d.digest(attempt["run"]) == attempt["pin"] == anchor["runs"][j]
                     and d.classify(attempt["run"]) == attempt["disposition"], "group control pin")
            entries.append(entry)
            batch = []
    return {"segments": len(entries), "raw_bytes": sum(e["raw"] for e in entries),
            "gzip_bytes": sum(e["gzip"] for e in entries)}


def trial(count=1600, attempts=45, churn=5):
    """One local disposable trial. Timings are warm samples, not SLA."""
    with tempfile.TemporaryDirectory(prefix="synthetic-d13-") as tmp:
        root = Path(tmp)
        full, a_file = root / "full", root / "anchor.json"
        pin, rows, elapsed = build_full(full, a_file, count, attempts, churn)
        anchor = anchor_read(a_file, pin)
        # Independently implemented existing D1.1 fold, not checkpoint reducer.
        expected = oracle(runs_read(full, anchor))
        need(d.digest(expected) == anchor["final"], "independent final fold")
        results = {}
        original_pins = archive_pins(full)
        precompact_pins = None
        for mode, interval, source in (
            ("full", 1, None), ("delta7", 7, full),
            ("delta30_compacted", 30, root / "delta7"),
            ("whole_delta", attempts, full),
        ):
            target = root / mode
            start = perf_counter()
            if source is not None:
                build_delta(target, source, anchor, interval, mode != "whole_delta")
            build_time = elapsed if source is None else perf_counter() - start
            if mode == "delta7":
                precompact_pins = archive_pins(target)
            start = perf_counter()
            recovered, _ = restore_state(target, anchor)
            need(recovered == expected, "projection parity")
            audit_seconds = perf_counter() - start
            start = perf_counter()
            recovered, cp_start = restore_state(target, anchor, use_checkpoint=True)
            need(recovered == expected, "checkpoint projection parity")
            checkpoint_seconds = perf_counter() - start
            start = perf_counter()
            # Last attempt only, but complete containing segment is validated.
            last = list(runs_read(target, anchor, attempts-1, attempts))
            need(len(last) == 1 and d.digest(last[0]) == anchor["runs"][-1], "random access parity")
            single_seconds = perf_counter() - start
            results[mode] = {**storage(target, anchor), "build_seconds": round(build_time, 4),
                             "full_audit_seconds": round(audit_seconds, 4),
                             "checkpoint_restore_seconds": round(checkpoint_seconds, 4),
                             "checkpoint_attempt": cp_start,
                             "tail_attempts": attempts-cp_start,
                             "last_attempt_seconds": round(single_seconds, 4)}
        # Matched-group control isolates codec grouping from version dedup,
        # and verifies every original observation pin in each control.
        controls = {label: grouped_full_control(root / f"full-group-{label}", full, anchor, interval)
                    for label, interval in (("7", 7), ("30", 30), ("whole", attempts))}
        # Keep originals AND pre-compaction archive throughout; verify bytes and history.
        need(archive_pins(full) == original_pins
             and archive_pins(root / "delta7") == precompact_pins
             and restore_state(full, anchor)[0] == expected
             and restore_state(root / "delta7", anchor)[0] == expected, "original preservation")
        first = sum(e[2] == "first_seen" and e[3] for e in expected["events"])
        later = sum(e[2] == "first_seen" and not e[3] for e in expected["events"])
        return {"cases_initial": count, "attempts": attempts, "churn_per_mille": churn,
                "rows": rows, "admitted": expected["revision"],
                "quarantined": attempts-expected["revision"], "latest_cases": len(expected["state"]),
                "baseline_first_seen": first, "later_first_seen": later,
                "changes": sum(e[2] == "changed" for e in expected["events"]),
                "anchor_bytes": a_file.stat().st_size, "anchor_sha": pin,
                "projection_sha": anchor["final"], "models": results,
                "matched_full_group_payload": controls, "original_bytes_preserved": True,
                "production_qualified": False, "migration_allowed": False}


if __name__ == "__main__":
    print(json.dumps({"low_churn": trial(churn=5), "higher_churn": trial(churn=40)},
                     indent=2, sort_keys=True))
