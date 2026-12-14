"""Diagnostic only: compare explicit axis hypotheses, never select one."""
import argparse
import collections
import csv
import io
import json
import math
from pathlib import Path
from pyproj import Transformer, network
from shapely.geometry import Polygon, box
from scripts.satmosaik_geographic_qa import classify, CORNERS
from scripts.validate_satmosaik_metadata import validate, members, LIMIT

REGION = box(8, 53, 30, 72)

def diagnose(row, transformers):
    flags = classify(row)
    if flags:
        return {"structural_flags": flags}
    result = {}
    for hypothesis in ("N_as_X", "E_as_X"):
        try:
            points = []
            for corner in CORNERS:
                n, e = (float(row[f"Scene_{corner}_{a}"]) for a in ("N", "E"))
                x, y = (n,e) if hypothesis == "N_as_X" else (e,n)
                lon, lat = transformers[row["WKID"]].transform(x,y,errcheck=True)
                if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
                    raise ValueError("invalid transformed coordinate")
                points.append((lon,lat))
            polygon = Polygon(points)
            if not polygon.is_valid or polygon.area <= 0 or polygon.bounds[2]-polygon.bounds[0] > 180:
                result[hypothesis] = "invalid_transformed_polygon"
            elif REGION.covers(polygon):
                result[hypothesis] = "inside_region"
            elif REGION.intersects(polygon):
                result[hypothesis] = "intersects_region"
            else:
                result[hypothesis] = "outside_region"
        except Exception as exc:
            from pyproj.exceptions import ProjError
            if not isinstance(exc, (ProjError, ValueError)):
                raise
            result[hypothesis] = "transformation_failed"
    return result

def audit(raw):
    report = validate(raw)
    network.set_network_enabled(False)
    transformers = {crs: Transformer.from_crs(crs, "EPSG:4326", always_xy=True, allow_ballpark=False) for crs in ("EPSG:2400","EPSG:3006")}
    years = {}
    for year, data in sorted(members(raw,"Satmosaik_2_0/Metadata/").items()):
        counts = collections.Counter()
        for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
            outcome = diagnose(row, transformers)
            if "structural_flags" in outcome:
                counts["structural_excluded"] += 1
                counts.update("flag:"+f for f in outcome["structural_flags"])
            else:
                counts.update(k+":"+v for k,v in outcome.items())
            counts["rows"] += 1
        years[str(year)] = dict(counts)
    return {"archive_sha256":report["sha256"],"rows":report["rows"],"years":years,
            "region_bounds":[8,53,30,72],"region_is_sweden_boundary":False,
            "axis_order_verified":False,"pixel_provenance_verified":False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        print(json.dumps(audit(stream.read(LIMIT+1)),indent=2,sort_keys=True))
