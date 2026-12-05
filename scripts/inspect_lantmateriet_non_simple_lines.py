"""Read-only feature-level audit of the 12 known non-simple Lantmäteriet lines."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import shapely
from shapely.geometry import LineString

from scripts.audit_lantmateriet_fastighetsindelning_geometry import decode_gpkg_geometry
from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive

TARGETS: dict[str, tuple[tuple[str, int, str], ...]] = {
    "0480": (("registerenhetsomradeslinje", 36000182, "samfällighetsområde"),),
    "0680": (("registerenhetsomradesgrans", 62170758, "fiskeområdesgräns"),),
    "0840": (("registerenhetsomradeslinje", 79000008, "samfällighetsområde"),),
    "1280": (("registerenhetsomradesgrans", 116023822, "gräns för utrymme"),),
    "1480": (
        ("registerenhetsomradesgrans", 164183504, "fiskeområdesgräns"),
        ("registerenhetsomradesgrans", 164186294, "gräns för utrymme"),
    ),
    "1780": (("registerenhetsomradeslinje", 193001436, "samfällighetsområde"),),
    "2080": (("registerenhetsomradeslinje", 230000240, "samfällighetsområde"),),
    "2082": (("registerenhetsomradeslinje", 232000381, "samfällighetsområde"),),
    "2309": (("registerenhetsomradesgrans", 255011882, "fiskeområdesgräns"),),
    "2580": (("registerenhetsomradeslinje", 285000148, "samfällighetsområde"),),
    "2582": (("registerenhetsomradeslinje", 287000104, "samfällighetsområde"),),
}


def _intersection_points(geometry) -> set[tuple[float, float]]:
    """Extract unique XY points; overlapping line segments contribute endpoints."""
    if geometry.is_empty:
        return set()
    kind = geometry.geom_type
    if kind == "Point":
        return {tuple(round(float(v), 8) for v in geometry.coords[0][:2])}
    if kind == "MultiPoint":
        return {
            tuple(round(float(v), 8) for v in item.coords[0][:2])
            for item in geometry.geoms
        }
    if kind in {"LineString", "LinearRing"}:
        coordinates = list(geometry.coords)
        return {
            tuple(round(float(v), 8) for v in coordinates[0][:2]),
            tuple(round(float(v), 8) for v in coordinates[-1][:2]),
        }
    if kind in {"MultiLineString", "GeometryCollection"}:
        result: set[tuple[float, float]] = set()
        for item in geometry.geoms:
            result.update(_intersection_points(item))
        return result
    return set()


def find_self_contact_points(line) -> dict[str, Any]:
    """Count unique non-adjacent segment contacts without modifying the line.

    Consecutive segments are expected to share a vertex and are excluded. For
    closed lines, the first and final segments are also adjacent and excluded.
    """
    if line.geom_type != "LineString":
        raise ValueError(f"expected LineString, got {line.geom_type}")
    coordinates = list(line.coords)
    segments = [
        LineString([coordinates[i], coordinates[i + 1]])
        for i in range(len(coordinates) - 1)
    ]
    contacts: set[tuple[float, float]] = set()
    intersecting_pairs = 0
    for i, segment in enumerate(segments):
        for j in range(i + 1, len(segments)):
            if j == i + 1:
                continue
            if line.is_closed and i == 0 and j == len(segments) - 1:
                continue
            points = _intersection_points(segment.intersection(segments[j]))
            if points:
                intersecting_pairs += 1
                contacts.update(points)
    return {
        "segment_count": len(segments),
        "intersecting_non_adjacent_segment_pairs": intersecting_pairs,
        "unique_self_contact_point_count": len(contacts),
        "unique_self_contact_points_xy": [[x, y] for x, y in sorted(contacts)],
    }


def _load_manifest(path: Path) -> dict[str, dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=";")
        required = {"KommunKod", "ExpectedBytes", "SHA256"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"manifest missing columns: {sorted(required)}")
        return {
            str(row["KommunKod"]).strip(): row
            for row in reader
            if row.get("KommunKod")
        }


def _verify_archive(path: Path, manifest_row: dict[str, str]) -> str:
    actual_size = path.stat().st_size
    expected_size = int(manifest_row["ExpectedBytes"])
    if actual_size != expected_size:
        raise ValueError(
            f"{path.name}: size mismatch, expected {expected_size}, got {actual_size}"
        )
    digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
    if digest != manifest_row["SHA256"].strip().upper():
        raise ValueError(f"{path.name}: SHA-256 mismatch")
    return digest


def inspect_feature(
    connection: sqlite3.Connection,
    municipality_code: str,
    layer: str,
    fid: int,
    expected_object_type: str,
) -> dict[str, Any]:
    row = connection.execute(
        f'SELECT fid, geom, objektidentitet, objekttyp FROM "{layer}" WHERE fid = ?',
        (fid,),
    ).fetchone()
    if row is None:
        raise ValueError(f"KN{municipality_code}/{layer}/FID {fid}: feature not found")
    geometry = decode_gpkg_geometry(row["geom"])
    if geometry.geom_type != "LineString":
        raise ValueError(
            f"KN{municipality_code}/{layer}/FID {fid}: expected LineString, "
            f"got {geometry.geom_type}"
        )
    if row["objekttyp"] != expected_object_type:
        raise ValueError(
            f"KN{municipality_code}/{layer}/FID {fid}: expected object type "
            f"{expected_object_type!r}, got {row['objekttyp']!r}"
        )
    return {
        "municipality_code": municipality_code,
        "layer": layer,
        "fid": fid,
        "objektidentitet": row["objektidentitet"],
        "objekttyp": row["objekttyp"],
        "coordinate_count": len(geometry.coords),
        "is_valid": bool(geometry.is_valid),
        "is_simple": bool(geometry.is_simple),
        "is_closed": bool(geometry.is_closed),
        **find_self_contact_points(geometry),
    }


def inspect_archive(
    archive_path: Path,
    municipality_code: str,
    manifest_row: dict[str, str],
) -> dict[str, Any]:
    digest = _verify_archive(archive_path, manifest_row)
    structural = validate_archive(archive_path)
    if structural.get("status") != "complete":
        raise ValueError(
            f"KN{municipality_code}: structural validation not complete: "
            f"{structural.get('status')}"
        )
    with zipfile.ZipFile(archive_path) as zipped:
        gpkg_members = [
            item for item in zipped.infolist()
            if not item.is_dir() and item.filename.lower().endswith(".gpkg")
        ]
        if len(gpkg_members) != 1:
            raise ValueError(
                f"KN{municipality_code}: expected exactly one GeoPackage, "
                f"found {len(gpkg_members)}"
            )
        with tempfile.TemporaryDirectory(prefix="skog-lm-feature-audit-") as temp_dir:
            gpkg_path = Path(temp_dir) / "source.gpkg"
            with zipped.open(gpkg_members[0]) as source, gpkg_path.open("wb") as target:
                while chunk := source.read(1024 * 1024):
                    target.write(chunk)
            connection = sqlite3.connect(f"file:{gpkg_path}?mode=ro", uri=True)
            connection.row_factory = sqlite3.Row
            try:
                features = [
                    inspect_feature(connection, municipality_code, layer, fid, object_type)
                    for layer, fid, object_type in TARGETS[municipality_code]
                ]
            finally:
                connection.close()
    return {
        "municipality_code": municipality_code,
        "archive": archive_path.name,
        "archive_bytes": archive_path.stat().st_size,
        "archive_sha256": digest,
        "structural_status": structural.get("status"),
        "features": features,
    }


def run_audit(input_dir: Path, manifest_path: Path) -> dict[str, Any]:
    manifest = _load_manifest(manifest_path)
    packages = []
    errors = []
    for code in TARGETS:
        archive = input_dir / f"fastighetsindelning_kn{code}.zip"
        try:
            if code not in manifest:
                raise ValueError(f"KN{code}: missing manifest row")
            if not archive.is_file():
                raise FileNotFoundError(f"missing archive: {archive}")
            packages.append(inspect_archive(archive, code, manifest[code]))
        except Exception as exc:
            errors.append({"municipality_code": code, "error": str(exc)})
    features = [feature for package in packages for feature in package["features"]]
    expected_features = sum(len(items) for items in TARGETS.values())
    status = (
        "complete"
        if not errors
        and len(packages) == len(TARGETS)
        and len(features) == expected_features
        else "failed"
    )
    return {
        "status": status,
        "read_only": True,
        "source_geometry_modified": False,
        "repair_union_simplification_or_deduplication_performed": False,
        "runtime": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "shapely": shapely.__version__,
        },
        "expected_package_count": len(TARGETS),
        "completed_package_count": len(packages),
        "expected_feature_count": expected_features,
        "completed_feature_count": len(features),
        "packages": packages,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_audit(args.input_dir, args.manifest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": report["status"],
        "runtime": report["runtime"],
        "completed_packages": report["completed_package_count"],
        "completed_features": report["completed_feature_count"],
        "errors": report["errors"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
