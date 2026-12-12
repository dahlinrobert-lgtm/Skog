"""Verify the frozen report and execute the real CLI, without STAC access."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from scripts.analyze_sentinel_pair_screen import SOURCE_SHA

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.archive) as archive:
        matches = []
        for member in archive.infolist():
            if member.filename.endswith(".json") and member.file_size <= 10_000_000:
                raw = archive.read(member)
                if hashlib.sha256(raw).hexdigest() == SOURCE_SHA:
                    matches.append(raw)
        if len(matches) != 1:
            raise ValueError("expected exactly one frozen report")
        source = Path(tmp) / "source.json"
        source.write_bytes(matches[0])
        cmd = [sys.executable, "-m", "scripts.analyze_sentinel_pair_screen",
               "--input", str(source), "--output", str(args.output)]
        subprocess.run(cmd, check=True)
        raw = args.output.read_bytes()
        result = json.loads(raw)
        actual = [(r["before"], r["after"], r["pairs"]) for r in result["events"]]
        if actual != [(0,11,0),(2,1,2),(3,3,9),(0,5,0),(13,9,60)] or result["qualified"] != 3 or result["pair_count"] != 71:
            raise ValueError("frozen reference counts differ")
        replay = subprocess.run(cmd, capture_output=True)
        if replay.returncode == 0 or args.output.read_bytes() != raw:
            raise ValueError("create-only protection failed")
        source.write_bytes(matches[0]+b" ")
        bad = Path(tmp)/"bad.json"
        rejected = subprocess.run(cmd[:-1]+[str(bad)], capture_output=True)
        if rejected.returncode == 0 or bad.exists():
            raise ValueError("digest rejection failed")
        print("Verified: 71 pairs, 3 polygons, create-only and digest rejection")

if __name__ == "__main__":
    main()
