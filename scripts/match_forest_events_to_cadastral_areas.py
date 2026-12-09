"""Read-only spatial matching of forest-event polygons to cadastral area features.

Only conventional 2D fastighetsområde polygons with a non-empty
registerenhetsreferens are eligible for automatic candidate matching.
All source features remain separate and retain package/layer/FID provenance.
No geometry repair, union, deduplication, persistence or publication is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree

from scripts.audit_lantmateriet_fastighetsindelning_geometry import decode_gpkg_geometry
from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive

TARGET_LAYER = "registerenhetsomradesyta"
ELIGIBLE_OBJECT_TYPE = "fastighetsområde"
DEFAULT_MIN_INTERSECTION_M2 = 0.01


def semantic_exclusion(record: dict[str, Any]) -> str | None:
    """Return a conservative exclusion class; never infer legal ownership."""
    object_type = str(record.get("objekttyp") or "").strip().casefold()
    if object_type in {"outrett fastighetsområde", "outrett samfällighetsområde"} or record.get("is_outrett"):
        return "outrett"
    if object_type in {"fastighetsutrymme", "samfällighetsutrymme", "ägarlägenhet"}:
        return "3d"
    if object_type in {"fiskelott", "fiskesamfällighet"}:
        return "fishery"
    if object_type == "samfällighetsområde":
        return "shared_property"
    if not record.get("registerenhetsreferens"):
        return "missing_reference"
    if object_type != ELIGIBLE_OBJECT_TYPE:
        return "other_or_unclassified"
    return None


class ParcelReadError(RuntimeError):
    """Safe subphase marker for GeoPackage reads; never includes source values."""

    def __init__(self, stage: str, cause: Exception) -> None:
        super().__init__("GeoPackage feature read failed")
        self.stage = stage
        self.error_type = type(cause).__name__


class ParcelArchiveReadError(RuntimeError):
    """Safe subphase marker for ZIP validation and temporary extraction."""

    def __init__(self, stage: str, cause: Exception) -> None:
        super().__init__("GeoPackage archive read failed")
        self.stage = stage
        self.error_type = type(cause).__name__


def read_parcels_from_geopackage(
    gpkg_path: str | Path, package_code: str, archive_sha256: str
) -> list[dict[str, Any]]:
    """Read area features only, preserving every source representation."""
    path = Path(gpkg_path)
    try:
        connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except Exception as exc:
        raise ParcelReadError("open_read_only_connection", exc) from None
    connection.row_factory = sqlite3.Row
    try:
        try:
            outrett_rows = connection.execute(
                "SELECT omradesreferens FROM outrettomradesinformation "
                "WHERE omradesreferens IS NOT NULL"
            )
            outrett_ids = {str(row[0]) for row in outrett_rows}
        except Exception as exc:
            raise ParcelReadError("read_outrett_relation", exc) from None

        try:
            available_columns = {
                item[1] for item in connection.execute(
                    f'PRAGMA table_info("{TARGET_LAYER}")'
                )
            }
            source_attribute_fields = (
                "kommunkod", "kommunnamn", "trakt", "block", "enhet",
                "etikett", "omradesnummer", "samjelittera",
            )
            selected_attributes = [
                field for field in source_attribute_fields if field in available_columns
            ]
            select_fields = [
                "fid", "geom", "objektidentitet", "registerenhetsreferens", "objekttyp",
                *selected_attributes,
            ]
            rows = connection.execute(
                "SELECT " + ", ".join(f'"{field}"' for field in select_fields)
                + f' FROM "{TARGET_LAYER}" ORDER BY fid'
            )
        except Exception as exc:
            raise ParcelReadError("query_area_features", exc) from None

        records = []
        for row in rows:
            identity = row["objektidentitet"]
            try:
                geometry = decode_gpkg_geometry(row["geom"])
            except Exception as exc:
                raise ParcelReadError("decode_area_geometry", exc) from None
            record = {
                "geometry": geometry,
                "objektidentitet": identity,
                "registerenhetsreferens": row["registerenhetsreferens"],
                "objekttyp": row["objekttyp"],
                "source_attributes": {
                    field: row[field] for field in selected_attributes
                },
                "is_outrett": identity is not None and str(identity) in outrett_ids,
                "source": {
                    "package_municipality_code": str(package_code),
                    "archive_sha256": archive_sha256,
                    "layer": TARGET_LAYER,
                    "fid": row["fid"],
                },
            }
            try:
                record["exclusion_class"] = semantic_exclusion(record)
            except Exception as exc:
                raise ParcelReadError("classify_area_feature", exc) from None
            records.append(record)
        return records
    except ParcelReadError:
        raise
    except Exception as exc:
        raise ParcelReadError("iterate_area_features", exc) from None
    finally:
        active_exception = sys.exc_info()[0] is not None
        try:
            connection.close()
        except Exception as exc:
            # Do not let cleanup hide an earlier, more useful read-stage failure.
            if not active_exception:
                raise ParcelReadError("close_read_only_connection", exc) from None


def resolve_package_municipality_code(
    archive_path: str | Path,
    *,
    package_code: str | None = None,
) -> str:
    """Resolve the package municipality from its canonical name or trusted STAC context.

    Temporary download paths may be named by the downloader, for example 2580.zip.
    In that case the caller must pass the municipality code already validated
    against the bounded STAC download plan.
    """
    stem = Path(archive_path).stem
    prefix = "fastighetsindelning_kn"
    if stem.startswith(prefix):
        filename_code = stem[len(prefix):]
        if filename_code.isdigit() and len(filename_code) == 4:
            if package_code is not None and filename_code != package_code:
                raise ValueError("archive filename municipality does not match the supplied municipality code")
            return filename_code

        # Windows may append a duplicate-download suffix such as "(1)" to
        # an otherwise canonical filename. Accept that form only when the
        # caller also supplies the already validated four-digit package code.
        if (
            len(filename_code) > 5
            and filename_code[:4].isdigit()
            and filename_code[4] == "("
            and filename_code.endswith(")")
            and filename_code[5:-1].isdigit()
        ):
            filename_code_prefix = filename_code[:4]
            if package_code is None or package_code != filename_code_prefix:
                raise ValueError("archive filename municipality does not match the supplied municipality code")
            return package_code

        raise ValueError("canonical archive filename must contain a four-digit municipality code")
    if package_code is None or not package_code.isdigit() or len(package_code) != 4:
        raise ValueError("non-canonical temporary archive requires an explicit four-digit municipality code")
    return package_code


def read_parcels_from_archive(
    archive_path: str | Path,
    *,
    package_code: str | None = None,
) -> list[dict[str, Any]]:
    """Validate a municipal source ZIP before reading it into a temporary GPKG.

    Every archive operation has a safe stage marker. Exception messages, archive
    member names, paths, hashes and source identifiers are deliberately omitted.
    """
    archive = Path(archive_path)

    stage = "validate_archive"
    try:
        validate_archive(archive)
    except Exception as exc:
        raise ParcelArchiveReadError(stage, exc) from None

    stage = "calculate_archive_sha256"
    try:
        digest_builder = hashlib.sha256()
        with archive.open("rb") as source:
            while chunk := source.read(1024 * 1024):
                digest_builder.update(chunk)
        digest = digest_builder.hexdigest().upper()
    except Exception as exc:
        raise ParcelArchiveReadError(stage, exc) from None

    stage = "resolve_package_municipality_code"
    try:
        resolved_code = resolve_package_municipality_code(
            archive, package_code=package_code
        )
    except Exception as exc:
        raise ParcelArchiveReadError(stage, exc) from None

    stage = "open_zip_archive"
    try:
        zipped = zipfile.ZipFile(archive)
    except Exception as exc:
        raise ParcelArchiveReadError(stage, exc) from None

    try:
        stage = "inspect_archive_members"
        try:
            members = [
                item for item in zipped.infolist()
                if not item.is_dir() and item.filename.lower().endswith(".gpkg")
            ]
        except Exception as exc:
            raise ParcelArchiveReadError(stage, exc) from None
        if len(members) != 1:
            raise ParcelArchiveReadError(
                "select_geopackage_member",
                ValueError("expected exactly one GeoPackage member"),
            )

        stage = "create_temporary_directory"
        try:
            temp_context = tempfile.TemporaryDirectory(
                prefix="skog-cadastral-match-"
            )
            temp_path = temp_context.__enter__()
        except Exception as exc:
            raise ParcelArchiveReadError(stage, exc) from None

        try:
            gpkg = Path(temp_path) / "delivery.gpkg"
            stage = "extract_geopackage_member"
            try:
                with zipped.open(members[0]) as source, gpkg.open("wb") as target:
                    while chunk := source.read(1024 * 1024):
                        target.write(chunk)
            except Exception as exc:
                raise ParcelArchiveReadError(stage, exc) from None

            stage = "read_geopackage_features"
            return read_parcels_from_geopackage(gpkg, resolved_code, digest)
        finally:
            stage = "cleanup_temporary_directory"
            active_exception = sys.exc_info()[0] is not None
            try:
                temp_context.cleanup()
            except Exception as exc:
                if not active_exception:
                    raise ParcelArchiveReadError(stage, exc) from None
    finally:
        active_exception = sys.exc_info()[0] is not None
        try:
            zipped.close()
        except Exception as exc:
            if not active_exception:
                raise ParcelArchiveReadError("close_zip_archive", exc) from None


def _project_event_geometry(geometry, transformer):
    if geometry is None or geometry.is_empty:
        raise ValueError("event geometry is null or empty")
    if geometry.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError(f"event geometry must be Polygon or MultiPolygon, got {geometry.geom_type}")
    if not geometry.is_valid:
        raise ValueError("event geometry is invalid; automatic repair is prohibited")
    projected = transform(transformer.transform, geometry)
    if projected.is_empty or not projected.is_valid or projected.area <= 0:
        raise ValueError("projected event geometry is empty, invalid or has zero area")
    return projected


def calculate_property_area_distribution(
    event_geometry,
    intersections_by_reference: dict[str, list[Any]],
) -> dict[str, Any]:
    """Measure unique event area intersecting each reference without changing sources.

    Each property's intersection pieces are unioned only in-memory for measurement.
    Different property unions are deliberately not forced to be mutually exclusive:
    overlapping cadastral source polygons can therefore produce shares summing above
    100 percent, which is reported explicitly rather than normalized away.
    """
    event_area = float(event_geometry.area)
    if event_area <= 0:
        raise ValueError("event geometry must have positive area")
    property_geometries = {
        reference: unary_union(geometries)
        for reference, geometries in intersections_by_reference.items()
        if geometries
    }
    property_rows = []
    for reference, geometry in sorted(property_geometries.items()):
        area = float(geometry.area)
        property_rows.append({
            "registerenhetsreferens": reference,
            "unique_intersection_area_m2": round(area, 3),
            "event_area_share_pct": round(area / event_area * 100, 3),
        })
    all_candidate_union = (
        unary_union(list(property_geometries.values()))
        if property_geometries else None
    )
    covered_area = float(all_candidate_union.area) if all_candidate_union is not None else 0.0
    sum_property_area = sum(float(g.area) for g in property_geometries.values())
    overlap_excess = max(0.0, sum_property_area - covered_area)
    outside_area = max(0.0, event_area - covered_area)
    return {
        "method": "in_memory_union_of_intersections_per_register_reference",
        "event_area_m2": round(event_area, 3),
        "property_shares": property_rows,
        "eligible_candidate_union_area_m2": round(covered_area, 3),
        "eligible_candidate_union_share_pct": round(covered_area / event_area * 100, 3),
        "outside_eligible_candidate_union_area_m2": round(outside_area, 3),
        "outside_eligible_candidate_union_share_pct": round(outside_area / event_area * 100, 3),
        "cross_reference_overlap_excess_area_m2": round(overlap_excess, 3),
        "property_shares_may_sum_above_100_pct": overlap_excess > 0.0005,
        "is_probability_or_legal_allocation": False,
    }


def match_event_features(
    events: list[dict[str, Any]],
    parcel_records: list[dict[str, Any]],
    *,
    event_crs: str = "EPSG:4326",
    min_intersection_area_m2: float = DEFAULT_MIN_INTERSECTION_M2,
) -> dict[str, Any]:
    """Intersect event polygons with source parcel polygons; both remain unchanged."""
    if min_intersection_area_m2 < 0:
        raise ValueError("min_intersection_area_m2 must be non-negative")
    transformer = Transformer.from_crs(event_crs, "EPSG:3006", always_xy=True)
    event_geometries = [
        _project_event_geometry(shape(event["geometry"]), transformer)
        for event in events
    ]
    parcel_geometries = []
    valid_records = []
    for record in parcel_records:
        geometry = record.get("geometry")
        if geometry is None or geometry.is_empty:
            raise ValueError("parcel source geometry is null or empty")
        if geometry.geom_type != "Polygon":
            raise ValueError(f"parcel area source must be Polygon, got {geometry.geom_type}")
        if not geometry.is_valid:
            raise ValueError("parcel source geometry is invalid; automatic repair is prohibited")
        parcel_geometries.append(geometry)
        valid_records.append(record)

    tree = STRtree(parcel_geometries) if parcel_geometries else None
    results = []
    for event, event_geometry in zip(events, event_geometries):
        candidate_indices = (
            tree.query(event_geometry, predicate="intersects").tolist()
            if tree is not None else []
        )
        matches = []
        intersections_by_reference: dict[str, list[Any]] = {}
        excluded = Counter()
        boundary_touch_count = 0
        subthreshold_overlap_count = 0
        for index in candidate_indices:
            parcel = valid_records[int(index)]
            parcel_geometry = parcel["geometry"]
            intersection_area = float(event_geometry.intersection(parcel_geometry).area)
            if intersection_area <= min_intersection_area_m2:
                if intersection_area > 0:
                    subthreshold_overlap_count += 1
                else:
                    boundary_touch_count += 1
                continue
            exclusion = parcel.get("exclusion_class")
            if exclusion is None:
                exclusion = semantic_exclusion(parcel)
            if exclusion:
                excluded[exclusion] += 1
                continue
            event_area = float(event_geometry.area)
            parcel_area = float(parcel_geometry.area)
            reference = str(parcel["registerenhetsreferens"])
            intersections_by_reference.setdefault(reference, []).append(
                event_geometry.intersection(parcel_geometry)
            )
            matches.append({
                "registerenhetsreferens": reference,
                "intersection_area_m2": round(intersection_area, 3),
                "event_overlap_pct": round(intersection_area / event_area * 100, 3),
                "parcel_overlap_pct": round(intersection_area / parcel_area * 100, 3),
                "source": parcel["source"],
                "objektidentitet": parcel.get("objektidentitet"),
                "objekttyp": parcel.get("objekttyp"),
                "source_attributes": dict(parcel.get("source_attributes") or {}),
            })

        unique_references = sorted({item["registerenhetsreferens"] for item in matches})
        if len(unique_references) == 1:
            status = "matched"
        elif len(unique_references) > 1:
            status = "multiple_matches_review"
        elif subthreshold_overlap_count:
            status = "subthreshold_overlap_only"
        elif boundary_touch_count:
            status = "boundary_touch_only"
        else:
            status = "unmatched"
        properties = event.get("properties") or {}
        sorted_matches = sorted(matches, key=lambda item: (
            item["registerenhetsreferens"], item["source"]["package_municipality_code"],
            item["source"]["fid"]
        ))
        property_candidates = []
        for reference in unique_references:
            feature_matches = [
                item for item in sorted_matches
                if item["registerenhetsreferens"] == reference
            ]
            property_candidates.append({
                "registerenhetsreferens": reference,
                "area_feature_count": len(feature_matches),
                "area_features": [
                    {
                        "source": item["source"],
                        "objektidentitet": item["objektidentitet"],
                        "objekttyp": item["objekttyp"],
                        "source_attributes": item.get("source_attributes") or {},
                        "intersection_area_m2": item["intersection_area_m2"],
                        "event_overlap_pct": item["event_overlap_pct"],
                        "parcel_overlap_pct": item["parcel_overlap_pct"],
                    }
                    for item in feature_matches
                ],
            })
        results.append({
            "event_id": str(event.get("id") or properties.get("Beteckn") or ""),
            "status": status,
            "unique_property_reference_count": len(unique_references),
            "property_candidates": property_candidates,
            "area_distribution": calculate_property_area_distribution(
                event_geometry, intersections_by_reference
            ),
            "matches": sorted_matches,
            "excluded_semantic_intersections": dict(sorted(excluded.items())),
            "boundary_touch_count": boundary_touch_count,
            "subthreshold_overlap_count": subthreshold_overlap_count,
            "interpretation": (
                "One cadastral reference has positive-area overlap; candidate match only."
                if status == "matched" else
                "Several cadastral references have positive-area overlap; retain all candidates for review."
                if status == "multiple_matches_review" else
                "Only boundary contact or sub-threshold overlap was found."
                if status == "boundary_touch_only" else
                "Positive-area overlap exists but is at or below the configured analysis threshold."
                if status == "subthreshold_overlap_only" else
                "No eligible positive-area cadastral overlap was found."
            ),
        })

    counts = Counter(item["status"] for item in results)
    return {
        "status": "complete",
        "read_only": True,
        "source_geometry_modified": False,
        "repair_union_simplification_or_deduplication_performed": False,
        "event_crs": event_crs,
        "analysis_crs": "EPSG:3006",
        "parcel_layer": TARGET_LAYER,
        "eligible_object_type": ELIGIBLE_OBJECT_TYPE,
        "min_intersection_area_m2": min_intersection_area_m2,
        "threshold_is_analysis_parameter_not_official_tolerance": True,
        "event_count": len(results),
        "parcel_feature_count": len(parcel_records),
        "status_counts": dict(sorted(counts.items())),
        "results": results,
        "limitations": [
            "A spatial intersection is a candidate relationship, not proof of legal ownership or executed harvesting.",
            "Only conventional fastighetsområde polygons with a non-empty registerenhetsreferens are eligible.",
            "Samfälligheter, 3D, fishery, outrett, missing-reference and unclassified features are not assigned automatically.",
            "Multiple property references are retained and flagged for review; no winner is selected.",
            "Source polygons remain unchanged; in-memory unions of event intersections are used only to measure unique area per register reference.",
            "Different register references may overlap; property area shares can sum above 100 percent and are not normalized.",
            "The area threshold is a configurable analysis parameter, not an official cadastral tolerance.",
            "Input event GeoJSON is interpreted in its declared CRS; RFC 7946 GeoJSON normally uses EPSG:4326."
        ],
    }


def load_event_geojson(path: str | Path) -> list[dict[str, Any]]:
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document.get("type") == "FeatureCollection":
        return document.get("features") or []
    if document.get("type") == "Feature":
        return [document]
    raise ValueError("event input must be a GeoJSON Feature or FeatureCollection")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Validated Lantmäteriet municipal ZIP package")
    parser.add_argument("events", help="Forest-event GeoJSON Feature or FeatureCollection")
    parser.add_argument("--event-crs", default="EPSG:4326")
    parser.add_argument("--min-intersection-area-m2", type=float, default=DEFAULT_MIN_INTERSECTION_M2)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        parcels = read_parcels_from_archive(args.archive)
        report = match_event_features(
            load_event_geojson(args.events), parcels,
            event_crs=args.event_crs,
            min_intersection_area_m2=args.min_intersection_area_m2,
        )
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
