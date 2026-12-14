"""Private offline metadata diagnostics; no automatic geometry selection."""
import argparse
import collections
import csv
import io
import json
import math
from pathlib import Path
from shapely.geometry import Polygon
from scripts.satmosaik_corner_qa import diagnose, ORDERS
from scripts.validate_satmosaik_metadata import validate, members, LIMIT

REFERENCE = "_".join(ORDERS[1])

def detail(year, row):
    result = diagnose(row)
    orders = result.get("orders", {})
    valid = [key for key, status in orders.items() if status == "valid"]
    reasons = []
    if REFERENCE not in valid:
        reasons.append("reference_order_not_valid")
    if len(valid) != 1:
        reasons.append("nonunique_valid_order")
    if not reasons:
        return None
    areas = {}
    for order in ORDERS:
        key = "_".join(order)
        if key in valid:
            area = Polygon([tuple(float(row[f"Scene_{c}_{a}"]) for a in ("N","E")) for c in order]).area
            areas[key] = area if math.isfinite(area) else None
    return {"year": year, "mosaic_index": int(row["Mosaic_index"]),
            "mission": row["Mission"], "instrument": row["Instrument"],
            "wkid": row["WKID"], "reasons": reasons, "diagnostic": result,
            "coordinates": {f"Scene_{c}_{a}": row[f"Scene_{c}_{a}"] for c in ORDERS[0] for a in ("N","E")},
            "valid_order_area_native_units_squared": areas}

def audit(raw):
    report = validate(raw)
    details = []
    counts = collections.Counter()
    for year, data in sorted(members(raw, "Satmosaik_2_0/Metadata/").items()):
        for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
            item = detail(year, row)
            if item is not None:
                details.append(item)
                counts[str(year)] += 1
    return {"archive_sha256": report["sha256"], "rows": report["rows"],
            "reference_hypothesis": REFERENCE, "anomaly_rows": len(details),
            "anomaly_rows_by_year": dict(counts), "details": details,
            "corner_order_verified": False, "axis_order_verified": False,
            "pixel_provenance_verified": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        print(json.dumps(audit(stream.read(LIMIT+1)), indent=2, allow_nan=False))
