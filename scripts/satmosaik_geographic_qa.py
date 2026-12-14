"""Offline scene corner QA; never infer CRS or axis order."""
import argparse
import collections
import csv
import io
import json
import math
from pathlib import Path
from scripts.validate_satmosaik_metadata import validate, members, LIMIT

CORNERS = ("Ulc", "Urc", "Lrc", "Llc")

def classify(row):
    flags = []
    values = []
    for corner in CORNERS:
        for axis in ("N", "E"):
            value = row.get(f"Scene_{corner}_{axis}", "")
            if not value:
                flags.append("missing_coordinate")
                continue
            try:
                number = float(value)
                if not math.isfinite(number):
                    raise ValueError()
                values.append(number)
            except (ValueError, TypeError):
                flags.append("invalid_coordinate")
    crs = row.get("WKID", "")
    if not crs:
        flags.append("missing_wkid")
    elif crs not in ("EPSG:2400", "EPSG:3006"):
        flags.append("unsupported_wkid")
    if len(values) == 8:
        points = list(zip(values[::2], values[1::2]))
        if len(set(points)) != 4:
            flags.append("repeated_corner")
        # Axis-order independent signed planar area magnitude.
        x0, y0 = points[0]
        shifted = [(x-x0, y-y0) for x,y in points]
        area = abs(sum(x*v-y*u for (x,y),(u,v) in zip(shifted, shifted[1:]+shifted[:1]))) / 2
        if not math.isfinite(area):
            flags.append("invalid_area")
        elif area == 0:
            flags.append("zero_signed_area")
        def cross(a,b,c):
            return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        def intersects(a,b,c,d):
            def on(p,q,r):
                return min(p[0],q[0]) <= r[0] <= max(p[0],q[0]) and min(p[1],q[1]) <= r[1] <= max(p[1],q[1])
            s,t,u,v = cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
            return ((s>0>t or t>0>s) and (u>0>v or v>0>u)) or any((s==0 and on(a,b,c),t==0 and on(a,b,d),u==0 and on(c,d,a),v==0 and on(c,d,b)))
        if intersects(points[0],points[1],points[2],points[3]) or intersects(points[1],points[2],points[3],points[0]):
            flags.append("nonadjacent_edge_intersection")
    return sorted(set(flags))

def audit(raw):
    report = validate(raw)
    years = {}
    for year, data in sorted(members(raw, "Satmosaik_2_0/Metadata/").items()):
        counts = collections.Counter()
        for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
            flags = classify(row)
            counts.update(flags or ["no_structural_flag"])
        years[str(year)] = dict(counts)
    return {"archive_sha256": report["sha256"], "rows": report["rows"], "years": years,
            "axis_order_verified": False, "geographic_location_verified": False,
            "pixel_provenance_verified": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        print(json.dumps(audit(stream.read(LIMIT+1)), indent=2, sort_keys=True))
