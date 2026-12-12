#!/usr/bin/env python3
"""Create a create-only, locally initiated OneDrive backup of Skogsstyrelsen harvest ZIPs.

The original ZIP bytes are retained unchanged. Inspection is read-only and writes
only aggregate GeoPackage metadata to manifest.json (no feature IDs or attributes).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urljoin, urlparse


HOST = "geodpags.skogsstyrelsen.se"
SOURCES = (
    {
        "dataset": "planned_harvest_notifications",
        "url": "https://geodpags.skogsstyrelsen.se/geodataport/data/sksAvverkAnm_gpkg.zip",
        "filename": "sksAvverkAnm_gpkg.zip",
        "max_bytes": 256 * 1024 * 1024,
        "official_metadata": "Official download page lists planned harvest polygons; direct ZIP URL and package metadata remain to be verified by this run.",
    },
    {
        "dataset": "completed_harvest_areas",
        "url": "https://geodpags.skogsstyrelsen.se/geodataport/data/sksUtfordAvverk_gpkg.zip",
        "filename": "sksUtfordAvverk_gpkg.zip",
        "max_bytes": 4 * 1024 * 1024 * 1024,
        "official_metadata": "Official UtfordAvverk feed viewer lists a nationwide GeoPackage ZIP in EPSG:3006; package bytes and schema remain to be verified by this run.",
    },
)
MAX_GPKG_UNCOMPRESSED_BYTES = 8 * 1024 * 1024 * 1024
USER_AGENT = "Skogskoll-Harvest-Backup/1.0"


class BackupError(RuntimeError):
    pass


class SameHostRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved_url = urljoin(req.full_url, newurl)
        parsed = urlparse(resolved_url)
        if parsed.scheme != "https" or parsed.hostname != HOST:
            raise BackupError("redirect_outside_approved_host")
        return super().redirect_request(req, fp, code, msg, headers, resolved_url)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, destination: Path, *, max_bytes: int, timeout: int) -> dict[str, Any]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != HOST:
        raise BackupError("source_url_not_allowed")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept-Encoding": "identity"},
    )
    temporary = destination.with_suffix(destination.suffix + ".part")
    digest = hashlib.sha256()
    byte_count = 0
    try:
        opener = urllib.request.build_opener(SameHostRedirectHandler())
        with opener.open(request, timeout=timeout) as response:
            final = urlparse(response.geturl())
            if final.scheme != "https" or final.hostname != HOST:
                raise BackupError("redirect_outside_approved_host")
            content_length = response.headers.get("Content-Length")
            if content_length:
                try:
                    declared = int(content_length)
                except ValueError as exc:
                    raise BackupError("invalid_content_length") from exc
                if declared > max_bytes:
                    raise BackupError("download_exceeds_size_limit")
            with temporary.open("xb") as target:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    byte_count += len(chunk)
                    if byte_count > max_bytes:
                        raise BackupError("download_exceeds_size_limit")
                    digest.update(chunk)
                    target.write(chunk)
            if content_length and byte_count != int(content_length):
                raise BackupError("download_length_mismatch")
            if byte_count == 0:
                raise BackupError("empty_download")
            temporary.replace(destination)
            return {
                "status": "downloaded",
                "source_url": url,
                "final_url": response.geturl(),
                "http_status": int(response.status),
                "content_type": response.headers.get("Content-Type"),
                "content_length_header": content_length,
                "last_modified": response.headers.get("Last-Modified"),
                "etag": response.headers.get("ETag"),
                "content_disposition": response.headers.get("Content-Disposition"),
                "bytes": byte_count,
                "sha256": digest.hexdigest(),
            }
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def inspect_geopackage_zip(zip_path: Path) -> dict[str, Any]:
    try:
        with zipfile.ZipFile(zip_path) as archive:
            members = archive.infolist()
            if not members:
                raise BackupError("zip_is_empty")
            for member in members:
                path = PurePosixPath(member.filename)
                if path.is_absolute() or ".." in path.parts or "\\" in member.filename:
                    raise BackupError("zip_contains_unsafe_path")
            gpkg_members = [m for m in members if m.filename.lower().endswith(".gpkg")]
            if len(gpkg_members) != 1:
                raise BackupError("zip_must_contain_exactly_one_geopackage")
            member = gpkg_members[0]
            if member.file_size <= 0 or member.file_size > MAX_GPKG_UNCOMPRESSED_BYTES:
                raise BackupError("geopackage_size_out_of_range")
            bad_member = archive.testzip()
            if bad_member is not None:
                raise BackupError("zip_crc_check_failed")
            with tempfile.TemporaryDirectory(prefix="skog-harvest-gpkg-") as temp:
                gpkg_path = Path(temp) / Path(member.filename).name
                with archive.open(member) as source, gpkg_path.open("xb") as target:
                    shutil.copyfileobj(source, target, length=1024 * 1024)
                gpkg_sha = sha256_file(gpkg_path)
                return inspect_geopackage(gpkg_path, gpkg_sha, len(members), Path(member.filename).name)
    except zipfile.BadZipFile as exc:
        raise BackupError("invalid_zip_file") from exc


def inspect_geopackage(path: Path, gpkg_sha: str, archive_member_count: int,
                       member_name: str) -> dict[str, Any]:
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise BackupError("geopackage_sqlite_integrity_failed")
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='gpkg_contents'"
        ).fetchone()
        if not exists:
            raise BackupError("geopackage_metadata_missing")
        contents = connection.execute(
            """
            SELECT table_name, data_type, identifier, srs_id, min_x, min_y, max_x, max_y
            FROM gpkg_contents
            WHERE lower(data_type) = 'features'
            ORDER BY table_name
            """
        ).fetchall()
        if not contents:
            raise BackupError("geopackage_has_no_feature_tables")
        layers = []
        all_epsg_3006 = True
        for table_name, data_type, identifier, contents_srs, min_x, min_y, max_x, max_y in contents:
            table = str(table_name)
            columns = connection.execute(
                f"PRAGMA table_info({quote_identifier(table)})"
            ).fetchall()
            count = connection.execute(
                f"SELECT COUNT(*) FROM {quote_identifier(table)}"
            ).fetchone()[0]
            geom_row = connection.execute(
                """
                SELECT column_name, geometry_type_name, srs_id
                FROM gpkg_geometry_columns WHERE table_name = ?
                """,
                (table,),
            ).fetchone()
            if int(count) <= 0:
                raise BackupError("feature_layer_empty")
            if not geom_row:
                raise BackupError("feature_table_missing_geometry_metadata")
            srs_id = int(geom_row[2])
            srs_row = connection.execute(
                """
                SELECT srs_name, organization, organization_coordsys_id
                FROM gpkg_spatial_ref_sys WHERE srs_id = ?
                """,
                (srs_id,),
            ).fetchone()
            epsg_3006 = bool(
                srs_row
                and str(srs_row[1]).upper() == "EPSG"
                and int(srs_row[2]) == 3006
            )
            all_epsg_3006 = all_epsg_3006 and epsg_3006
            layers.append({
                "table_name": table,
                "identifier": identifier,
                "feature_count": int(count),
                "field_names": [str(row[1]) for row in columns],
                "geometry_column": str(geom_row[0]),
                "geometry_type": str(geom_row[1]),
                "srs_id": srs_id,
                "spatial_reference": {
                    "name": srs_row[0] if srs_row else None,
                    "organization": srs_row[1] if srs_row else None,
                    "organization_coordsys_id": srs_row[2] if srs_row else None,
                },
                "extent": {
                    "min_x": min_x, "min_y": min_y,
                    "max_x": max_x, "max_y": max_y,
                },
            })
        if not all_epsg_3006:
            raise BackupError("one_or_more_feature_layers_not_epsg_3006")
        return {
            "status": "verified",
            "geopackage_member": member_name,
            "geopackage_bytes": path.stat().st_size,
            "geopackage_sha256": gpkg_sha,
            "archive_member_count": archive_member_count,
            "zip_crc_check": "ok",
            "sqlite_integrity": "ok",
            "feature_layers": layers,
            "crs_validation": "all_feature_layers_epsg_3006",
            "national_coverage_assessment": "not_proven_by_extent_or_feed_label_alone",
        }
    finally:
        connection.close()


def create_backup(output_dir: Path, timeout: int = 90) -> tuple[Path, dict[str, Any]]:
    output_dir = output_dir.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    final_dir = output_dir / f"skogsstyrelsen-harvest-backup-{stamp}"
    suffix = 1
    while final_dir.exists():
        final_dir = output_dir / f"skogsstyrelsen-harvest-backup-{stamp}-{suffix:02d}"
        suffix += 1
    final_dir.mkdir()
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "dataset_family": "skogsstyrelsen_harvest_layers",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "backup_mode": "create_only",
        "original_zip_bytes_preserved": True,
        "azure_writes": 0,
        "database_writes": 0,
        "customer_publication": False,
        "sources": [],
    }
    for source in SOURCES:
        record: dict[str, Any] = {
            "dataset": source["dataset"],
            "source_url": source["url"],
            "official_metadata": source["official_metadata"],
        }
        destination = final_dir / source["filename"]
        try:
            record.update(download_file(
                source["url"], destination, max_bytes=source["max_bytes"], timeout=timeout
            ))
            record["inspection"] = inspect_geopackage_zip(destination)
            record["status"] = "verified"
        except Exception as exc:
            record["status"] = "failed"
            record["error_category"] = (
                str(exc) if isinstance(exc, BackupError) else type(exc).__name__
            )
        manifest["sources"].append(record)
    manifest["status"] = (
        "complete" if all(item["status"] == "verified" for item in manifest["sources"])
        else "partial"
    )
    manifest_path = final_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return final_dir, manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="Existing or new OneDrive-synced destination directory.")
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    directory, manifest = create_backup(args.output_dir, timeout=args.timeout)
    print(json.dumps({
        "status": manifest["status"],
        "backup_directory": str(directory),
        "sources": [
            {
                "dataset": item["dataset"],
                "status": item["status"],
                "bytes": item.get("bytes"),
                "sha256": item.get("sha256"),
                "error_category": item.get("error_category"),
            }
            for item in manifest["sources"]
        ],
    }, ensure_ascii=False, indent=2))
    return 0 if manifest["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
