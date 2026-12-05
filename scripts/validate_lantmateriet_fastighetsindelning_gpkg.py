"""Read-only validator for Lantmäteriet cadastral GeoPackage ZIP deliveries.

The validator checks archive integrity, the pilot-derived schema contract and the
explicit outrett-area relation. It does not import, publish, mutate or retain data.
Geometry validity is deliberately outside this stdlib-only validator.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_SCHEMA = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "lantmateriet"
    / "fastighetsindelning_schema_v1.json"
)


def _fail(message: str) -> None:
    raise ValueError(message)


def validate_archive(
    archive_path: str | Path,
    schema_path: str | Path = DEFAULT_SCHEMA,
) -> dict[str, Any]:
    """Validate one municipal ZIP/GPKG package without changing the source."""
    archive = Path(archive_path)
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    expected_layers = schema.get("expected_layers")
    if not isinstance(expected_layers, dict) or not expected_layers:
        _fail("schema fixture has no expected_layers")

    try:
        zipped = zipfile.ZipFile(archive)
    except (OSError, zipfile.BadZipFile) as exc:
        _fail(f"invalid ZIP archive: {exc}")

    with zipped:
        bad_member = zipped.testzip()
        if bad_member is not None:
            _fail(f"ZIP CRC check failed for {bad_member}")

        gpkg_members = [
            item for item in zipped.infolist()
            if not item.is_dir() and item.filename.lower().endswith(".gpkg")
        ]
        if len(gpkg_members) != 1:
            _fail(f"expected exactly one GeoPackage member, found {len(gpkg_members)}")

        member = gpkg_members[0]
        if Path(member.filename).name != member.filename:
            _fail("GeoPackage member must be at archive root")

        with tempfile.TemporaryDirectory(prefix="skog-lm-gpkg-") as temp_dir:
            gpkg_path = Path(temp_dir) / "delivery.gpkg"
            with zipped.open(member, "r") as source, gpkg_path.open("wb") as target:
                while chunk := source.read(1024 * 1024):
                    target.write(chunk)

            connection = sqlite3.connect(f"file:{gpkg_path}?mode=ro", uri=True)
            connection.row_factory = sqlite3.Row
            try:
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                if integrity != "ok":
                    _fail(f"GeoPackage SQLite integrity check failed: {integrity}")

                required_metadata = {"gpkg_contents", "gpkg_geometry_columns"}
                existing_tables = {
                    row[0] for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                missing_metadata = sorted(required_metadata - existing_tables)
                if missing_metadata:
                    _fail(f"missing GeoPackage metadata tables: {missing_metadata}")

                contents = {
                    row["table_name"]: row
                    for row in connection.execute(
                        "SELECT table_name, data_type, srs_id FROM gpkg_contents"
                    )
                }
                actual_names = set(contents)
                expected_names = set(expected_layers)
                if actual_names != expected_names:
                    _fail(
                        "layer set mismatch: "
                        f"missing={sorted(expected_names - actual_names)}, "
                        f"unexpected={sorted(actual_names - expected_names)}"
                    )

                geometry_metadata = {
                    row["table_name"]: row
                    for row in connection.execute(
                        "SELECT table_name, column_name, geometry_type_name, srs_id "
                        "FROM gpkg_geometry_columns"
                    )
                }

                layer_results: dict[str, Any] = {}
                for name, expected in expected_layers.items():
                    content = contents[name]
                    if content["data_type"] != expected["data_type"]:
                        _fail(
                            f"{name}: data_type {content['data_type']!r} "
                            f"!= {expected['data_type']!r}"
                        )

                    columns = [
                        [row["name"], row["type"].upper()]
                        for row in connection.execute(f'PRAGMA table_info("{name}")')
                    ]
                    expected_columns = [
                        [column_name, sqlite_type.upper()]
                        for column_name, sqlite_type in expected["columns"]
                    ]
                    if columns != expected_columns:
                        _fail(f"{name}: column names/order/types differ from schema fixture")

                    geometry = geometry_metadata.get(name)
                    if expected["geometry_type"] is None:
                        if geometry is not None:
                            _fail(f"{name}: attribute layer unexpectedly has geometry metadata")
                        if content["srs_id"] is not None:
                            _fail(f"{name}: attribute layer unexpectedly declares an SRS")
                    else:
                        if geometry is None:
                            _fail(f"{name}: missing geometry metadata")
                        if geometry["column_name"] != "geom":
                            _fail(f"{name}: unexpected geometry column")
                        if geometry["geometry_type_name"].upper() != expected["geometry_type"]:
                            _fail(f"{name}: geometry type differs from schema fixture")
                        if geometry["srs_id"] != expected["srs_id"]:
                            _fail(f"{name}: geometry SRS differs from schema fixture")
                        if content["srs_id"] != expected["srs_id"]:
                            _fail(f"{name}: gpkg_contents SRS differs from schema fixture")

                    count = connection.execute(
                        f'SELECT COUNT(*) FROM "{name}"'
                    ).fetchone()[0]
                    layer_results[name] = {
                        "data_type": expected["data_type"],
                        "feature_count": count,
                        "geometry_type": expected["geometry_type"],
                        "srs_id": expected["srs_id"],
                    }

                relation = connection.execute(
                    """
                    SELECT
                      (SELECT COUNT(*) FROM outrettomradesinformation) AS info_count,
                      (SELECT COUNT(*) FROM outrettomradesinformation o
                       JOIN registerenhetsomradesyta p
                         ON p.fid = o.registerenhetsomradesytaid) AS linked_info_count,
                      (SELECT COUNT(*) FROM outrettomradesinformation o
                       LEFT JOIN registerenhetsomradesyta p
                         ON p.fid = o.registerenhetsomradesytaid
                       WHERE p.fid IS NULL) AS orphan_info_count,
                      (SELECT COUNT(*) FROM registerenhetsomradesyta
                       WHERE registerenhetsreferens IS NULL) AS null_reference_polygon_count,
                      (SELECT COUNT(*) FROM registerenhetsomradesyta
                       WHERE objekttyp IN (
                         'outrett fastighetsområde',
                         'outrett samfällighetsområde'
                       )) AS outrett_polygon_count,
                      (SELECT COUNT(*) FROM registerenhetsomradesyta p
                       WHERE p.objekttyp IN (
                         'outrett fastighetsområde',
                         'outrett samfällighetsområde'
                       )
                         AND p.registerenhetsreferens IS NULL
                         AND NOT EXISTS (
                           SELECT 1 FROM outrettomradesinformation o
                           WHERE o.registerenhetsomradesytaid = p.fid
                         )) AS unlinked_outrett_polygon_count
                    """
                ).fetchone()
                if relation["orphan_info_count"]:
                    _fail("outrettomradesinformation contains orphan polygon references")
                if relation["unlinked_outrett_polygon_count"]:
                    _fail("outrett polygon without registerenhetsreferens lacks outrett relation")
                if relation["info_count"] != relation["linked_info_count"]:
                    _fail("not all outrett attribute rows link to a polygon")
                if relation["info_count"] != relation["outrett_polygon_count"]:
                    _fail("outrett rows and outrett polygons are not one-to-one")

                return {
                    "status": "complete",
                    "archive": archive.name,
                    "gpkg_member": member.filename,
                    "gpkg_uncompressed_bytes": member.file_size,
                    "sqlite_integrity": integrity,
                    "schema_version": schema["schema_version"],
                    "source_reference": schema.get("source_reference"),
                    "layer_count": len(layer_results),
                    "total_layer_rows": sum(
                        layer["feature_count"] for layer in layer_results.values()
                    ),
                    "layers": layer_results,
                    "outrett_relation": dict(relation),
                    "geometry_validity_checked": False,
                    "import_performed": False,
                    "publication_performed": False,
                }
            finally:
                connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Municipal Lantmäteriet ZIP package")
    parser.add_argument(
        "--schema",
        default=str(DEFAULT_SCHEMA),
        help="Versioned schema fixture (defaults to the repository fixture)",
    )
    args = parser.parse_args()
    try:
        result = validate_archive(args.archive, args.schema)
    except (OSError, ValueError, sqlite3.Error, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
