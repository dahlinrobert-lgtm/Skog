"""Read-only geometric and semantic QA for Lantmäteriet 2026.12 GeoPackages.

This complements (and does not replace) the stdlib-only archive/schema validator.
It never repairs, unions, simplifies, deduplicates, imports or publishes source data.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from typing import Any

from shapely import area, equals, from_wkb, intersection
from shapely.strtree import STRtree
from shapely.validation import explain_validity

from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive

_ENVELOPE_DOUBLES = {0: 0, 1: 4, 2: 6, 3: 6, 4: 8}
_FISHERY_TYPES = {"fiskelott", "fiskesamfällighet"}
_3D_TYPES = {"fastighetsutrymme", "samfällighetsutrymme", "ägarlägenhet"}


def decode_gpkg_geometry(blob: bytes):
    """Decode a GeoPackage geometry blob to Shapely without modifying it."""
    if not isinstance(blob, (bytes, bytearray, memoryview)):
        raise ValueError("geometry blob is not binary")
    raw = bytes(blob)
    if len(raw) < 8 or raw[:2] != b"GP":
        raise ValueError("invalid GeoPackage geometry header")
    if raw[2] != 0:
        raise ValueError(f"unsupported GeoPackage geometry version: {raw[2]}")
    flags = raw[3]
    envelope_code = (flags >> 1) & 0x07
    if envelope_code not in _ENVELOPE_DOUBLES:
        raise ValueError(f"unsupported GeoPackage envelope indicator: {envelope_code}")
    header_length = 8 + 8 * _ENVELOPE_DOUBLES[envelope_code]
    if len(raw) <= header_length:
        raise ValueError("GeoPackage geometry has no WKB payload")
    if flags & 0x10:
        raise ValueError("GeoPackage geometry is marked empty")
    geometry = from_wkb(raw[header_length:])
    if geometry is None or geometry.is_empty:
        raise ValueError("decoded geometry is null or empty")
    return geometry


def classify_polygon_pair(type_a: str | None, type_b: str | None,
                          is_outrett_a: bool = False,
                          is_outrett_b: bool = False) -> str:
    """Diagnostic grouping only; not a legal or data-quality verdict."""
    values = {str(value).strip().casefold() for value in (type_a, type_b) if value}
    if is_outrett_a or is_outrett_b:
        return "outrett_involved"
    if values & _3D_TYPES:
        return "3d_involved"
    if values & _FISHERY_TYPES:
        return "fishery_involved"
    if values and values <= {"fastighetsområde", "samfällighetsområde"}:
        return "conventional_2d_only"
    return "other_or_unclassified"


def _read_geometries(connection: sqlite3.Connection, layer: str):
    rows = connection.execute(
        f'SELECT fid, geom, objektidentitet, objekttyp FROM "{layer}" ORDER BY fid'
    )
    records = []
    for row in rows:
        try:
            geometry = decode_gpkg_geometry(row["geom"])
        except Exception as exc:
            raise ValueError(f"{layer} fid={row['fid']}: geometry decode failed: {exc}") from exc
        records.append({
            "fid": row["fid"],
            "objektidentitet": row["objektidentitet"],
            "objekttyp": row["objekttyp"],
            "geometry": geometry,
        })
    return records


def _overlap_audit(records, layer: str, outrett_ids: set[str] | None = None):
    outrett_ids = outrett_ids or set()
    geometries = np.asarray([item["geometry"] for item in records], dtype=object)
    if not len(geometries):
        return {
            "candidate_pairs": 0,
            "positive_area_pairs": 0,
            "equal_geometry_pairs": 0,
            "by_semantic_group": {},
            "sample_pairs": [],
        }

    tree = STRtree(geometries)
    # Shapely 2 performs the exact predicate in GEOS and returns only intersecting pairs.
    pair_indices = tree.query(geometries, predicate="intersects")
    left, right = pair_indices
    unique_pairs = left < right
    left, right = left[unique_pairs], right[unique_pairs]
    if not len(left):
        return {
            "candidate_pairs": 0,
            "positive_area_pairs": 0,
            "equal_geometry_pairs": 0,
            "by_semantic_group": {},
            "sample_pairs": [],
            "sample_pairs_limit": 100,
            "area_threshold_m2": 0.01,
            "threshold_is_analysis_parameter_not_official_tolerance": True,
        }

    intersection_areas = area(intersection(geometries[left], geometries[right]))
    equal_flags = equals(geometries[left], geometries[right])
    positive_indices = np.flatnonzero(intersection_areas > 0.01)
    counts = Counter()
    samples = []

    for pair_index in positive_indices:
        i, j = int(left[pair_index]), int(right[pair_index])
        item, other = records[i], records[j]
        group = classify_polygon_pair(
            item["objekttyp"], other["objekttyp"],
            str(item["objektidentitet"]) in outrett_ids,
            str(other["objektidentitet"]) in outrett_ids,
        )
        counts[group] += 1
        if len(samples) < 100:
            samples.append({
                "layer": layer,
                "fid_pair": [item["fid"], other["fid"]],
                "identity_pair": [item["objektidentitet"], other["objektidentitet"]],
                "object_type_pair": [item["objekttyp"], other["objekttyp"]],
                "semantic_group": group,
                "intersection_area_m2": round(float(intersection_areas[pair_index]), 6),
                "equal_geometry": bool(equal_flags[pair_index]),
            })

    return {
        "candidate_pairs": int(len(left)),
        "positive_area_pairs": int(len(positive_indices)),
        "equal_geometry_pairs": int(np.count_nonzero(equal_flags)),
        "by_semantic_group": dict(sorted(counts.items())),
        "sample_pairs_limit": 100,
        "sample_pairs": samples,
        "area_threshold_m2": 0.01,
        "threshold_is_analysis_parameter_not_official_tolerance": True,
    }

def audit_geopackage(gpkg_path: str | Path) -> dict[str, Any]:
    """Audit spatial content in an already structurally validated GeoPackage."""
    path = Path(gpkg_path)
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        relation_rows = connection.execute("""
            SELECT o.omradesreferens, p.objektidentitet
            FROM outrettomradesinformation o
            LEFT JOIN registerenhetsomradesyta p
              ON p.objektidentitet = o.omradesreferens
        """).fetchall()
        refs = [row["omradesreferens"] for row in relation_rows]
        identities = [row["objektidentitet"] for row in relation_rows]
        polygon_identity_values = [
            str(row[0]) for row in connection.execute(
                "SELECT objektidentitet FROM registerenhetsomradesyta"
            ) if row[0] is not None
        ]
        outrett_ids = {str(value) for value in refs if value is not None}
        relation = {
            "row_count": len(refs),
            "null_omradesreferens": sum(value is None for value in refs),
            "duplicate_omradesreferens": len(refs) - len(set(value for value in refs if value is not None)),
            "orphan_omradesreferens": sum(value is None for value in identities),
            "duplicate_polygon_objektidentitet": len(polygon_identity_values) - len(set(polygon_identity_values)),
        }

        layer_summary = {}
        decoded = {}
        for layer, expected_type in (
            ("granspunkt", "Point"),
            ("registerenhetsomradesgrans", "LineString"),
            ("registerenhetsomradeslinje", "LineString"),
            ("registerenhetsomradespunkt", "Point"),
            ("registerenhetsomradesyta", "Polygon"),
            ("traktyta", "MultiPolygon"),
        ):
            records = _read_geometries(connection, layer)
            decoded[layer] = records
            invalid = []
            non_simple = []
            type_mismatch = []
            for item in records:
                geom = item["geometry"]
                if not geom.is_valid:
                    invalid.append({"fid": item["fid"], "reason": explain_validity(geom)})
                if expected_type == "LineString" and not geom.is_simple:
                    non_simple.append(item["fid"])
                if geom.geom_type != expected_type:
                    type_mismatch.append({"fid": item["fid"], "actual": geom.geom_type})
            layer_summary[layer] = {
                "feature_count": len(records),
                "null_or_empty_geometry": 0,
                "decode_errors": 0,
                "invalid_geometry_count": len(invalid),
                "invalid_geometry_samples": invalid[:100],
                "geometry_type_mismatch_count": len(type_mismatch),
                "geometry_type_mismatch_samples": type_mismatch[:100],
                "non_simple_line_count": len(non_simple),
                "non_simple_line_fids": non_simple[:100],
            }

        overlap = {
            "registerenhetsomradesyta": _overlap_audit(
                decoded["registerenhetsomradesyta"], "registerenhetsomradesyta", outrett_ids
            ),
            "traktyta": _overlap_audit(decoded["traktyta"], "traktyta"),
        }
        return {
            "status": "complete",
            "source_geopackage": path.name,
            "geometry_audit_read_only": True,
            "source_geometry_modified": False,
            "repair_union_simplification_or_deduplication_performed": False,
            "outrett_semantic_relation": relation,
            "layers": layer_summary,
            "polygon_overlaps": overlap,
            "interpretation": (
                "Overlaps are diagnostic only. Fisheries and 3D representations are "
                "reported separately; 2D planimetric intersection cannot establish "
                "a 3D conflict. No overlap is automatically labelled an error."
            ),
        }
    finally:
        connection.close()


def audit_archive(archive_path: str | Path) -> dict[str, Any]:
    """Run the existing structural validator, then read-only geometry QA."""
    structural = validate_archive(archive_path)
    archive = Path(archive_path)
    with zipfile.ZipFile(archive) as zipped:
        member = next(item for item in zipped.infolist()
                      if not item.is_dir() and item.filename.lower().endswith(".gpkg"))
        with tempfile.TemporaryDirectory(prefix="skog-lm-geometry-qa-") as tmp:
            gpkg = Path(tmp) / "delivery.gpkg"
            with zipped.open(member) as source, gpkg.open("wb") as target:
                while chunk := source.read(1024 * 1024):
                    target.write(chunk)
            geometry = audit_geopackage(gpkg)
    return {
        "archive": archive.name,
        "structural_validation": structural,
        "geometry_qa": geometry,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Municipal Lantmäteriet ZIP package")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    try:
        report = audit_archive(args.archive)
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
