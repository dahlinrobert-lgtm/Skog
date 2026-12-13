"""Offline archive storage provenance, not source CRS attestation."""
import json
from collections import Counter
from pathlib import Path
from scripts.monitor_national import feature_id, apply_delta, canonical_hash, read_gzip_json
from scripts.restore_national_archive import restore_state

def require(condition):
    if not condition:
        raise ValueError("archive origin integrity mismatch")

def strict_map(state):
    rows = state["cutting_notifications"]["features"]
    require(isinstance(rows, list))
    result = {}
    for row in rows:
        key = feature_id(row)
        require(bool(key) and key not in result and "geometry" in row)
        result[key] = row
    return result

def inventory(load, head):
    chain, seen = [], set()
    name = head
    while True:
        require(isinstance(name, str) and Path(name).name == name and name.endswith(".json.gz") and name not in seen)
        seen.add(name)
        raw = load(name)
        require(isinstance(raw, dict))
        chain.append(name)
        if raw.get("snapshot_format") != "feature-delta-v1":
            require(raw.get("snapshot_format", "full") == "full")
            state = raw
            break
        name = raw["base_snapshot"]
    origins = {k: (name, name) for k in strict_map(state)}
    for name in reversed(chain[:-1]):
        raw = load(name)
        d = raw["feature_delta"]
        groups = [d[k] for k in ("added", "updated", "removed", "geometry_unchanged")]
        require(all(isinstance(g, list) and all(isinstance(k,str) for k in g) and len(g)==len(set(g)) for g in groups))
        a,u,r,g = map(set, groups)
        old = set(origins)
        require(not (a & old or u & r or a & u or a & r) and u | r <= old and g <= u)
        require(set(d["features"]) == a | u and d["feature_count_before"] == len(old))
        for k in a | u:
            item = d["features"][k]
            require(feature_id(item) == k and ("geometry" in item) == (k not in g))
        for k in r:
            del origins[k]
        for k in a | u:
            origins[k] = (name, origins[k][1] if k in g else name)
        state = apply_delta(state, raw)
        require(set(strict_map(state)) == set(origins) and d["feature_count_after"] == len(origins))
    return state, {"chain": list(reversed(chain)), "record_count":len(origins),
        "feature_payload_origin_counts":dict(sorted(Counter(v[0] for v in origins.values()).items())),
        "geometry_payload_origin_counts":dict(sorted(Counter(v[1] for v in origins.values()).items()))}

def main():
    root = Path("data/national")
    try:
        restored, report = restore_state(root)
        require(report["source_snapshot_id"] == "20261202T180727Z" and report["record_count"] == 133809)
        state, result = inventory(lambda name: read_gzip_json(root/"snapshots"/name), "20261202T180727Z.json.gz")
        digest = canonical_hash(state)
        require(digest == report["canonical_sha256"] == "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325")
        require(strict_map(state) == strict_map(restored))
        result.update(canonical_sha256=digest, historical_crs_verified=False, serving_approved=False, source_removal_inference_allowed=False)
        with Path("archive-origin-report.json").open("x") as f:
            json.dump(result,f,indent=2)
    except Exception:
        raise SystemExit("archive origin census failed closed") from None

if __name__ == "__main__":
    main()
