"""T1F synthetic injection-recovery: development selection then locked evaluation."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from scripts import sentinel_temporal_signal_synthetic as t1e

PROTOCOL = {
    "version": "SAT-FUSION-T1F-1",
    "dev_seeds": [1801, 1802],
    "eval_seeds": [1803, 1804],
    "scenarios": list(t1e.SCENARIOS),
    "repeats": 32,
    "amplitudes": [0, .01, .025, .05, .075, .10, .15],
    "thresholds": [i / 1000 for i in range(15, 201, 5)] + [.3],
    "methods": {"raw": [[1, 1]], "control": [[1, 1]],
                "stack": [[3, 6], [5, 10]]},
    "null_budget_percent": 5,
    "selection": "max conservative hits, min early, min null false, shorter stack, lower threshold",
    "counterfactual": "paired null no candidate anywhere; no causal claim",
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def protocol_receipt():
    return {"protocol": PROTOCOL,
            "evaluator_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "generator_sha256": sha256(Path(t1e.__file__).read_bytes()).hexdigest()}


def checked_receipt(path, expected, actual=None):
    value = json.loads(Path(path).read_text())
    if digest(value) != expected or (actual is not None and value != actual):
        raise ValueError("receipt mismatch")
    return value


def write_once(path, value):
    with open(path, "x", encoding="utf-8") as f:
        json.dump(value, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


def inject(rows, onset, amplitude):
    return tuple(replace(e, target=e.target-amplitude)
                 if e.day >= onset and t1e.finite(e.target) else e for e in rows)


def evidence(rows, method, count, window):
    """Threshold-independent upper admissible level per valid slot.

    For stack, candidate iff mean >= threshold and at least ceil(count/2)
    individual values >= threshold/2. Equivalent to min(mean, 2*kth largest).
    None denotes abstention, never zero.
    """
    base = []
    history = []
    scores = []
    for e in rows:
        v = t1e.measure(e, method)
        if e.day < t1e.BASELINE:
            if v is not None:
                base.append(v)
            continue
        if method != "raw" and not e.controls_approved:
            history.clear()
        if v is None or len(base) < t1e.MIN_BASELINE:
            scores.append((e.day, None))
            continue
        drop = mean(base) - v
        if count == 1:
            scores.append((e.day, drop))
            continue
        history.append((e.day, drop))
        history = [(d, x) for d, x in history if e.day-d < window]
        recent = [x for _, x in history[-count:]]
        score = None
        if len(recent) == count:
            k = (count + 1) // 2
            score = min(mean(recent), 2 * sorted(recent, reverse=True)[k-1])
        scores.append((e.day, score))
    return tuple(scores)


def first(scores, threshold):
    return next((d for d, v in scores if v is not None and v >= threshold), None)


def cases(seeds, method, count, window):
    for seed in seeds:
        for scenario in PROTOCOL["scenarios"]:
            for rep in range(PROTOCOL["repeats"]):
                onset, null = t1e.fixture(seed, scenario, 0., rep)
                series = {a: evidence(inject(null, onset, a), method, count, window)
                          for a in PROTOCOL["amplitudes"]}
                yield scenario, onset, series


def account(cases_, threshold):
    rows = []
    for scenario, onset, series in cases_:
        null_hit = first(series[0], threshold)
        for amp, scores in series.items():
            hit = first(scores, threshold)
            if amp == 0:
                state = "null_false" if hit is not None else "null_quiet"
            elif hit is None:
                state = "miss"
            elif hit < onset:
                state = "early"
            elif null_hit is not None:
                state = "ambiguous"
            else:
                state = "conservative"
            rows.append((scenario, amp, state,
                         hit-onset if state == "conservative" else None,
                         sum(v is None for _, v in scores), len(scores)))
    return rows


def summary(rows):
    states = ("null_false", "null_quiet", "miss", "early", "ambiguous", "conservative")
    out = {s: sum(r[2] == s for r in rows) for s in states}
    out["null_n"] = out["null_false"] + out["null_quiet"]
    out["positive_n"] = sum(out[s] for s in states[2:])
    out["abstain"] = sum(r[4] for r in rows)
    out["slots"] = sum(r[5] for r in rows)
    delays = [r[3] for r in rows if r[3] is not None]
    out["mean_delay"] = round(mean(delays), 6) if delays else None
    return out


def within_budget(m):
    return m["null_n"] > 0 and 100*m["null_false"] <= PROTOCOL["null_budget_percent"]*m["null_n"]


def select():
    selected = {}
    for method, windows in PROTOCOL["methods"].items():
        candidates = []
        for count, window in windows:
            data = list(cases(PROTOCOL["dev_seeds"], method, count, window))
            for threshold in PROTOCOL["thresholds"]:
                m = summary(account(data, threshold))
                if within_budget(m):
                    candidates.append(((-m["conservative"], m["early"], m["null_false"],
                                        count, threshold), {"count": count, "window": window,
                                        "threshold": threshold, "dev": m}))
        if not candidates:
            raise ValueError("no feasible configuration")
        selected[method] = min(candidates, key=lambda x: x[0])[1]
    return selected


def evaluate(locked):
    result = {}
    if set(locked) != set(PROTOCOL["methods"]):
        raise ValueError("incomplete lock")
    for method, c in locked.items():
        if ([c["count"], c["window"]] not in PROTOCOL["methods"][method]
                or c["threshold"] not in PROTOCOL["thresholds"] or not within_budget(c["dev"])):
            raise ValueError("invalid locked configuration")
        rows = account(cases(PROTOCOL["eval_seeds"], method, c["count"], c["window"]),
                       c["threshold"])
        result[method] = {"all": summary(rows),
                          "amplitudes": {str(a): summary([r for r in rows if r[1] == a])
                                         for a in PROTOCOL["amplitudes"]},
                          "scenarios": {s: summary([r for r in rows if r[0] == s])
                                        for s in PROTOCOL["scenarios"]}}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("pin", "dev", "eval"))
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--protocol-sha")
    parser.add_argument("--lock")
    parser.add_argument("--lock-sha")
    args = parser.parse_args()
    if args.stage == "pin":
        receipt = protocol_receipt()
        write_once(args.protocol, receipt)
        print(digest(receipt))
        return
    checked_receipt(args.protocol, args.protocol_sha, protocol_receipt())
    if not args.lock:
        parser.error("--lock required")
    if args.stage == "dev":
        lock = {"protocol_sha": args.protocol_sha, "selected": select()}
        write_once(args.lock, lock)
        print(digest(lock))
    else:
        lock = checked_receipt(args.lock, args.lock_sha)
        if lock["protocol_sha"] != args.protocol_sha:
            raise ValueError("lock belongs to another protocol")
        print(json.dumps(evaluate(lock["selected"]), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
