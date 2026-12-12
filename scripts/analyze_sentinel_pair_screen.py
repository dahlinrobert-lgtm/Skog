"""Offline Sentinel-2 pair screening of the frozen five-event pilot."""
import argparse
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

from scripts.analyze_sentinel_metadata_inventory import analyze_report

SOURCE_SHA = "4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96"

def screen(report):
    analyze_report(report)
    if report.get("source_snapshot_id") != "20261202T180727Z" or len(report["events"]) != 5:
        raise ValueError("unexpected frozen cohort")
    rows = []
    for index, event in enumerate(report["events"], 1):
        anchor = date.fromisoformat(event["provisional_anchor"])
        start = date.fromisoformat(event["search_window"]["start"])
        end = date.fromisoformat(event["search_window"]["end"])
        if not start < anchor < end:
            raise ValueError("invalid window")
        before, after = [], []
        for item in event["sentinel"]["sentinel-2-l2a"]["items"]:
            coverage, cloud = item.get("event_polygon_coverage_percent"), item.get("cloud_cover_percent")
            grid = item.get("grid_code")
            if not (item.get("spatial_coverage_status") == "measured"
                    and type(coverage) in (int, float) and 99.99 <= coverage <= 100
                    and type(cloud) in (int, float) and 0 <= cloud <= 20
                    and isinstance(grid, str) and re.fullmatch(r"MGRS-[0-9]{2}[A-Z]{3}", grid)):
                continue
            try:
                dt = datetime.fromisoformat(item["acquired_at"].replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    continue
                day = dt.astimezone(timezone.utc).date()
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
            if not start <= day <= end or day == anchor:
                continue
            candidate = (cloud, day.isoformat(), grid, hashlib.sha256(item["item_id"].encode()).hexdigest())
            (before if day < anchor else after).append(candidate)
        pairs = [(a,b) for a in before for b in after if a[2] == b[2]]
        best = min(pairs, key=lambda p: (p[0][0]+p[1][0], p)) if pairs else None
        rows.append({"polygon": index, "before": len(before), "after": len(after),
                     "pairs": len(pairs), "best": [{"cloud": c[0], "date": c[1], "item_sha256": c[3]} for c in best] if best else None})
    return {"status": "complete", "source_snapshot_id": report["source_snapshot_id"],
            "events": rows, "qualified": sum(r["pairs"] > 0 for r in rows),
            "pair_count": sum(r["pairs"] for r in rows),
            "interpretation": "provisional_anchor_scene_metadata_only_not_forest_change"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.input.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("source digest mismatch")
    result = screen(json.loads(raw))
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
