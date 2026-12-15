"""Offline ZIP/GeoPackage metadata inspection for Lantmäteriet Rike.

No network, no geometry interpretation or customer publication.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
import stat
import sys
import tempfile
import zipfile
from pathlib import Path

MAX_ZIP_BYTES = 16 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
MAX_MEMBERS = 32
MAX_LAYERS = 100
CHUNK_BYTES = 1024 * 1024


class ArchiveValidationError(ValueError):
    pass


class CoverageComputationError(ArchiveValidationError):
    """Safe stage marker: overlay failed before a complete aggregate result."""
    STAGES = frozenset({"unknown", "input", *(
        f"{layer}_{operation}" for layer in ("kommun", "lan", "rike")
        for operation in ("union", "union_validity", "sum_area", "union_area",
                          "uncovered", "excess", "metrics",
                          "metrics_nonfinite", "metrics_negative_geometry",
                          "metrics_negative_aggregate")
    )})

    def __init__(self, stage="unknown", *, aggregate_magnitude_band=None,
                 independent_sum_verdict=None, direct_overlap_verdict=None,
                 cross_layer_difference_verdict=None):
        self.stage = stage if type(stage) is str and stage in self.STAGES else "unknown"
        # Fixed, aggregate-only diagnostics: never emit original geometry,
        # exact measurements, source references or arbitrary exception strings.
        bands = frozenset(("under_1_m2", "1_to_100_m2",
                           "100_to_10000_m2", "at_least_10000_m2"))
        self.aggregate_magnitude_band = (
            aggregate_magnitude_band if self.stage.endswith("_metrics_negative_aggregate")
            and type(aggregate_magnitude_band) is str
            and aggregate_magnitude_band in bands else None
        )
        verdicts = frozenset(("still_negative", "nonnegative", "nonfinite"))
        self.independent_sum_verdict = (
            independent_sum_verdict if self.stage.endswith("_metrics_negative_aggregate")
            and type(independent_sum_verdict) is str
            and independent_sum_verdict in verdicts else None
        )
        # Direct geometric intersection is an additional diagnostic only,
        # not proof of no overlaps or a license to bypass the original guard.
        overlap_verdicts = frozenset(("no_positive_area", "positive_under_1_m2",
                                      "positive_at_least_1_m2", "incomplete"))
        self.direct_overlap_verdict = (
            direct_overlap_verdict if self.stage.endswith("_metrics_negative_aggregate")
            and type(direct_overlap_verdict) is str
            and direct_overlap_verdict in overlap_verdicts else None
        )
        # Read-only cross-layer difference computed after the existing negative
        # aggregate guard. This categorization is NOT a passed coverage audit.
        diff_verdicts = frozenset(("all_within_1_m2", "difference_over_1_m2",
                                   "incomplete"))
        self.cross_layer_difference_verdict = (
            cross_layer_difference_verdict if self.stage.endswith("_metrics_negative_aggregate")
            and type(cross_layer_difference_verdict) is str
            and cross_layer_difference_verdict in diff_verdicts else None
        )
        super().__init__("Incomplete coverage computation")


def _name(value: str) -> str:
    if not isinstance(value, str) or not value or len(value) > 160:
        raise ArchiveValidationError("Invalid member or layer name")
    if (value.startswith(("/", "\\")) or "\\" in value or ":" in value
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise ArchiveValidationError("Unsafe archive path")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise ArchiveValidationError("Control character in name")
    return value


def _source_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while data := f.read(CHUNK_BYTES):
            digest.update(data)
    return digest.hexdigest()


def _inspect_database(path: Path) -> dict:
    uri = path.as_uri() + "?mode=ro&immutable=1"
    with sqlite3.connect(uri, uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        status = db.execute("PRAGMA integrity_check").fetchone()
        if status is None or status[0] != "ok":
            raise ArchiveValidationError("SQLite integrity check failed")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"gpkg_contents", "gpkg_geometry_columns", "gpkg_spatial_ref_sys"} <= tables:
            raise ArchiveValidationError("Missing GeoPackage metadata tables")
        contents = db.execute("SELECT table_name, data_type, srs_id FROM gpkg_contents").fetchall()
        geom_rows = db.execute("SELECT table_name,column_name,geometry_type_name,srs_id FROM gpkg_geometry_columns").fetchall()
        if not contents or len(contents) > MAX_LAYERS:
            raise ArchiveValidationError("No layers or too many layers")
        geometries = {}
        for table, column, kind, srs in geom_rows:
            _name(table); _name(column)
            if table in geometries:
                raise ArchiveValidationError("Duplicate geometry declaration")
            geometries[table] = (column, kind, srs)
        layers = []
        for table, kind, srs in contents:
            _name(table)
            if table not in tables:
                raise ArchiveValidationError("GeoPackage layer table missing")
            if kind not in ("features", "attributes", "tiles", "2d-gridded-coverage"):
                raise ArchiveValidationError("Unexpected layer data_type")
            geometry = geometries.get(table)
            if kind == "features" and (geometry is None or geometry[2] != srs):
                raise ArchiveValidationError("Feature geometry metadata missing or CRS mismatch")
            if kind != "features" and geometry is not None:
                raise ArchiveValidationError("Non-feature layer has feature geometry metadata")
            layers.append({
                "table_name": table,
                "data_type": kind,
                "srs_id": srs,
                "geometry_column": geometry[0] if geometry else None,
                "geometry_type": geometry[1] if geometry else None,
                "feature_count": None,
            })
        if set(geometries) - {x["table_name"] for x in layers}:
            raise ArchiveValidationError("Orphan geometry declaration")
        return {
            "sqlite_integrity": "ok",
            "layer_count": len(layers),
            "layers": layers,
            "geometry_validity_checked": False,
            "administrative_level_verified": False,
            "land_boundary_verified": False,
        }


def inspect_archive(archive_path: str | Path, *, expected_bytes: int = 6005729,
                    geometry_census: bool = False, topology_qa: bool = False,
                    coverage_qa: bool = False, expected_sha256: str | None = None) -> dict:
    path = Path(archive_path)
    if not path.is_file() or path.is_symlink():
        raise ArchiveValidationError("Expected a regular local ZIP file")
    size = path.stat().st_size
    if not (0 < size <= MAX_ZIP_BYTES):
        raise ArchiveValidationError("ZIP exceeds configured size bound")
    if type(expected_bytes) is not int or expected_bytes <= 0 or size != expected_bytes:
        raise ArchiveValidationError("ZIP size differs from independently declared STAC size")
    sha = _source_sha256(path)
    if expected_sha256 is not None and sha != expected_sha256:
        raise ArchiveValidationError("ZIP SHA256 mismatch with reviewed source version")
    try:
        with zipfile.ZipFile(path, "r") as zf:
            members = zf.infolist()
            if not members or len(members) > MAX_MEMBERS:
                raise ArchiveValidationError("Invalid ZIP member count")
            names = set()
            total = 0
            gpkg = []
            for member in members:
                _name(member.filename)
                if member.filename in names:
                    raise ArchiveValidationError("Duplicate ZIP member")
                names.add(member.filename)
                mode = member.external_attr >> 16
                if stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                    raise ArchiveValidationError("Unsupported ZIP entry type")
                if member.flag_bits & 0x1:
                    raise ArchiveValidationError("Encrypted ZIP entry is not allowed")
                if member.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise ArchiveValidationError("Unsupported ZIP compression")
                if not member.is_dir():
                    total += member.file_size
                    if total > MAX_UNCOMPRESSED_BYTES:
                        raise ArchiveValidationError("ZIP uncompressed size exceeds limit")
                    if member.filename.lower().endswith(".gpkg"):
                        gpkg.append(member)
            if len(gpkg) != 1:
                raise ArchiveValidationError("Expected exactly one GeoPackage file")
            if gpkg[0].file_size > MAX_UNCOMPRESSED_BYTES:
                raise ArchiveValidationError("GeoPackage uncompressed size exceeds limit")
            if zf.testzip() is not None:
                raise ArchiveValidationError("ZIP CRC validation failed")
            with tempfile.TemporaryDirectory(prefix="skog-rike-gpkg-") as temp:
                extracted = Path(temp) / "source.gpkg"
                copied = 0
                with zf.open(gpkg[0], "r") as inp, extracted.open("xb") as out:
                    while chunk := inp.read(CHUNK_BYTES):
                        copied += len(chunk)
                        if copied > MAX_UNCOMPRESSED_BYTES or copied > gpkg[0].file_size:
                            raise ArchiveValidationError("Unpacked GeoPackage exceeded bound")
                        out.write(chunk)
                if copied != gpkg[0].file_size:
                    raise ArchiveValidationError("Unpacked GeoPackage size mismatch")
                schema = _inspect_database(extracted)
                if coverage_qa is True and topology_qa is not True:
                    raise ArchiveValidationError("Coverage QA requires approved topology QA")
                if topology_qa is True and geometry_census is not True:
                    raise ArchiveValidationError("Topology QA requires approved header census")
                if geometry_census is True:
                    from scripts.lantmateriet_rike_geometry_census import audit_headers
                    schema["geometry_census"] = audit_headers(extracted)
                if topology_qa is True:
                    if schema["geometry_census"]["status"] != "complete_header_census":
                        raise ArchiveValidationError("Header census anomalies prevent topology QA")
                    from scripts.lantmateriet_rike_topology_qa import audit_topology
                    schema["topology_qa"] = audit_topology(extracted)
                if coverage_qa is True:
                    if schema["topology_qa"]["status"] != "complete_topology_qa":
                        raise ArchiveValidationError("Topological anomalies prevent coverage QA")
                    from scripts.lantmateriet_rike_coverage_qa import audit_coverage
                    try:
                        schema["coverage_qa"] = audit_coverage(extracted)
                    except CoverageComputationError:
                        raise
                    except (ValueError, sqlite3.Error):
                        # Do not log exception text, WKB, filenames or source details.
                        raise CoverageComputationError("input") from None
            return {
                "status": "complete_offline_schema_inventory",
                "source_zip_sha256": sha,
                "source_zip_bytes": size,
                "gpkg_uncompressed_bytes": gpkg[0].file_size,
                "zip_member_count": len(members),
                "zip_crc_checked": True,
                **schema,
                "source_authenticity_verified": False,
                "asset_downloads": 0,
                "azure_writes": 0,
                "customer_publication": False,
            }
    except (zipfile.BadZipFile, EOFError, RuntimeError) as exc:
        raise ArchiveValidationError("Invalid or unreadable ZIP contents") from exc


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", help="Already acquired private ZIP; this tool never downloads it")
    p.add_argument("--expected-bytes", required=True, type=int, help="Independently verified STAC file:size")
    args = p.parse_args(argv)
    try:
        report = inspect_archive(args.archive, expected_bytes=args.expected_bytes)
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        return 0
    except (ArchiveValidationError, sqlite3.Error, OSError) as exc:
        print("ERROR: offline ZIP/GPKG validation failed (" + type(exc).__name__ + ")", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
