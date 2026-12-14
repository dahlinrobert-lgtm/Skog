"""Offline diagnostic of all three distinct quadrilateral ring orders."""
import argparse
import collections
import csv
import io
import json
import math
from pathlib import Path
from shapely.geometry import Polygon
from shapely.validation import explain_validity
from scripts.validate_satmosaik_metadata import validate, members, LIMIT

ORDERS = (
    ("Ulc", "Urc", "Lrc", "Llc"),
    ("Ulc", "Urc", "Llc", "Lrc"),
    ("Ulc", "Llc", "Urc", "Lrc"),
)

def diagnose(row):
    points = {}
    for corner in ORDERS[0]:
        try:
            pair = tuple(float(row[f"Scene_{corner}_{axis}"]) for axis in ("N", "E"))
        except (KeyError, TypeError, ValueError):
            return {"input_status": "missing_or_invalid_coordinate"}
        if not all(math.isfinite(v) for v in pair):
            return {"input_status": "missing_or_invalid_coordinate"}
        points[corner] = pair
    if len(set(points.values())) != 4:
        return {"input_status": "repeated_corner"}
    outcomes = {}
    for order in ORDERS:
        polygon = Polygon([points[c] for c in order])
        if not math.isfinite(polygon.area):
            status = "invalid_area"
        elif not polygon.is_valid:
            status = explain_validity(polygon).split("[", 1)[0].strip()
        elif polygon.area <= 0:
            status = "zero_area"
        else:
            status = "valid"
        outcomes["_".join(order)] = status
    return {"input_status": "evaluated", "orders": outcomes}

def audit(raw):
    report = validate(raw)
    years = {}
    for year, data in sorted(members(raw, "Satmosaik_2_0/Metadata/").items()):
        counts = collections.Counter()
        for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
            result = diagnose(row)
            counts["rows"] += 1
            counts[result["input_status"]] += 1
            counts["missing_wkid" if not row["WKID"] else "declared_wkid"] += 1
            if "orders" in result:
                for order, status in result["orders"].items():
                    counts[order + ":" + status] += 1
                valid = sum(s == "valid" for s in result["orders"].values())
                counts[f"valid_order_count:{valid}"] += 1
        years[str(year)] = dict(counts)
    return {"archive_sha256": report["sha256"], "rows": report["rows"],
            "years": years, "corner_order_verified": False,
            "axis_order_verified": False, "pixel_provenance_verified": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        print(json.dumps(audit(stream.read(LIMIT+1)), indent=2, sort_keys=True))
