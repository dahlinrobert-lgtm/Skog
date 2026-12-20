"""Read-only, offline PR-publication coordination from a bounded GitHub snapshot."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path, PurePosixPath
import re
import sys

REPOSITORY = "dahlinrobert-lgtm/Skog"
MAX_AGE = timedelta(minutes=5)
RECENT = timedelta(hours=48)
MAX_PRS = 500
MAX_PATHS = 10000
SHARED = {
    "AGENTS.md", "docs/AI_HANDOVER.md", "docs/SKOGSKOLL_SOURCE_STATUS.md",
    "docs/SKOGSKOLL_DATA_OVERVIEW.md", "docs/PROJECT_MANAGER_RULES.md",
    ".github/gpkg-test-route.txt", "scripts/ci_gpkg_checkout.py",
    "scripts/ci_gpkg_route.py", "scripts/ci_gpkg_sharding.py",
    "tests/test_ci_gpkg_checkout.py", "tests/test_ci_gpkg_route.py",
    "tests/test_ci_gpkg_sharding.py",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value),
            "timestamp must be UTC seconds")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def sha(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}", value), "invalid SHA")
    return value


def paths(values, allow_empty=False):
    require(isinstance(values, list) and len(values) <= MAX_PATHS and (allow_empty or values),
            "invalid path list")
    result = set()
    for value in values:
        require(isinstance(value, str) and 0 < len(value) <= 1024 and
                not any(ord(c) < 32 or ord(c) == 127 for c in value) and
                "\\" not in value and not value.startswith("/") and
                all(x not in ("", ".", "..", ".git") for x in value.split("/")) and
                str(PurePosixPath(value)) == value and value not in result, "invalid or duplicate path")
        result.add(value)
    return result


def shared(path):
    return path in SHARED or path.startswith(".github/workflows/")


def evaluate(snapshot, now):
    """Return advice only. No GitHub writes, locks, merges, job cancellation or retry."""
    fields = {"repository", "captured_at", "main_before", "main_after", "base_sha",
              "base_changed_paths", "candidate_paths", "inventory_complete", "open_prs"}
    require(isinstance(snapshot, dict) and set(snapshot) == fields, "invalid snapshot fields")
    require(snapshot["repository"] == REPOSITORY, "wrong repository")
    require(isinstance(now, datetime) and now.tzinfo is not None, "invalid evaluation time")
    observed = timestamp(snapshot["captured_at"])
    first, last, base = (sha(snapshot[k]) for k in ("main_before", "main_after", "base_sha"))
    candidate = paths(snapshot["candidate_paths"])
    changed = paths(snapshot["base_changed_paths"], allow_empty=True)
    require(base != last or not changed, "same base cannot have intervening changed files")
    require(type(snapshot["inventory_complete"]) is bool, "inventory completeness must be boolean")
    prs = snapshot["open_prs"]
    require(isinstance(prs, list) and len(prs) <= MAX_PRS, "invalid PR inventory")
    holds, reviews, overlaps, seen = [], [], [], set()
    if observed > now or now - observed > MAX_AGE:
        holds.append("snapshot_not_fresh")
    if first != last:
        holds.append("main_moved_during_inventory")
    if base != last:
        holds.append("candidate_base_not_current")
    if not snapshot["inventory_complete"]:
        reviews.append("inventory_completeness_unverified")
    for pr in prs:
        require(isinstance(pr, dict) and set(pr) == {"number", "state", "head_sha", "updated_at", "files"},
                "invalid PR record")
        n = pr["number"]
        require(type(n) is int and n > 0 and n not in seen and pr["state"] == "open",
                "duplicate or non-open PR record")
        seen.add(n)
        revision = sha(pr["head_sha"])
        updated = timestamp(pr["updated_at"])
        require(updated <= observed, "PR update newer than captured inventory")
        if pr["files"] is None:
            holds.append(f"pr_{n}_files_unavailable")
            continue
        overlap = candidate & paths(pr["files"], allow_empty=True)
        if not overlap:
            continue
        recent = observed - updated <= RECENT
        critical = sorted(p for p in overlap if shared(p))
        overlaps.append({"pr": n, "head_sha": revision, "recent_update": recent,
                         "paths": sorted(overlap), "shared_paths": critical})
        if recent:
            holds.append(f"pr_{n}_recent_overlap")
        else:
            reviews.append(f"pr_{n}_older_overlap")
    decision = "HOLD" if holds else "REVIEW" if reviews else "READY_FOR_REVIEW"
    return {
        "repository": REPOSITORY, "main_sha": last, "base_sha": base,
        "decision": decision, "holds": holds, "reviews": reviews,
        "observed_open_prs": len(prs), "inventory_complete": snapshot["inventory_complete"],
        "base_overlaps": sorted(candidate & changed), "overlaps": sorted(overlaps, key=lambda x: x["pr"]),
        "scope": sorted(candidate), "confirmed_merge_conflicts": "not_measured",
        "publication_authorized": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--at", help="explicit UTC seconds for reproducible offline replay")
    args = parser.parse_args()
    try:
        require(args.snapshot.stat().st_size <= 16 * 1024 * 1024, "snapshot too large")
        result = evaluate(json.loads(args.snapshot.read_text(encoding="utf-8")),
                          timestamp(args.at) if args.at else datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError) as error:
        print(json.dumps({"decision": "HOLD", "error": str(error), "publication_authorized": False}),
              file=sys.stderr)
        return 3
    print(json.dumps(result, indent=2))
    return {"READY_FOR_REVIEW": 0, "REVIEW": 2, "HOLD": 3}[result["decision"]]


if __name__ == "__main__":
    raise SystemExit(main())
