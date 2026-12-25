"""Offline retained archive timestamp census; never asserts a complete source observation."""
import argparse
import datetime as dt
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

LOCAL = ZoneInfo("Europe/Stockholm")
PATTERNS = {
    "planned": r"data/snapshots/(\d{8}T\d{6}Z)\.json",
    "completed": r"data/snapshots/completed_(\d{8}T\d{6}Z)\.geojson\.gz",
    "samrad": r"data/samrad_snapshots/samrad_(\d{8}T\d{6}Z)\.json\.gz",
}
DIRS = {"regional": {"data", "data/snapshots"}, "samrad": {"data", "data/samrad_snapshots"}}
KINDS = {"regional": ("planned", "completed"), "samrad": ("samrad",)}
SHA = re.compile(r"[0-9a-f]{40}")


def parse_tree(tree, kind, expected_ref):
    if (not SHA.fullmatch(expected_ref) or tree.get("sha") != expected_ref
            or tree.get("truncated") is not False):
        raise ValueError("unexpected or incomplete tree")
    rows = {k: [] for k in KINDS[kind]}
    paths = set()
    for entry in tree["tree"]:
        path = entry["path"]
        if path in paths or not SHA.fullmatch(entry["sha"]):
            raise ValueError("duplicate or invalid entry")
        paths.add(path)
        if entry["type"] == "tree" and entry["mode"] == "040000" and path in DIRS[kind]:
            continue
        if entry["type"] != "blob" or entry["mode"] != "100644":
            raise ValueError("unexpected object")
        size = entry["size"]
        if type(size) is not int or size <= 0:
            raise ValueError("invalid blob size")
        for key in rows:
            match = re.fullmatch(PATTERNS[key], path)
            if match:
                stamp = dt.datetime.strptime(match[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)
                rows[key].append((stamp, size))
                break
        else:
            raise ValueError(f"unexpected archive path: {path}")
    if not all(rows.values()):
        raise ValueError("empty archive")
    return rows


def days(start, end):
    return [start + dt.timedelta(days=i) for i in range((end-start).days+1)]


def summarize(rows, cutoff):
    closed = [(stamp, size) for stamp, size in rows if stamp.astimezone(LOCAL).date() <= cutoff]
    if not closed:
        raise ValueError("no dated entries through cutoff")
    local = {stamp.astimezone(LOCAL).date() for stamp, _ in closed}
    first, last = min(local), max(local)
    observed = sorted(local)
    historical_gaps = sorted(set(days(first, last)) - local)
    trailing = days(last + dt.timedelta(days=1), cutoff)
    return {
        "retained_paths_through_cutoff": len(closed),
        "retained_path_bytes_through_cutoff": sum(size for _, size in closed),
        "excluded_later_paths": len(rows)-len(closed),
        "first_local_day": first.isoformat(),
        "last_local_day": last.isoformat(),
        "latest_retained_utc_timestamp": max(stamp for stamp, _ in closed).isoformat(),
        "observed_local_days": len(observed),
        "elapsed_local_days_through_cutoff": len(days(first, cutoff)),
        "observed_local_dates": [d.isoformat() for d in observed],
        "internal_unobserved_days": [d.isoformat() for d in historical_gaps],
        "trailing_unobserved_days": [d.isoformat() for d in trailing],
        "date_evidence_only": True,
    }


def audit(regional, samrad, regional_ref, samrad_ref, cutoff):
    rows = parse_tree(regional, "regional", regional_ref)
    rows.update(parse_tree(samrad, "samrad", samrad_ref))
    result = {k: summarize(v, cutoff) for k, v in rows.items()}
    common_start = max(dt.date.fromisoformat(v["first_local_day"]) for v in result.values())
    common_days = days(common_start, cutoff)
    dates = {k: set(v["observed_local_dates"]) for k,v in result.items()}
    joint = [d.isoformat() for d in common_days if all(d.isoformat() in ds for ds in dates.values())]
    return {
        "schema": "retained-archive-date-census-v1",
        "timezone": "Europe/Stockholm",
        "closed_day_cutoff": cutoff.isoformat(),
        "refs": {"regional": regional_ref, "samrad": samrad_ref},
        "sources": result,
        "common_window": {"start": common_start.isoformat(), "days": len(common_days),
                          "all_three_observed_days": len(joint), "all_three_observed_dates": joint},
        "qualification": "filename_metadata_only_no_source_completeness_or_reconstruction_claim",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--regional", type=Path, required=True)
    p.add_argument("--samrad", type=Path, required=True)
    p.add_argument("--regional-ref", required=True)
    p.add_argument("--samrad-ref", required=True)
    p.add_argument("--closed-day-cutoff", type=dt.date.fromisoformat, required=True)
    a = p.parse_args()
    print(json.dumps(audit(json.loads(a.regional.read_text()), json.loads(a.samrad.read_text()),
                           a.regional_ref, a.samrad_ref, a.closed_day_cutoff), indent=2))
