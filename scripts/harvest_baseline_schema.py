"""Offline structural census; not CRS attestation or geometry validation."""
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from scripts.harvest_archive_origin import strict_map, require

BASE = Path("data/national/snapshots/20261128T124344Z.json.gz")
CRS_KEYS = ("crs", "spatialReference")
GEO_TYPES = {"Point", "MultiPoint", "LineString", "MultiLineString", "Polygon", "MultiPolygon", "GeometryCollection"}
ESRI_KEYS = {"rings", "paths", "points", "x", "y", "curveRings", "curvePaths", "xmin", "ymin", "xmax", "ymax"}

def inspect(raw):
    require(raw.get("snapshot_format", "full") == "full")
    cuts = raw["cutting_notifications"]
    rows = strict_map(raw)
    require(cuts["status"] == "ok" and type(cuts["count"]) is int and cuts["count"] == len(rows) and bool(rows))
    formats, geometries, presence = Counter(), Counter(), Counter()
    for row in rows.values():
        g = row["geometry"]
        geo = row.get("type") == "Feature" and isinstance(row.get("properties"), dict)
        esri = "attributes" in row
        gd = g if isinstance(g, dict) else {}
        gt = gd.get("type")
        gc = isinstance(gt, str) and gt in GEO_TYPES and isinstance(gd.get("geometries" if gt == "GeometryCollection" else "coordinates"), list)
        ec = bool(ESRI_KEYS.intersection(gd))
        if (geo or gc) and (esri or ec):
            kind = "mixed"
        elif geo and (gc or g is None):
            kind = "geojson_shaped"
        elif isinstance(row.get("attributes"), dict) and (ec or g is None):
            kind = "esri_shaped"
        else:
            kind = "unknown"
        formats[kind] += 1
        geometries["null" if g is None else "mixed" if gc and ec else "geojson_shaped" if gc else "esri_shaped" if ec else "unknown"] += 1
        for scope, obj in (("feature", row), ("geometry", gd)):
            for key in CRS_KEYS:
                presence[scope + "_" + key] += int(key in obj)
    return {"record_count": len(rows), "feature_formats": dict(formats),
            "geometry_formats": dict(geometries), "crs_key_presence": dict(presence),
            "historical_crs_verified": False, "serving_approved": False}

def run(path, expected_count):
    payload = path.read_bytes()
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            require(k not in obj)
            obj[k] = v
        return obj
    def reject_constant(value):
        raise ValueError("nonfinite JSON")
    raw = json.loads(gzip.decompress(payload), object_pairs_hook=unique, parse_constant=reject_constant)
    result = inspect(raw)
    require(result["record_count"] == expected_count)
    result["compressed_sha256"] = hashlib.sha256(payload).hexdigest()
    return result

def main():
    try:
        report = run(BASE, 133468)
        with Path("baseline-schema-report.json").open("x") as f:
            json.dump(report, f, indent=2, sort_keys=True)
    except Exception:
        raise SystemExit("historical schema census failed closed") from None

if __name__ == "__main__":
    main()
