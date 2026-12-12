"""Read-only replay of frozen V2 cohort; print only sanitized aggregate evidence."""
import argparse
import json
from pathlib import Path
from scripts.sentinel_v2_cohort import prepare
from scripts.analyze_sentinel_pair_screen import SOURCE_SHA

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--frozen-archive", type=Path, required=True)
    args = parser.parse_args()
    try:
        rows = prepare(args.data_dir, args.frozen_archive)
        if len(rows) != 5:
            raise ValueError("unexpected cohort size")
    except Exception as exc:
        print(json.dumps({"status":"failed_closed","phase":"cohort_prepare","error_type":type(exc).__name__}))
        return 2
    print(json.dumps({"status":"complete","schema_version":2,"mode":"offline_cohort_replay",
                      "frozen_report_sha256":SOURCE_SHA,"polygon_count":len(rows),
                      "event_geometry_digests_verified":len(rows),
                      "historical_control_digests_present":len(rows),
                      "historical_v1_status":"unresolved","stac_requests":0}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
