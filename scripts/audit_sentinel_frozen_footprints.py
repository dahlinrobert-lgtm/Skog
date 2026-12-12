"""Offline audit of the digest-pinned historical Sentinel report."""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

SOURCE_SHA = "4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96"

def audit(path):
    with zipfile.ZipFile(path) as archive:
        matches = []
        for member in archive.infolist():
            if member.filename.endswith(".json") and member.file_size <= 10_000_000:
                raw = archive.read(member)
                if hashlib.sha256(raw).hexdigest() == SOURCE_SHA:
                    matches.append(json.loads(raw))
    if len(matches) != 1:
        raise ValueError("frozen digest not uniquely matched")
    report = matches[0]
    if report["source_snapshot_id"] != "20261202T180727Z" or len(report["events"]) != 5:
        raise ValueError("unexpected cohort")
    rows = []
    for index, event in enumerate(report["events"], 1):
        items = event["sentinel"]["sentinel-2-l2a"]["items"]
        rows.append({"polygon": index, "scene_records": len(items),
                     "geometry_objects": sum(isinstance(x.get("geometry"), dict) for x in items),
                     "geometry_digests": sum(isinstance(x.get("geometry_sha256"), str) and bool(re.fullmatch(r"[0-9a-f]{64}", x["geometry_sha256"])) for x in items),
                     "bbox_present": sum(bool(x.get("bbox")) for x in items)})
    return {"source_sha256": SOURCE_SHA, "events": rows,
            "interpretation": "field_presence_only_not_geometric_parity"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive), indent=2))

if __name__ == "__main__":
    main()
