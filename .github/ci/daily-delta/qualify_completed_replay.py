"""Strict, bounded replay of one pinned real completed-harvest checkpoint and two no-op deltas."""
from pathlib import Path
import argparse
import gzip
import hashlib
import io
from datetime import datetime, timezone
import importlib.util
import json

REF = "501b7e115bed2cefdc765f8a4518ee6a11a6114e"
READER_SHA = "84598586c2ed04faeb4d75b8462f63afdb23d054"
SCOPE = "35078c26165a03b506f0cd0c7c32ed8dca9beab6ddc10413447d01b47a17bbca"
PINS = (
    ("completed_20261024T220425Z.geojson.gz", 6217018, "38f425bdb7b05c20480bbe9a3db9fa1d027f7303"),
    ("completed_20261024T222145Z.geojson.gz", 476, "3d81277d8a98c580288b6c6a49da684918baae0a"),
    ("completed_20261024T222906Z.geojson.gz", 476, "5b5bf2adb6e17a35a2b37fb4072eeddf2f0ab2c1"),
)
COUNT = 1631
MAX_EXPANDED = 128 * 1024 * 1024
FMT = "completed-feature-delta-v1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()


def read_pinned(path, size, sha):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == size, "unexpected blob size/type")
    data = path.read_bytes()
    require(blob_sha(data) == sha, "unexpected blob identity")
    with gzip.GzipFile(fileobj=io.BytesIO(data), mode="rb") as stream:
        raw = stream.read(MAX_EXPANDED + 1)
    require(len(raw) <= MAX_EXPANDED, "expanded size limit")
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, "duplicate JSON key")
            result[k] = v
        return result
    def invalid(_):
        raise ValueError("nonfinite JSON value")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def independent_map(collection, count):
    require(collection.get("type") == "FeatureCollection", "invalid collection type")
    features = collection.get("features")
    require(isinstance(features, list) and len(features) == count, "unexpected full count")
    result = {}
    for feature in features:
        require(isinstance(feature, dict) and feature.get("type") == "Feature", "invalid feature")
        props = feature.get("properties") or {}
        key = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
        require(isinstance(key, (str, int)) and not isinstance(key, bool) and str(key), "missing feature identity")
        key = str(key)
        require(key not in result, "duplicate feature identity")
        result[key] = json.dumps(feature, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return result


def verify(directory, reader, pins=PINS, scope=SCOPE, count=COUNT):
    expected_names = [p[0] for p in pins]
    require(set(p.name for p in directory.iterdir()) == set(expected_names), "unexpected archive cohort")
    raw = [read_pinned(directory / name, size, sha) for name, size, sha in pins]
    base = raw[0]
    require(base.get("snapshot_format") != FMT and "base_snapshot" not in base, "not a full checkpoint")
    reference = independent_map(base, count)
    for i, delta in enumerate(raw[1:], 1):
        require(delta.get("type") == "FeatureCollection" and delta.get("snapshot_format") == FMT, "unexpected delta format")
        require(delta.get("base_snapshot") == expected_names[i-1], "unexpected base link")
        require(delta.get("feature_count") == count and "features" not in delta, "unexpected delta count/shape")
        d = delta.get("feature_delta")
        expected = {"added": [], "updated": [], "removed": [], "geometry_unchanged": [],
                    "features": {}, "feature_hashes": {}, "feature_count_before": count, "feature_count_after": count}
        require(d == expected, "not an exact no-change delta")
    require(isinstance(base.get("query_scope"), dict), "missing scope metadata")
    for item in raw:
        require(item.get("query_scope_sha256") == scope, "unexpected scope")
        require(item.get("query_scope") == base.get("query_scope"), "scope metadata mismatch")
    stamps = [item["checked_at"] for item in raw]
    times = [datetime.fromisoformat(x.replace("Z", "+00:00")) for x in stamps]
    require(all(t.utcoffset() is not None for t in times), "missing timestamp timezone")
    require(times == sorted(set(times)), "nonmonotonic timestamps")
    for t, name in zip(times, expected_names):
        require(name == "completed_" + t.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".geojson.gz", "timestamp/name mismatch")
    rows = reader.read_completed_archives(directory)
    require([name for name, _ in rows] == expected_names, "production reader omitted or reordered observation")
    for i, (_, collection) in enumerate(rows):
        require(independent_map(collection, count) == reference, "full feature-map mismatch")
        require(collection.get("checked_at") == stamps[i] and collection.get("query_scope_sha256") == scope, "metadata mismatch")
    latest = reader.read_latest_completed_archive(directory)
    require(latest is not None and latest[0] == expected_names[-1], "latest reader fell back")
    require(independent_map(latest[1], count) == reference, "latest map mismatch")
    require(latest[1].get("checked_at") == stamps[-1] and latest[1].get("query_scope_sha256") == scope, "latest metadata mismatch")
    return {"observations": len(rows), "features_per_observation": count,
            "no_change_deltas": len(rows)-1, "full_feature_map_parity": True,
            "latest_reader_parity": True, "source_completeness_claim": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--reader", type=Path, required=True)
    args = parser.parse_args()
    require(args.reader.is_file() and not args.reader.is_symlink(), "invalid reader path")
    require(blob_sha(args.reader.read_bytes()) == READER_SHA, "unexpected production reader blob")
    spec = importlib.util.spec_from_file_location("pinned_completed_reader", args.reader)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    result = verify(args.archive_dir, reader)
    print(json.dumps({"status": "PASS", "archive_ref": REF, "reader_blob": READER_SHA, **result}, sort_keys=True))


if __name__ == "__main__":
    main()
