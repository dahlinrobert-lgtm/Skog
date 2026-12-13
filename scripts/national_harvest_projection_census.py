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
    from .harvest_quarantine_contract import validate_partition, REASONS
    from .harvest_projection_study import project_polygon, VERSION, ProjectionRejected
except ImportError:
    from harvest_quarantine_contract import validate_partition, REASONS
    from harvest_projection_study import project_polygon, VERSION, ProjectionRejected

EXPECTED = "b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2"

def study(features, *, private_dispositions=None):
    ids = set()
    projected_ids = []
    quarantined = []
    counts = Counter()
    reasons = Counter()
    other_reasons = Counter()
    postcheck_reasons = Counter()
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
        phase = "source_geometry_error"
        try:
            geom = shape(raw)
            if not geom.is_valid:
                reason = explain_validity(geom).split("[", 1)[0].strip()
                reasons[reason if reason in ("Self-intersection", "Ring Self-intersection", "Hole lies outside shell", "Nested shells", "Too few points in geometry component", "Disconnected interior") else "other"] += 1
                quarantined.append((str(ident), "invalid_source"))
                counts["invalid_source"] += 1
                continue
            phase = "unexpected_projection_error"
            projected = project_polygon(raw, source_crs="EPSG:4326")
            phase = "reference_area_error"
            parts = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
            area = sum(abs(geod.geometry_area_perimeter(orient(p, sign=1))[0]) for p in parts)
            if area <= 0:
                raise ProjectionRejected("nonpositive_reference_area")
            area_ratios.append(projected.area / area)
            projected_ids.append(str(ident))
            counts["projected"] += 1
        except ProjectionRejected as exc:
            code = str(exc)
            quarantined.append((str(ident), code if code in REASONS else phase))
            if code in {"projected_empty", "projected_invalid_topology",
                        "projected_nonfinite_bounds", "projected_nonpositive_area"}:
                postcheck_reasons[code] += 1
                code = "invalid_projected_geometry"
            allowed = {"source_crs", "geometry_type_dimension", "geographic_envelope",
                       "invalid_source", "invalid_projected_geometry", "transformation_error",
                       "nonpositive_reference_area"}
            other_reasons[code if code in allowed else phase] += 1
            counts["other_rejected"] += 1
        except Exception:
            quarantined.append((str(ident), phase))
            other_reasons[phase] += 1
            counts["other_rejected"] += 1
    if sum(counts.values()) != len(features) or sum(other_reasons.values()) != counts["other_rejected"]:
        raise ValueError("diagnostic accounting mismatch")
    if sum(postcheck_reasons.values()) != other_reasons.get("invalid_projected_geometry", 0):
        raise ValueError("postcheck accounting mismatch")
    partition = validate_partition(ids, projected_ids, quarantined)
    if partition["projected_count"] != counts["projected"] or partition["quarantine_count"] != counts["invalid_source"] + counts["other_rejected"]:
        raise ValueError("partition accounting mismatch")
    if private_dispositions is not None:
        if private_dispositions:
            raise ValueError("private disposition output must be empty")
        private_dispositions.extend(sorted(
            [(i, "projected", None) for i in projected_ids] +
            [(i, "quarantined", reason) for i, reason in quarantined]))
    if not counts["other_rejected"]:
        del counts["other_rejected"]
    return {"identity_partition": partition, "record_count": len(features), "unique_source_id_count": len(ids),
            "counts": dict(counts), "invalid_reason_counts": dict(reasons),
            "other_rejection_reason_counts": dict(other_reasons),
            "diagnostic_version": "projection-rejections/v2",
            "projected_rejection_subtype_counts": dict(postcheck_reasons),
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
