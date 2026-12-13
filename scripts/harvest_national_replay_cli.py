"""Fixed national snapshot replay CLI, Linux runner only."""
import argparse
import hashlib
import json
import resource
import time
from pathlib import Path
from .harvest_frozen_manifest_replay import EXPECTED, replay
from .harvest_replay_baseline import verify_baseline

def run(root, output):
    if output.exists():
        raise ValueError("output already exists")
    start = time.monotonic()
    path = root / "national-harvest.json"
    if path.stat().st_size != EXPECTED["export_bytes"]:
        raise ValueError("export size mismatch")
    raw = path.read_bytes()
    manifest = json.loads((root / "export-manifest.json").read_bytes())
    restore = json.loads((root / "restore-report.json").read_bytes())
    report = replay(raw, manifest, restore, expected=EXPECTED)
    partition = report["partition"]
    if (partition["source_count"], partition["projected_count"], partition["quarantine_count"]) != (133809, 133799, 10):
        raise ValueError("reviewed census count mismatch")
    if partition["quarantine_reasons"] != {"invalid_source": 8, "projected_invalid_topology": 2}:
        raise ValueError("reviewed quarantine reason mismatch")
    if hashlib.sha256(path.read_bytes()).hexdigest() != EXPECTED["export_sha256"]:
        raise ValueError("source changed")
    report.update(verify_baseline(report))
    report["elapsed_seconds"] = round(time.monotonic() - start, 3)
    report["peak_rss_kib_linux"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    with output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.root, args.output)
    except Exception:
        raise SystemExit("FAIL: national replay did not complete") from None

if __name__ == "__main__":
    main()
