"""Offline test-identity evidence for the authenticated-pin checkout experiment.

Only parses already captured unittest logs; never runs commands or contacts a
provider. Diagnostics are recognized for framing, not treated as assertions.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

EXPECTED = (1, 2, 219)
DIAGNOSTICS = frozenset({
    "SHARED_WRITER_PROGRESS", "SHARED_FINITE_BATCH", "MANAGED_LOAD",
    "MANAGED_WARMUP",
})
EVENT = re.compile(r"(test\w* \([^\r\n()]+\)) \.\.\. (.*)")
COUNT = re.compile(r"Ran (\d+) tests? in [0-9.]+s")


def diagnostic(line):
    prefix, sep, body = line.partition(" ")
    if not sep or prefix not in DIAGNOSTICS:
        return False

    def reject_constant(value):
        raise ValueError("nonfinite JSON diagnostic")

    value = json.loads(body, parse_constant=reject_constant)
    if not isinstance(value, dict):
        raise ValueError("diagnostic must be an object")
    return True


def parse_unittest(output, expected):
    """Preserve ordered occurrences, including intentionally repeated identities."""
    identities = []
    pending = None
    phase = "tests"
    for line in output.splitlines():
        if not line:
            continue
        if phase == "done":
            raise ValueError("unexpected content after terminal OK")
        if phase == "count":
            match = COUNT.fullmatch(line)
            if not match or int(match[1]) != expected or len(identities) != expected:
                raise ValueError("unittest count mismatch")
            phase = "terminal"
            continue
        if phase == "terminal":
            if line != "OK":
                raise ValueError("unittest did not terminate successfully")
            phase = "done"
            continue
        if pending is not None:
            if line == "ok":
                identities.append(pending)
                pending = None
            elif not diagnostic(line):
                raise ValueError("unexpected interleaved unittest output")
            continue
        if line == "-" * 70:
            phase = "count"
            continue
        event = EVENT.fullmatch(line)
        if event:
            identity, suffix = event.groups()
            if suffix == "ok":
                identities.append(identity)
            elif diagnostic(suffix):
                pending = identity
            else:
                raise ValueError("unexpected unittest outcome")
        elif not diagnostic(line):
            raise ValueError("unexpected unittest output")
    if phase != "done" or pending is not None:
        raise ValueError("incomplete unittest evidence")
    return identities


def summarize(outputs):
    if len(outputs) != len(EXPECTED):
        raise ValueError("expected exactly three unittest command logs")
    steps = [parse_unittest(log, n) for log, n in zip(outputs, EXPECTED, strict=True)]
    counts = Counter(steps[2])
    return {"ordered_passes": steps, "pass_occurrences": sum(map(len, steps)),
            "main_distinct_identities": len(counts),
            "main_repeated_occurrences": sum(n - 1 for n in counts.values()),
            "main_repeated_identities": sorted(k for k, n in counts.items() if n > 1)}


def compare(left, right):
    left_report, right_report = summarize(left), summarize(right)
    if left_report != right_report:
        raise ValueError("ordered unittest identity or occurrence mismatch")
    return left_report


def read_logs(paths):
    result = []
    for path in paths:
        if path.stat().st_size > 8 * 1024 * 1024:
            raise ValueError("unittest log exceeds bound")
        result.append(path.read_text(encoding="utf-8"))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs=3, type=Path)
    parser.add_argument("--compare", nargs=3, type=Path)
    args = parser.parse_args()
    logs = read_logs(args.logs)
    result = compare(logs, read_logs(args.compare)) if args.compare else summarize(logs)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
