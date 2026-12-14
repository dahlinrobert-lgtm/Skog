"""Strict offline summary of MANAGED_LOAD lines from a saved GitHub job log.

No network, user identifiers, source data, or sensitive payloads are read.
Reject missing, duplicate, inconsistent, and incomplete measurement levels.
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path

COUNTS = (1, 2, 4, 8)
FIELDS = ("elapsed_s", "revoke_ms", "attempts_per_s", "p95_ms",
          "lock_wait_p95_ms", "successful", "blocked", "lock_timeouts",
          "post_commit_blocked")


def parse(log):
    observations = {count: [] for count in COUNTS}
    for line in log.splitlines():
        if "MANAGED_LOAD " not in line:
            continue
        payload = line.split("MANAGED_LOAD ", 1)[1].strip()
        item = json.loads(payload, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
        if type(item) is not dict or set(item) != {"readers", *FIELDS}:
            raise ValueError("unexpected measurement schema")
        count = item["readers"]
        if type(count) is not int or count not in COUNTS:
            raise ValueError("unexpected reader level")
        for field in FIELDS:
            value = item[field]
            if field in ("successful", "blocked", "lock_timeouts", "post_commit_blocked"):
                if type(value) is not int or value < 0:
                    raise ValueError("invalid count")
            elif type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("invalid timing")
        if item["elapsed_s"] <= 0 or item["attempts_per_s"] <= 0:
            raise ValueError("invalid duration or rate")
        if item["lock_timeouts"] or item["post_commit_blocked"] != 5 * count:
            raise ValueError("safety observation failed")
        if item["successful"] <= 0 or item["blocked"] < 6 * count:
            raise ValueError("incomplete response observations")
        observations[count].append(item)
    lengths = [len(observations[n]) for n in COUNTS]
    if not lengths[0] or len(set(lengths)) != 1:
        raise ValueError("missing or unbalanced reader levels")
    result = []
    for count, values in observations.items():
        result.append(dict(readers=count, runs=len(values),
            attempts_per_s_median=statistics.median(v["attempts_per_s"] for v in values),
            p95_ms_median=statistics.median(v["p95_ms"] for v in values),
            lock_wait_p95_ms_median=statistics.median(v["lock_wait_p95_ms"] for v in values),
            revoke_ms_median=statistics.median(v["revoke_ms"] for v in values),
            revoke_ms_max=max(v["revoke_ms"] for v in values),
            elapsed_s_min=min(v["elapsed_s"] for v in values),
            elapsed_s_max=max(v["elapsed_s"] for v in values),
            lock_timeouts=sum(v["lock_timeouts"] for v in values),
            post_commit_blocked=sum(v["post_commit_blocked"] for v in values)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="saved full GitHub Actions job log")
    args = parser.parse_args()
    print(json.dumps({"status": "diagnostic_only", "levels": parse(args.log.read_text(encoding="utf-8"))},
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
