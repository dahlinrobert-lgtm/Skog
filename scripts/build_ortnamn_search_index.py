#!/usr/bin/env python3
"""Build a municipality-partitioned Ortnamn search index from an unchanged GeoPackage."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd


REQUIRED_COLUMNS = {"ortnamn", "kommunkod", "detaljtyp"}
ATTRIBUTION = "Källa: Ortnamn Nedladdning, vektor, ©Lantmäteriet. Bearbetad information. CC BY 4.0."


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_crosswalk(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"municipality_code", "municipality_name"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Crosswalk requires municipality_code and municipality_name columns")
        for row in reader:
            code = str(row["municipality_code"] or "").strip()
            name = str(row["municipality_name"] or "").strip()
            if len(code) != 4 or not code.isdigit() or not name:
                raise ValueError(f"Invalid municipality crosswalk row: {row!r}")
            if code in result and result[code] != name:
                raise ValueError(f"Conflicting municipality names for code {code}")
            result[code] = name
    if not result:
        raise ValueError("Municipality crosswalk is empty")
    return result


def build_index(frame: gpd.GeoDataFrame, crosswalk: dict[str, str], output_dir: Path,
                source_sha256: str, crosswalk_sha256: str,
                source_item_updated: str | None = None) -> dict:
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise ValueError(f"Missing Ortnamn source fields: {sorted(missing)}")
    if frame.crs is None or frame.crs.to_epsg() != 3006:
        raise ValueError(f"Expected source CRS EPSG:3006, got {frame.crs}")
    if frame.geometry.isna().any() or frame.geometry.is_empty.any():
        raise ValueError("Source contains null or empty geometries")
    if not frame.geometry.geom_type.eq("Point").all():
        raise ValueError("Ortnamn source layer must contain Point geometries")
    if not frame.geometry.is_valid.all():
        raise ValueError("Source contains invalid geometries")

    source_codes = set(frame["kommunkod"].astype(str))
    invalid_codes = sorted(code for code in source_codes if len(code) != 4 or not code.isdigit())
    if invalid_codes:
        raise ValueError(f"Invalid four-digit municipality codes: {invalid_codes[:10]}")
    if source_codes != set(crosswalk):
        missing_names = sorted(source_codes - set(crosswalk))
        unused_codes = sorted(set(crosswalk) - source_codes)
        raise ValueError(
            "Municipality crosswalk must match source codes exactly; "
            f"missing_names={missing_names[:10]}, unused_codes={unused_codes[:10]}"
        )
    if frame["ortnamn"].isna().any() or frame["ortnamn"].astype(str).str.strip().eq("").any():
        raise ValueError("Source contains missing place names")

    transformed = frame.to_crs("EPSG:4326").copy()
    output_dir.mkdir(parents=True, exist_ok=True)
    places_dir = output_dir / "places"
    places_dir.mkdir(parents=True, exist_ok=True)
    municipalities = []

    for code, group in transformed.groupby("kommunkod", sort=True):
        records = []
        for row in group.itertuples():
            longitude = float(row.geometry.x)
            latitude = float(row.geometry.y)
            if not (math.isfinite(longitude) and math.isfinite(latitude)):
                raise ValueError(f"Non-finite WGS84 coordinate for municipality {code}")
            if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
                raise ValueError(f"Out-of-range WGS84 coordinate for municipality {code}")
            records.append({
                "municipalityCode": str(code),
                "municipalityName": crosswalk[str(code)],
                "name": str(row.ortnamn).strip(),
                "detailType": str(row.detaljtyp or "").strip(),
                "longitude": round(longitude, 6),
                "latitude": round(latitude, 6),
            })
        records.sort(key=lambda item: (
            item["name"].casefold(), item["detailType"], item["latitude"], item["longitude"]
        ))
        payload = json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        target = places_dir / f"{code}.json.gz"
        with target.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as zipped:
                zipped.write(payload)
        municipalities.append({
            "code": code,
            "name": crosswalk[code],
            "featureCount": len(records),
            "file": f"places/{code}.json.gz",
            "compressedBytes": target.stat().st_size,
            "sha256": sha256_file(target),
        })

    manifest = {
        "schemaVersion": 1,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "source": {
            "product": "Lantmäteriet Ortnamn Nedladdning, vektor",
            "collection": "ortnamn",
            "item": "ortnamn_se",
            "sourceSha256": source_sha256,
            "sourceItemUpdated": source_item_updated,
            "sourceCrs": "EPSG:3006",
            "outputCrs": "EPSG:4326",
            "coordinateSemantics": "cartographic_label_position",
            "attribution": ATTRIBUTION,
        },
        "municipalityCrosswalk": {
            "source": "SCB – Län och kommuner i kodnummerordning 2026",
            "licence": "CC0",
            "sha256": crosswalk_sha256,
            "url": "https://www.scb.se/hitta-statistik/regional-statistik-och-kartor/regionala-indelningar/lan-och-kommuner/lan-och-kommuner-i-kodnummerordning/",
        },
        "municipalityCount": len(municipalities),
        "featureCount": sum(item["featureCount"] for item in municipalities),
        "municipalities": municipalities,
        "limitations": [
            "Ortnamn coordinates represent cartographic label placement, not locality centres or boundaries.",
            "detailType values are preserved as source codes and are not semantically interpreted.",
            "No source lopnummer or source row index is used as a persistent identifier.",
        ],
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpkg", required=True, type=Path)
    parser.add_argument("--crosswalk-csv", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--layer", default="ortnamn")
    parser.add_argument("--source-item-updated")
    args = parser.parse_args()
    if not args.gpkg.is_file():
        parser.error(f"GeoPackage not found: {args.gpkg}")
    if not args.crosswalk_csv.is_file():
        parser.error(f"Municipality crosswalk not found: {args.crosswalk_csv}")
    crosswalk = read_crosswalk(args.crosswalk_csv)
    frame = gpd.read_file(args.gpkg, layer=args.layer)
    manifest = build_index(
        frame, crosswalk, args.output_dir, sha256_file(args.gpkg),
        sha256_file(args.crosswalk_csv), args.source_item_updated
    )
    print(json.dumps({
        "status": "completed_read_only",
        "municipality_count": manifest["municipalityCount"],
        "feature_count": manifest["featureCount"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
