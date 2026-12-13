"""Read-only aggregate metadata inspection of the historical full baseline."""
import json
from pathlib import Path
from scripts.monitor_national import read_gzip_json
from scripts.harvest_archive_origin import strict_map, require

def inspect(raw):
    require(raw.get("snapshot_format","full") == "full")
    cuts = raw["cutting_notifications"]
    count = len(strict_map(raw))
    require(cuts["count"] == count and cuts["status"] == "ok")
    d = cuts["diagnostics"]
    require(isinstance(d, dict))
    # Only known scalar fields; never emit arbitrary diagnostic strings or IDs.
    allowed = ("id_count","feature_count","inventory_checks","inventory_stable",
        "complete_scan","duplicate_feature_ids","unexpected_feature_ids",
        "missing_after_retry","missing_id_retry_count","batch_count")
    scalars = {k:d[k] for k in allowed if k in d and type(d[k]) in (int,bool)}
    return {"record_count":count,"diagnostic_scalars":scalars,
        "top_level_crs_present":"crs" in raw,
        "collection_crs_present":"crs" in cuts,
        "collection_spatial_reference_present":"spatialReference" in cuts,
        "historical_crs_verified":False,"serving_approved":False}

def main():
    try:
        raw = read_gzip_json(Path("data/national/snapshots/20261128T124344Z.json.gz"))
        result = inspect(raw)
        with Path("baseline-metadata-report.json").open("x") as f:
            json.dump(result,f,indent=2)
    except Exception:
        raise SystemExit("historical baseline metadata inspection failed closed") from None

if __name__ == "__main__":
    main()
