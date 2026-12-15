"""Optional offline cross-layer administrative coverage QA on reviewed GeoPackage.

This does not determine terrestrial shoreline, source authority or commercial
reuse rights. It emits aggregate area comparisons only, never raw geometry.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
import sqlite3
from pathlib import Path

from shapely import unary_union
from shapely.errors import GEOSException

from scripts.lantmateriet_rike_geometry_census import _identifier
from scripts.lantmateriet_rike_topology_qa import (
    REVIEWED_COUNTS, MAX_FEATURES, _geometry_from_gpkg,
)

MAX_UNION_COMPONENTS = 2_000
# Mismatch tolerance is a diagnostic threshold, not a generalized topology guarantee.
AREA_TOLERANCE_M2 = 1.0


@contextmanager
def _stage(name):
    try:
        yield
    except (GEOSException, ValueError, OverflowError, sqlite3.Error):
        raise CoverageComputationError(name) from None


def _read_layer(db: sqlite3.Connection, table: str, column: str, expected_n: int):
    name, geom_col = _identifier(table), _identifier(column)
    n = db.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    if n != expected_n:
        raise ValueError("Reviewed feature count changed")
    result = []
    for (blob,) in db.execute(f"SELECT {geom_col} FROM {name}"):
        geom = _geometry_from_gpkg(blob)
        if (geom.geom_type != "MultiPolygon" or geom.is_empty or geom.has_z
                or not geom.is_valid or not math.isfinite(geom.area)
                or geom.area <= 0):
            raise ValueError("Geometry invalid before cross-layer union")
        result.append(geom)
    return result


def _direct_pairwise_overlap_verdict(geometries):
    """Bounded pairwise GEOS intersection diagnosis, not a coverage proof.

    All inputs have already passed reviewed shape/count/topology gates. This
    extra O(n²) check runs only *after* a negative aggregate has failed. It
    never exports geometry, coordinates, feature IDs or numeric areas.
    """
    if len(geometries) > MAX_UNION_COMPONENTS:
        return "incomplete"
    total = 0.0
    try:
        for i, left in enumerate(geometries):
            for right in geometries[i + 1:]:
                # Bounding boxes can avoid costly exact overlay for disjoint
                # geometries, but cannot establish no overlap on their own.
                a, b = left.bounds, right.bounds
                if (a[2] <= b[0] or b[2] <= a[0]
                        or a[3] <= b[1] or b[3] <= a[1]):
                    continue
                area = left.intersection(right).area
                if not math.isfinite(area) or area < 0:
                    return "incomplete"
                total += area
                if total >= AREA_TOLERANCE_M2:
                    return "positive_at_least_1_m2"
    except (GEOSException, ValueError, OverflowError, TypeError):
        return "incomplete"
    if total > 0:
        return "positive_under_1_m2"
    return "no_positive_area"


def _cross_layer_difference_verdict(unions, *, tolerance=AREA_TOLERANCE_M2):
    """Bounded, aggregate-only Rike comparison after failed negative guard.

    Exactly three previously validated union geometries are expected. Every
    direction is measured before a pass-like diagnostic is returned.
    No coordinates or per-feature information leave the function.
    """
    if set(unions) != {"kommun", "lan", "rike"}:
        return "incomplete"
    try:
        rike = unions["rike"]
        for name in ("kommun", "lan", "rike"):
            layer = unions[name]
            for left, right in ((rike, layer), (layer, rike)):
                value = left.difference(right).area
                if not math.isfinite(value) or value < 0:
                    return "incomplete"
                if value > tolerance:
                    return "difference_over_1_m2"
    except (GEOSException, ValueError, OverflowError, TypeError):
        return "incomplete"
    return "all_within_1_m2"


def audit_coverage(path: str | Path, *, expected_counts: dict | None = None) -> dict:
    """Compare exact union coverage of municipal/county layers to Rike.

    Within-layer overlaps are measured by sum(area) minus union(area);
    union symmetric differences expose missing and excess geometry.
    No coordinates or objects are returned. The bounding 1m2 threshold
    is NOT the project's cadastral cutoff or proof of land-only status.
    """
    expected = REVIEWED_COUNTS if expected_counts is None else expected_counts
    if (not isinstance(expected, dict) or set(expected) != set(REVIEWED_COUNTS)
            or any(type(n) is not int or n < 0 for n in expected.values())
            or sum(expected.values()) > MAX_FEATURES):
        raise ValueError("Unreviewed expected feature counts")
    file = Path(path)
    if not file.is_file() or file.is_symlink():
        raise ValueError("GeoPackage must be regular local file")
    with sqlite3.connect(file.as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        rows = db.execute(
            "SELECT table_name,column_name,geometry_type_name,srs_id "
            "FROM gpkg_geometry_columns ORDER BY table_name"
        ).fetchall()
        if len(rows) != 3 or {r[0] for r in rows} != set(REVIEWED_COUNTS):
            raise ValueError("Unreviewed layer declaration")
        all_layers = {}
        for table, column, kind, crs in rows:
            if kind != "MULTIPOLYGON" or type(crs) is not int or crs != 3006:
                raise ValueError("Unexpected geometry declaration")
            all_layers[table] = _read_layer(db, table, column, expected[table])
    if sum(map(len, all_layers.values())) > MAX_UNION_COMPONENTS:
        raise ValueError("Union workload exceeds configured bound")
    try:
        # Never combine layers to make a presumed land-only mask.
        unions, sums = {}, {}
        for name, geoms in all_layers.items():
            with _stage(f"{name}_union"):
                unions[name] = unary_union(geoms)
            with _stage(f"{name}_sum_area"):
                sums[name] = sum(g.area for g in geoms)
            with _stage(f"{name}_union_validity"):
                if unions[name].is_empty or not unions[name].is_valid:
                    raise ValueError("Invalid union geometry")
        rike = unions["rike"]
        layer_reports = []
        all_match = True
        for name in ("kommun", "lan", "rike"):
            union = unions[name]
            with _stage(f"{name}_union_area"):
                union_area = union.area
                overlap_area = sums[name] - union_area
            with _stage(f"{name}_uncovered"):
                uncovered = rike.difference(union).area
            with _stage(f"{name}_excess"):
                excess = union.difference(rike).area
            # Aggregate-only difference from area summation can be slightly
            # negative because GEOS union and per-feature areas round
            # differently at national scale. Never turn a *material* negative
            # or a nonfinite value into a zero-overlap claim.
            with _stage(f"{name}_metrics_nonfinite"):
                if not all(math.isfinite(x) for x in
                           (sums[name], union_area, overlap_area, uncovered, excess)):
                    raise ValueError("Nonfinite union metric")
            with _stage(f"{name}_metrics_negative_geometry"):
                if any(x < 0 for x in (union_area, uncovered, excess)):
                    raise ValueError("Negative geometric area")
            # Fail closed as before, but permit one fixed coarse magnitude
            # class for diagnosis, not a raw national-area measurement.
            # Do not publish geometry, coordinates or source identifiers.
            # Keep the original signed arithmetic difference for diagnosis.
            # This flag makes any use of direct geometric evidence explicit.
            negative_sum_verified_geometrically = False
            if overlap_area < -1e-4:
                magnitude = -overlap_area
                if magnitude < 1.0:
                    band = "under_1_m2"
                elif magnitude < 100.0:
                    band = "1_to_100_m2"
                elif magnitude < 10_000.0:
                    band = "100_to_10000_m2"
                else:
                    band = "at_least_10000_m2"
                # Re-sum the original scalar GEOS areas in compensated order.
                # This is diagnostic only: the original failure must still
                # stop processing irrespective of the independent result.
                with _stage(f"{name}_sum_area"):
                    compensated = math.fsum(g.area for g in all_layers[name])
                    corrected_difference = compensated - union_area
                if not math.isfinite(corrected_difference):
                    verdict = "nonfinite"
                elif corrected_difference < -1e-4:
                    verdict = "still_negative"
                else:
                    verdict = "nonnegative"
                direct_verdict = _direct_pairwise_overlap_verdict(all_layers[name])
                cross_verdict = _cross_layer_difference_verdict(unions)
                # The arithmetic sum-minus-union is not a geometric overlap
                # measurement. A narrowly qualified negative roundoff case
                # may proceed only with a complete direct geometric check.
                # Never relax the -0.0001 m2 guard for material negatives,
                # positive pairwise intersections, or incomplete overlays.
                if not (
                    magnitude < AREA_TOLERANCE_M2
                    and direct_verdict == "no_positive_area"
                    and cross_verdict == "all_within_1_m2"
                ):
                    raise CoverageComputationError(
                        f"{name}_metrics_negative_aggregate",
                        aggregate_magnitude_band=band,
                        independent_sum_verdict=verdict,
                        direct_overlap_verdict=direct_verdict,
                        cross_layer_difference_verdict=cross_verdict,
                    ) from None
                # Keep the original negative scalar intact; geometric zero
                # is a separate observation, not arithmetic normalization.
                negative_sum_verified_geometrically = True
            within = (0.0 if negative_sum_verified_geometrically
                      else max(0.0, overlap_area))
            missing = max(0.0, uncovered)
            outside = max(0.0, excess)
            matches = max(within, missing, outside) <= AREA_TOLERANCE_M2
            all_match = all_match and matches
            layer_reports.append({
                "table_name": name,
                "feature_count": len(all_layers[name]),
                "sum_area_km2": round(sums[name] / 1e6, 6),
                "union_area_km2": round(union_area / 1e6, 6),
                "within_layer_overlap_m2": round(within, 3),
                "negative_sum_verified_geometrically": negative_sum_verified_geometrically,
                "uncovered_vs_rike_m2": round(missing, 3),
                "outside_rike_m2": round(outside, 3),
                "coverage_tolerance_m2": AREA_TOLERANCE_M2,
                "within_tolerance": matches,
            })
    except (GEOSException, OverflowError) as exc:
        raise ValueError("Union overlay failed") from exc
    return {
        "status": "complete_coverage_qa" if all_match else "requires_review",
        "layers": layer_reports,
        "cross_layer_coverage_checked": True,
        "administrative_semantics_verified": False,
        "land_boundary_verified": False,
        "water_exclusion_verified": False,
        "source_authenticity_verified": False,
        "coordinates_or_feature_ids_exposed": False,
        "geometry_repaired": False,
        "azure_writes": 0,
        "customer_publication": False,
    }
