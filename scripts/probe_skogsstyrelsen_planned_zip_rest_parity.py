#!/usr/bin/env python3
"""Read-only comparison of Skogsstyrelsen's planned-harvest REST and GPKG ZIP products.

The probe writes only a sanitized report. It never writes source features, geometry,
ObjectIDs, archive snapshots, database state, alerts, or customer data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests

SERVICE_URL = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
    "Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer"
)
LAYER_URL = SERVICE_URL + "/0"
ZIP_URL = "https://geodpags.skogsstyrelsen.se/geodataport/data/sksAvverkAnm_gpkg.zip"
EXPECTED_GPKG_NAME = "sksAvverkAnm.gpkg"
EXPECTED_LAYER_NAME = "AvverkningsAnmalanYta"
MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024
MAX_GPKG_UNCOMPRESSED_BYTES = 3 * 1024 * 1024 * 1024
TIMEOUT = (15, 120)
USER_AGENT = "Skogsstyrelsen-Source-Parity-Diagnostic/1.0 (read-only)"
EXPECTED_FIELDS = [
    "OBJECTID", "Beteckn", "ArendeAr", "Avverktyp", "Andamal", "Skogstyp",
    "Inkomdatum", "AnmaldHa", "SkogsodlHa", "NatforHa", "AvvSasong",
    "ArendeStatus", "AvvHa",
]


class ProbeError(RuntimeError):
    """Sanitized probe error; messages deliberately omit raw URLs and payloads."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def error_category(exc: BaseException) -> str:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    if "timeout" in name or "timed out" in text:
        return "connection_or_read_timeout"
    if "connection" in name or "resolve" in text or "dns" in text:
        return "connection_or_dns_error"
    if "ssl" in name or "certificate" in text:
        return "tls_error"
    if "zip" in name or "bad magic" in text:
        return "invalid_zip"
    if isinstance(exc, ProbeError):
        return str(exc)
    return "unexpected_error"


def get_json(
    session: requests.Session,
    url: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    try:
        response = session.get(url, params=params, timeout=TIMEOUT)
    except Exception as exc:
        raise ProbeError(error_category(exc)) from None
    if not response.ok:
        raise ProbeError(f"http_{response.status_code}")
    try:
        payload = response.json()
    except Exception:
        raise ProbeError("non_json_response") from None
    if not isinstance(payload, dict):
        raise ProbeError("invalid_json_shape")
    if payload.get("error"):
        raise ProbeError("arcgis_error")
    return payload


def query_count(session: requests.Session) -> int:
    result = get_json(
        session,
        LAYER_URL + "/query",
        {"where": "1=1", "returnCountOnly": "true", "f": "json"},
    )
    count = result.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ProbeError("invalid_rest_count")
    return count


def normalize_object_id(value: Any) -> str:
    if isinstance(value, bool) or value is None:
        raise ValueError("invalid_object_id")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = str(value).strip()
    if not re.fullmatch(r"[+-]?\d+", text):
        raise ValueError("invalid_object_id")
    return str(int(text))


def summarize_object_ids(values: list[Any]) -> dict[str, Any]:
    normalized = [normalize_object_id(value) for value in values]
    unique = set(normalized)
    ordered = sorted(unique, key=int)
    digest = hashlib.sha256("\n".join(ordered).encode("utf-8")).hexdigest()
    return {
        "count": len(normalized),
        "unique_count": len(unique),
        "duplicate_count": len(normalized) - len(unique),
        "sha256_sorted_object_ids": digest,
        "valid": len(normalized) == len(unique) and len(normalized) > 0,
    }


def collect_rest_inventory(session: requests.Session) -> dict[str, Any]:
    service = get_json(session, SERVICE_URL, {"f": "pjson"})
    layer = get_json(session, LAYER_URL, {"f": "pjson"})
    fields = layer.get("fields")
    if not isinstance(fields, list):
        raise ProbeError("rest_layer_missing_fields")
    rest_field_names = sorted(
        str(field.get("name"))
        for field in fields
        if isinstance(field, dict) and field.get("name")
    )
    object_id_field = layer.get("objectIdField") or next(
        (
            field.get("name")
            for field in fields
            if isinstance(field, dict) and field.get("type") == "esriFieldTypeOID"
        ),
        None,
    )
    if not object_id_field:
        raise ProbeError("rest_object_id_field_missing")

    count_before = query_count(session)
    ids_result = get_json(
        session,
        LAYER_URL + "/query",
        {
            "where": "1=1",
            "returnIdsOnly": "true",
            "returnGeometry": "false",
            "f": "json",
        },
    )
    if ids_result.get("exceededTransferLimit") is True:
        raise ProbeError("rest_id_inventory_transfer_limit")
    raw_ids = ids_result.get("objectIds")
    if not isinstance(raw_ids, list):
        raise ProbeError("rest_object_ids_missing")
    try:
        id_summary = summarize_object_ids(raw_ids)
    except ValueError:
        raise ProbeError("rest_object_id_invalid") from None
    count_after = query_count(session)
    stable = count_before == count_after
    complete = (
        stable
        and count_before == id_summary["count"]
        and id_summary["valid"]
    )

    spatial_reference = layer.get("spatialReference") or {}
    return {
        "status": "complete" if complete else "inconsistent",
        "service": {
            "current_version": service.get("currentVersion"),
            "layer_count": len(service.get("layers", []))
            if isinstance(service.get("layers"), list)
            else None,
        },
        "layer": {
            "name": layer.get("name"),
            "object_id_field": object_id_field,
            "geometry_type": layer.get("geometryType"),
            "max_record_count": layer.get("maxRecordCount"),
            "capabilities": layer.get("capabilities"),
            "wkid": spatial_reference.get("latestWkid")
            or spatial_reference.get("wkid"),
            "field_names": rest_field_names,
        },
        "inventory": {
            "count_before": count_before,
            "count_after": count_after,
            **id_summary,
            "stable_count": stable,
            "complete": complete,
        },
    }


def _trusted_redirect(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and (
        host == "skogsstyrelsen.se" or host.endswith(".skogsstyrelsen.se")
    )


def download_zip(
    session: requests.Session,
    temp_dir: Path,
) -> tuple[Path, dict[str, Any]]:
    current_url = ZIP_URL
    redirects = 0
    response: requests.Response | None = None

    while True:
        try:
            response = session.get(
                current_url,
                stream=True,
                allow_redirects=False,
                timeout=TIMEOUT,
            )
        except Exception as exc:
            raise ProbeError(error_category(exc)) from None

        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location or redirects >= 2:
                raise ProbeError("download_redirect_limit")
            next_url = urljoin(current_url, location)
            if not _trusted_redirect(next_url):
                raise ProbeError("download_redirect_host_not_allowed")
            current_url = next_url
            redirects += 1
            continue
        break

    assert response is not None
    with response:
        if not response.ok:
            raise ProbeError(f"download_http_{response.status_code}")
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                if int(content_length) > MAX_DOWNLOAD_BYTES:
                    raise ProbeError("download_exceeds_size_limit")
            except ValueError:
                raise ProbeError("invalid_content_length") from None

        zip_path = temp_dir / "planned-harvest-source.zip"
        digest = hashlib.sha256()
        downloaded = 0
        try:
            with zip_path.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    downloaded += len(chunk)
                    if downloaded > MAX_DOWNLOAD_BYTES:
                        raise ProbeError("download_exceeds_size_limit")
                    digest.update(chunk)
                    output.write(chunk)
        except ProbeError:
            raise
        except Exception as exc:
            raise ProbeError(error_category(exc)) from None
        if downloaded == 0:
            raise ProbeError("empty_download")
        metadata = {
            "http_status": response.status_code,
            "content_type": response.headers.get("Content-Type"),
            "content_length_header": content_length,
            "downloaded_bytes": downloaded,
            "sha256": digest.hexdigest(),
            "etag": response.headers.get("ETag"),
            "last_modified": response.headers.get("Last-Modified"),
            "server_date": response.headers.get("Date"),
            "redirects_followed": redirects,
            "final_host": (urlparse(current_url).hostname or "").lower(),
        }
        return zip_path, metadata


def _quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _safe_zip_member(name: str) -> bool:
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    return (
        not normalized.startswith("/")
        and all(part not in ("", ".", "..") for part in parts)
        and ":" not in parts[0]
    )


def inspect_geopackage(zip_path: Path, temp_dir: Path) -> dict[str, Any]:
    with zipfile.ZipFile(zip_path, "r") as archive:
        members = [item for item in archive.infolist() if not item.is_dir()]
        if any(not _safe_zip_member(item.filename) for item in members):
            raise ProbeError("zip_contains_unsafe_path")
        total_uncompressed_bytes = sum(item.file_size for item in members)
        if total_uncompressed_bytes > MAX_GPKG_UNCOMPRESSED_BYTES:
            raise ProbeError("archive_exceeds_uncompressed_size_limit")
        gpkg_members = [item for item in members if item.filename.lower().endswith(".gpkg")]
        if len(gpkg_members) != 1:
            raise ProbeError("zip_expected_one_geopackage")
        member = gpkg_members[0]
        if member.file_size > MAX_GPKG_UNCOMPRESSED_BYTES:
            raise ProbeError("geopackage_exceeds_uncompressed_size_limit")
        # Validate CRCs only after applying uncompressed-size and path limits.
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ProbeError("zip_crc_check_failed")
        gpkg_path = temp_dir / EXPECTED_GPKG_NAME
        with archive.open(member, "r") as source, gpkg_path.open("wb") as target:
            shutil.copyfileobj(source, target, length=1024 * 1024)

    connection = sqlite3.connect(f"file:{gpkg_path.as_posix()}?mode=ro", uri=True)
    try:
        table_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='gpkg_contents'"
        ).fetchone()
        if table_exists is None:
            raise ProbeError("geopackage_missing_gpkg_contents")

        content_rows = connection.execute(
            "SELECT table_name, data_type, srs_id FROM gpkg_contents"
        ).fetchall()
        feature_tables = [
            row for row in content_rows
            if str(row[1]).lower() == "features"
        ]
        if not feature_tables:
            raise ProbeError("geopackage_has_no_feature_table")
        preferred = next(
            (
                row for row in feature_tables
                if str(row[0]).lower() == EXPECTED_LAYER_NAME.lower()
            ),
            feature_tables[0],
        )
        table_name, data_type, contents_srs_id = preferred
        quoted_table = _quote_identifier(str(table_name))
        column_rows = connection.execute(
            f"PRAGMA table_info({quoted_table})"
        ).fetchall()
        columns = [
            {"name": str(row[1]), "type": str(row[2] or "")}
            for row in column_rows
        ]
        column_lookup = {item["name"].lower(): item["name"] for item in columns}
        object_id_column = column_lookup.get("objectid")
        if not object_id_column:
            raise ProbeError("geopackage_objectid_field_missing")
        quoted_id = _quote_identifier(object_id_column)

        row = connection.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT {quoted_id}) FROM {quoted_table}"
        ).fetchone()
        row_count, unique_count = int(row[0]), int(row[1])
        id_values: list[Any] = []
        cursor = connection.execute(
            f"SELECT {quoted_id} FROM {quoted_table} ORDER BY {quoted_id}"
        )
        for (value,) in cursor:
            id_values.append(value)
        id_summary = summarize_object_ids(id_values)
        if id_summary["count"] != row_count or id_summary["unique_count"] != unique_count:
            raise ProbeError("geopackage_objectid_count_inconsistent")

        beteckn_column = column_lookup.get("beteckn")
        beteckn_summary = None
        if beteckn_column:
            quoted_beteckn = _quote_identifier(beteckn_column)
            row = connection.execute(
                f"""
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT {quoted_beteckn})
                FROM {quoted_table}
                WHERE {quoted_beteckn} IS NOT NULL
                  AND TRIM(CAST({quoted_beteckn} AS TEXT)) <> ''
                """
            ).fetchone()
            beteckn_summary = {
                "non_empty_count": int(row[0]),
                "distinct_count": int(row[1]),
            }

        geometry = None
        geometry_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='gpkg_geometry_columns'"
        ).fetchone()
        if geometry_exists:
            geometry_row = connection.execute(
                """
                SELECT column_name, geometry_type_name, srs_id
                FROM gpkg_geometry_columns
                WHERE table_name = ?
                """,
                (table_name,),
            ).fetchone()
            if geometry_row:
                geometry = {
                    "column": geometry_row[0],
                    "type": geometry_row[1],
                    "srs_id": int(geometry_row[2]),
                }

        srs_id = geometry["srs_id"] if geometry else contents_srs_id
        srs = None
        srs_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='gpkg_spatial_ref_sys'"
        ).fetchone()
        if srs_exists and srs_id is not None:
            srs_row = connection.execute(
                """
                SELECT srs_name, organization, organization_coordsys_id
                FROM gpkg_spatial_ref_sys
                WHERE srs_id = ?
                """,
                (srs_id,),
            ).fetchone()
            if srs_row:
                srs = {
                    "name": srs_row[0],
                    "organization": srs_row[1],
                    "organization_code": srs_row[2],
                }

        return {
            "status": "complete" if id_summary["valid"] else "inconsistent",
            "archive_member_count": len(members),
            "geopackage_member_name": Path(member.filename).name,
            "layer": {
                "table_name": str(table_name),
                "data_type": str(data_type),
                "row_count": row_count,
                "columns": columns,
                "geometry": geometry,
                "spatial_reference": srs,
                "beteckn_summary": beteckn_summary,
            },
            "inventory": {
                **id_summary,
                "row_count": row_count,
                "distinct_object_id_count": unique_count,
            },
        }
    finally:
        connection.close()


def compare_sources(
    rest: dict[str, Any] | None,
    zip_result: dict[str, Any] | None,
) -> dict[str, Any]:
    if not rest or not zip_result:
        return {"status": "inconclusive", "reason": "one_or_both_sources_unavailable"}
    if rest.get("status") != "complete" or zip_result.get("status") != "complete":
        return {"status": "inconclusive", "reason": "one_or_both_inventories_incomplete"}

    rest_inventory = rest["inventory"]
    zip_inventory = zip_result["inventory"]
    rest_fields = {name.lower() for name in rest["layer"]["field_names"]}
    gpkg_fields = {
        item["name"].lower()
        for item in zip_result["layer"]["columns"]
    }
    common_expected = [
        name for name in EXPECTED_FIELDS
        if name.lower() in rest_fields and name.lower() in gpkg_fields
    ]
    missing_expected = [
        name for name in EXPECTED_FIELDS
        if name.lower() not in rest_fields or name.lower() not in gpkg_fields
    ]
    ids_match = (
        rest_inventory["count"] == zip_inventory["count"]
        and rest_inventory["sha256_sorted_object_ids"]
        == zip_inventory["sha256_sorted_object_ids"]
    )
    return {
        "status": "match" if ids_match and not missing_expected else "mismatch",
        "rest_count": rest_inventory["count"],
        "zip_count": zip_inventory["count"],
        "object_id_count_and_hash_match": ids_match,
        "common_expected_fields": common_expected,
        "missing_expected_fields": missing_expected,
        "rest_only_field_count": len(rest_fields - gpkg_fields),
        "zip_only_field_count": len(gpkg_fields - rest_fields),
        "interpretation": (
            "Matching ObjectID inventories and common field names are a point-in-time "
            "technical parity check, not proof of cross-run identity stability, legal "
            "semantics, licensing, or customer-display rights."
        ),
    }


def run_probe() -> dict[str, Any]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    rest_result = None
    rest_error = None
    zip_result = None
    zip_error = None
    zip_download = None

    try:
        rest_result = collect_rest_inventory(session)
        if rest_result["status"] != "complete":
            rest_error = "rest_inventory_inconsistent"
    except Exception as exc:
        rest_error = error_category(exc)

    try:
        with tempfile.TemporaryDirectory(prefix="skogsstyrelsen-source-parity-") as directory:
            temp_dir = Path(directory)
            zip_path, zip_download = download_zip(session, temp_dir)
            zip_result = inspect_geopackage(zip_path, temp_dir)
            if zip_result["status"] != "complete":
                zip_error = "zip_inventory_inconsistent"
    except Exception as exc:
        zip_error = error_category(exc)

    comparison = compare_sources(rest_result, zip_result)
    both_complete = (
        rest_result is not None
        and zip_result is not None
        and rest_result.get("status") == "complete"
        and zip_result.get("status") == "complete"
    )
    report = {
        "schema_version": 1,
        "mode": "read_only_planned_harvest_rest_zip_parity",
        "checked_at_utc": utc_now(),
        "status": "complete" if both_complete else "partial",
        "rest": {
            "status": rest_result.get("status") if rest_result else "failed",
            "error_category": rest_error,
            "service_url": SERVICE_URL,
            "layer_url": LAYER_URL,
            "result": rest_result,
        },
        "zip": {
            "status": zip_result.get("status") if zip_result else "failed",
            "error_category": zip_error,
            "candidate_url": ZIP_URL,
            "download": zip_download,
            "result": zip_result,
            "size_limit_bytes": MAX_DOWNLOAD_BYTES,
            "uncompressed_geopackage_limit_bytes": MAX_GPKG_UNCOMPRESSED_BYTES,
        },
        "comparison": comparison,
        "safety": {
            "read_only": True,
            "zip_payload_persisted": False,
            "feature_attributes_persisted": False,
            "feature_geometries_persisted": False,
            "object_ids_persisted": False,
            "source_snapshots_written": False,
            "source_archive_modified": False,
            "database_writes": False,
            "azure_writes": False,
            "customer_publication": False,
            "notifications_sent": False,
        },
        "notes": [
            "The ZIP URL is a candidate discovered in an external GIS configuration; it is not yet confirmed by an official direct link.",
            "The REST and ZIP candidate use the same geodpags.skogsstyrelsen.se host, so ZIP cannot be assumed to provide host-level outage resilience.",
            "ObjectID hashes compare the two source inventories at capture time; a mismatch is not evidence of record deletion or cancellation.",
            "This probe does not download REST feature attributes or geometries and does not change production ingestion.",
        ],
    }
    session.close()
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="skogsstyrelsen-planned-zip-rest-parity.json",
        help="Path for the sanitized report only.",
    )
    args = parser.parse_args()
    report = run_probe()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "report_path": str(output_path),
                "status": report["status"],
                "rest_status": report["rest"]["status"],
                "zip_status": report["zip"]["status"],
                "comparison_status": report["comparison"]["status"],
                "safety": report["safety"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
