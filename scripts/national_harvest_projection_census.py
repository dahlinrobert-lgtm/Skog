"""Aggregate-only experimental projection census, never serving approval."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from shapely.geometry import shape
from shapely.validation import explain_validity
from pyproj import Geod
try:
    from .harvest_projection_study import project_polygon, VERSION
except ImportError:
    from harvest_projection_study import project_polygon, VERSION

EXPECTED = "b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2"

def study(features):
    ids = set()
    counts = Counter()
    reasons = Counter()
    geod = Geod(ellps="WGS84")
    area_ratios = []
    from shapely.geometry.polygon import orient
    for f in features:
        props = f.get("properties") or {}
        ident = f.get("id") or props.get("OBJECTID") or props.get("Beteckn")
        if ident in (None, "") or str(ident) in ids:
            raise ValueError("missing or duplicate source identity")
        ids.add(str(ident))
        raw = f.get("geometry")
        try:
            geom = shape(raw)
            if not geom.is_valid:
                reason = explain_validity(geom).split("[", 1)[0].strip()
                reasons[reason if reason in ("Self-intersection", "Ring Self-intersection", "Hole lies outside shell", "Nested shells", "Too few points in geometry component", "Disconnected interior") else "other"] += 1
                counts["invalid_source"] += 1
                continue
            projected = project_polygon(raw, source_crs="EPSG:4326")
            parts = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
            area = sum(abs(geod.geometry_area_perimeter(orient(p, sign=1))[0]) for p in parts)
            if area <= 0:
                raise ValueError("nonpositive reference area")
            area_ratios.append(projected.area / area)
            counts["projected"] += 1
        except Exception:
            counts["other_rejected"] += 1
    return {"record_count": len(features), "unique_source_id_count": len(ids),
            "counts": dict(counts), "invalid_reason_counts": dict(reasons),
            "projected_to_geodesic_area_ratio_min": min(area_ratios, default=None),
            "projected_to_geodesic_area_ratio_max": max(area_ratios, default=None),
            "projection_version": VERSION, "source_crs_assumption": "EPSG:4326",
            "historical_crs_verified": False, "serving_approved": False,
            "raw_geometries_in_report": False, "raw_feature_values_in_report": False}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.input.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise SystemExit("snapshot hash mismatch")
    features = json.loads(raw)["cutting_notifications"]["features"]
    if len(features) != 133809:
        raise SystemExit("snapshot count mismatch")
    report = study(features)
    if hashlib.sha256(args.input.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit("source changed")
    report["source_sha256"] = EXPECTED
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)

if __name__ == "__main__":
    main()
