"""Offline comparison against a separately reviewed land boundary; no selection."""
import argparse
import collections
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from pyproj import Transformer, network
from pyproj.exceptions import ProjError
from shapely.geometry import Polygon, shape
from shapely.errors import GEOSException
from scripts.satmosaik_corner_qa import diagnose, ORDERS
from scripts.validate_satmosaik_metadata import validate, members, LIMIT

BOUNDARY_LIMIT = 64 * 1024 * 1024
CRS = ("EPSG:2400", "EPSG:3006")

def load_boundary(raw, expected_sha):
    if len(raw) > BOUNDARY_LIMIT or hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("boundary size or SHA256 mismatch")
    # Explicit local interchange contract: one geometry in EPSG:3006, not RFC7946.
    obj = json.loads(raw)
    if set(obj) != {"crs", "geometry"} or obj["crs"] != "EPSG:3006":
        raise ValueError("expected explicit EPSG:3006 boundary")
    geom = shape(obj["geometry"])
    if (geom.geom_type not in ("Polygon", "MultiPolygon") or geom.is_empty
            or not geom.is_valid or geom.has_z or not math.isfinite(geom.area)
            or geom.area <= 0):
        raise ValueError("invalid boundary")
    x1, y1, x2, y2 = geom.bounds
    if not (0 <= x1 < x2 <= 1500000 and 6000000 <= y1 < y2 <= 8000000):
        raise ValueError("boundary outside broad Swedish projected bounds")
    return geom

def compare(row, boundary, transformers):
    result = diagnose(row)
    if row.get("WKID") not in CRS:
        return {"status": "missing_wkid" if not row.get("WKID") else "unsupported_wkid", "candidates": {}}
    candidates = {}
    for order in ORDERS:
        key = "_".join(order)
        if result.get("orders", {}).get(key) != "valid":
            continue
        for axis in ("N_as_X", "E_as_X"):
            label = key + ":" + axis
            try:
                points = []
                for c in order:
                    n, e = (float(row[f"Scene_{c}_{a}"]) for a in ("N", "E"))
                    x, y = (n, e) if axis == "N_as_X" else (e, n)
                    points.append(transformers[row["WKID"]].transform(x, y, errcheck=True))
                if not all(math.isfinite(v) for p in points for v in p):
                    raise ValueError("nonfinite coordinate")
                poly = Polygon(points)
                if not poly.is_valid or not math.isfinite(poly.area) or poly.area <= 0:
                    raise ValueError("invalid transformed polygon")
                overlap = poly.intersection(boundary).area
                if not math.isfinite(overlap) or not 0 <= overlap <= poly.area * (1 + 1e-9):
                    raise ValueError("invalid overlap")
                candidates[label] = {"status": "evaluated", "overlap_fraction": min(1.0, overlap / poly.area)}
            except (ValueError, ProjError, GEOSException):
                candidates[label] = {"status": "candidate_failed"}
    return {"status": "evaluated" if candidates else "no_valid_order", "candidates": candidates}

def audit(raw, boundary_raw, expected_sha, source):
    if not source.strip():
        raise ValueError("boundary source required")
    report = validate(raw)
    boundary = load_boundary(boundary_raw, expected_sha)
    network.set_network_enabled(False)
    transformers = {c: Transformer.from_crs(c, "EPSG:3006", always_xy=True,
                    allow_ballpark=False, only_best=True) for c in CRS}
    years = {}
    for year, data in sorted(members(raw, "Satmosaik_2_0/Metadata/").items()):
        counts = collections.Counter()
        for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
            outcome = compare(row, boundary, transformers)
            counts["rows"] += 1
            counts[outcome["status"]] += 1
            for key, candidate in outcome["candidates"].items():
                status = candidate["status"]
                if status == "evaluated":
                    f = candidate["overlap_fraction"]
                    status = "zero_overlap" if f == 0 else "full_overlap" if f == 1 else "partial_overlap"
                counts[key + ":" + status] += 1
        years[str(year)] = dict(counts)
    return {"archive_sha256": report["sha256"], "boundary_sha256": expected_sha,
            "boundary_source_declared": source, "boundary_authority_verified": False,
            "area_method": "EPSG:3006 planar straight transformed corners",
            "years": years, "rows": report["rows"], "corner_order_verified": False,
            "axis_order_verified": False, "pixel_provenance_verified": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("boundary", type=Path)
    parser.add_argument("--boundary-sha256", required=True)
    parser.add_argument("--boundary-source", required=True)
    args = parser.parse_args()
    with args.archive.open("rb") as a, args.boundary.open("rb") as b:
        print(json.dumps(audit(a.read(LIMIT+1), b.read(BOUNDARY_LIMIT+1),
                               args.boundary_sha256, args.boundary_source), indent=2, allow_nan=False))
