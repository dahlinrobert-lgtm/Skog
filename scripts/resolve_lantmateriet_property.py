"""Read-only resolver pilot for Lantmäteriet Fastighetsindelning 2026.12.

The four base components generate candidates only. A non-null
registerenhetsreferens groups source representations; no source rows or
geometries are merged, rewritten, or normalized.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, sqlite3, tempfile, zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

LAYERS = ("registerenhetsomradesyta", "registerenhetsomradespunkt", "registerenhetsomradeslinje")


class ResolverConfigurationError(ValueError):
    """The shared manifest or request scope is invalid; no package result is trustworthy."""


class PackageUnavailableError(FileNotFoundError):
    """A requested package is absent or not currently available for resolution."""


class PackageIntegrityError(ValueError):
    """A requested package failed a content or GeoPackage integrity check."""


class InvalidSelectionError(ValueError):
    """The explicitly selected reference is not among the resolver candidates."""
COMPONENT_FIELDS = ("kommunkod", "trakt", "block", "enhet")
REPRESENTATION_FIELDS = ("fid", "objektidentitet", "registerenhetsreferens", "objekttyp", "etikett", "kommunkod", "kommunnamn", "trakt", "block", "enhet", "omradesnummer", "samjelittera")


def _validate_designation(designation: dict[str, Any]) -> dict[str, Any]:
    missing = [field for field in COMPONENT_FIELDS if field not in designation]
    if missing:
        raise ValueError(f"designation missing fields: {', '.join(missing)}")
    for field in ("kommunkod", "trakt", "block"):
        if not isinstance(designation[field], str) or designation[field] == "":
            raise ValueError(f"{field} must be a non-empty exact source string")
    unit = designation["enhet"]
    if isinstance(unit, bool) or not isinstance(unit, int):
        raise ValueError("enhet must be an integer matching the source column type")
    return {field: designation[field] for field in COMPONENT_FIELDS}


def _columns(connection: sqlite3.Connection, layer: str) -> set[str]:
    return {row[1] for row in connection.execute(f'PRAGMA table_info("{layer}")')}


def _row_dict(row: sqlite3.Row, layer: str, package_code: str, archive_sha256: str) -> dict[str, Any]:
    item = {key: row[key] for key in REPRESENTATION_FIELDS if key in row.keys()}
    item["source"] = {"package_municipality_code": package_code, "archive_sha256": archive_sha256, "layer": layer, "fid": row["fid"]}
    return item


def resolve_connection(connection: sqlite3.Connection, designation: dict[str, Any], package_code: str, archive_sha256: str, selected_reference: str | None = None) -> dict[str, Any]:
    """Resolve exact base components in one package without modifying it."""
    key = _validate_designation(designation)
    connection.row_factory = sqlite3.Row
    matches: list[tuple[str, dict[str, Any]]] = []
    missing_reference: list[dict[str, Any]] = []
    for layer in LAYERS:
        columns = _columns(connection, layer)
        required = set(REPRESENTATION_FIELDS) - {"samjelittera"}
        absent = sorted(required - columns)
        if absent:
            raise ValueError(f"{layer}: required columns missing: {', '.join(absent)}")
        optional = ", samjelittera" if "samjelittera" in columns else ""
        query = ("SELECT " + ", ".join(f'"{field}"' for field in REPRESENTATION_FIELDS if field != "samjelittera")
                 + optional + f' FROM "{layer}" '
                 + "WHERE typeof(kommunkod)='text' AND kommunkod=? "
                 + "AND typeof(trakt)='text' AND trakt=? "
                 + "AND typeof(block)='text' AND block=? "
                 + "AND typeof(enhet)='integer' AND enhet=? ORDER BY fid")
        for row in connection.execute(query, tuple(key[field] for field in COMPONENT_FIELDS)):
            item = _row_dict(row, layer, package_code, archive_sha256)
            reference = item.get("registerenhetsreferens")
            if reference is None or reference == "":
                missing_reference.append(item)
            else:
                matches.append((str(reference), item))

    references = sorted({reference for reference, _ in matches})
    candidate_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for reference in references:
        for layer in LAYERS:
            columns = _columns(connection, layer)
            optional = ", samjelittera" if "samjelittera" in columns else ""
            query = ("SELECT " + ", ".join(f'"{field}"' for field in REPRESENTATION_FIELDS if field != "samjelittera")
                     + optional + f' FROM "{layer}" WHERE registerenhetsreferens=? ORDER BY fid')
            for row in connection.execute(query, (reference,)):
                candidate_rows[reference].append(_row_dict(row, layer, package_code, archive_sha256))

    signatures = {reference: sorted({json.dumps([item.get(field) for field in COMPONENT_FIELDS], ensure_ascii=False) for item in rows})
                  for reference, rows in candidate_rows.items()}
    ambiguous_reasons = []
    if len(references) > 1:
        ambiguous_reasons.append("multiple_registerenhetsreferenser_match_exact_components")
    if missing_reference and references:
        ambiguous_reasons.append("matching_features_without_registerenhetsreferens")
    if any(len(values) > 1 for values in signatures.values()):
        ambiguous_reasons.append("reference_has_multiple_component_signatures")
    if selected_reference is not None:
        if selected_reference not in references:
            raise InvalidSelectionError("selected_reference is not among the resolver candidates")
        ambiguous_reasons = [reason for reason in ambiguous_reasons if reason != "multiple_registerenhetsreferenser_match_exact_components"]

    if not references and missing_reference:
        status = "missing_reference"
    elif not references:
        status = "not_found"
    elif ambiguous_reasons:
        status = "ambiguous"
    elif selected_reference is not None:
        status = "selected"
    else:
        status = "resolved"

    candidates = []
    for reference in references:
        rows = candidate_rows[reference]
        candidates.append({"registerenhetsreferens": reference,
                           "component_signatures": [json.loads(value) for value in signatures[reference]],
                           "matched_feature_count": sum(1 for ref, _ in matches if ref == reference),
                           "representation_count": len(rows), "representations": rows})
    return {
        "status": status, "resolver_type": "exact_component_candidate_then_reference_expansion_read_only",
        "read_only": True, "geometry_read": False, "source_data_modified": False,
        "features_merged_or_deduplicated": False, "labels_parsed_or_normalized": False,
        "designation_exact": key, "package_municipality_code": package_code, "archive_sha256": archive_sha256,
        "candidate_count": len(candidates), "selected_reference": selected_reference,
        "candidates": candidates, "unresolved_matching_features": missing_reference,
        "ambiguous_reasons": ambiguous_reasons,
        "interpretation": [
            "kommunkod/trakt/block/enhet are exact candidate fields, not a national uniqueness guarantee or official designation parser.",
            "registerenhetsreferens groups representations but does not deduplicate or merge source features.",
            "Every representation retains package, archive hash, layer and FID provenance.",
            "etikett, objekttyp, omradesnummer and samjelittera are returned as source attributes without normalization."
        ]
    }


def _read_manifest(path: Path) -> dict[str, dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, delimiter=";")
            required = {"KommunKod", "Status", "ActualBytes", "SHA256"}
            if not required.issubset(reader.fieldnames or []):
                raise ResolverConfigurationError(
                    f"manifest missing columns: {sorted(required - set(reader.fieldnames or []))}"
                )
            return {row["KommunKod"]: row for row in reader}
    except OSError as exc:
        raise ResolverConfigurationError(f"manifest cannot be read: {exc}") from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def resolve_batch(manifest_path: str | Path, archives_dir: str | Path, municipality_codes: list[str], designation: dict[str, Any], selected_reference: str | None = None) -> dict[str, Any]:
    """Manifest-verify all requested ZIPs before returning any batch result."""
    key = _validate_designation(designation)
    if (not isinstance(municipality_codes, list) or not municipality_codes
            or any(not isinstance(code, str) or not code for code in municipality_codes)
            or len(municipality_codes) != len(set(municipality_codes))):
        raise ResolverConfigurationError("municipality_codes must be a non-empty list of unique package-code strings")
    manifest = _read_manifest(Path(manifest_path))
    root = Path(archives_dir)
    verified: list[tuple[str, Path, str]] = []
    for code in municipality_codes:
        if code not in manifest:
            raise PackageUnavailableError(f"{code}: no row in download manifest")
        row = manifest[code]
        if row["Status"] != "downloaded":
            raise PackageUnavailableError(f"{code}: manifest status is not downloaded")
        archive = root / f"fastighetsindelning_kn{code}.zip"
        try:
            if not archive.is_file():
                raise PackageUnavailableError(f"{code}: archive not found: {archive}")
            actual_bytes = archive.stat().st_size
            digest = _sha256(archive)
            with zipfile.ZipFile(archive) as zipped:
                bad_member = zipped.testzip()
                if bad_member:
                    raise PackageIntegrityError(f"{code}: ZIP CRC failed for {bad_member}")
                members = [item for item in zipped.infolist() if not item.is_dir() and item.filename.lower().endswith(".gpkg")]
                if len(members) != 1:
                    raise PackageIntegrityError(f"{code}: expected exactly one GeoPackage, found {len(members)}")
        except PackageUnavailableError:
            raise
        except zipfile.BadZipFile as exc:
            raise PackageIntegrityError(f"{code}: invalid ZIP archive: {exc}") from exc
        except OSError as exc:
            raise PackageUnavailableError(f"{code}: archive cannot be read: {exc}") from exc
        if actual_bytes != int(row["ActualBytes"]):
            raise PackageIntegrityError(f"{code}: archive size differs from download manifest")
        if digest != row["SHA256"].upper():
            raise PackageIntegrityError(f"{code}: archive SHA-256 differs from download manifest")
        verified.append((code, archive, digest))

    package_results = []
    all_candidates: dict[str, list[dict[str, Any]]] = defaultdict(list)
    all_unresolved: list[dict[str, Any]] = []
    for code, archive, digest in verified:
        with zipfile.ZipFile(archive) as zipped:
            member = next(item for item in zipped.infolist() if not item.is_dir() and item.filename.lower().endswith(".gpkg"))
            with tempfile.TemporaryDirectory(prefix=f"lantmateriet-resolve-{code}-") as tmp:
                gpkg = Path(tmp) / f"fastighetsindelning_kn{code}.gpkg"
                with zipped.open(member) as source, gpkg.open("wb") as target:
                    while chunk := source.read(1024 * 1024):
                        target.write(chunk)
                uri = gpkg.resolve().as_uri() + "?mode=ro"
                connection = sqlite3.connect(uri, uri=True)
                try:
                    try:
                        result = resolve_connection(connection, key, code, digest)
                    except InvalidSelectionError:
                        raise
                    except (ValueError, sqlite3.DatabaseError) as exc:
                        raise PackageIntegrityError(f"{code}: GeoPackage schema or query failed: {exc}") from exc
                finally:
                    connection.close()
        package_results.append({"municipality_code": code, "status": result["status"],
                                "candidate_count": result["candidate_count"], "archive_sha256": digest})
        for candidate in result["candidates"]:
            all_candidates[candidate["registerenhetsreferens"]].extend(candidate["representations"])
        all_unresolved.extend(result["unresolved_matching_features"])

    candidate_refs = sorted(all_candidates)
    ambiguous_reasons = []
    if len(candidate_refs) > 1:
        ambiguous_reasons.append("multiple_registerenhetsreferenser_across_packages")
    if all_unresolved and candidate_refs:
        ambiguous_reasons.append("matching_features_without_registerenhetsreferens")
    for reference, rows in all_candidates.items():
        signatures = {tuple(row.get(field) for field in COMPONENT_FIELDS) for row in rows}
        if len(signatures) > 1:
            ambiguous_reasons.append(f"reference_has_multiple_component_signatures:{reference}")
    if selected_reference is not None:
        if selected_reference not in candidate_refs:
            raise InvalidSelectionError("selected_reference is not among the resolver candidates")
        ambiguous_reasons = [reason for reason in ambiguous_reasons if reason != "multiple_registerenhetsreferenser_across_packages"]

    if not candidate_refs and all_unresolved:
        status = "missing_reference"
    elif not candidate_refs:
        status = "not_found"
    elif ambiguous_reasons:
        status = "ambiguous"
    elif selected_reference is not None:
        status = "selected"
    else:
        status = "resolved"
    return {
        "status": status, "resolver_type": "manifest_verified_multi_package_read_only",
        "read_only": True, "geometry_read": False, "source_data_modified": False,
        "features_merged_or_deduplicated": False, "labels_parsed_or_normalized": False,
        "designation_exact": key, "municipality_codes_scanned": municipality_codes,
        "package_count": len(verified), "packages": package_results,
        "candidate_count": len(candidate_refs), "selected_reference": selected_reference,
        "candidates": [{"registerenhetsreferens": reference,
                        "representation_count": len(all_candidates[reference]),
                        "representations": all_candidates[reference]} for reference in candidate_refs],
        "unresolved_matching_features": all_unresolved,
        "ambiguous_reasons": sorted(set(ambiguous_reasons)),
        "interpretation": [
            "All requested ZIP packages passed manifest size, SHA-256, ZIP CRC and single-GeoPackage checks before resolution.",
            "A partial package set is never reported as a complete resolver result.",
            "All package and feature provenance is retained, including shared references across packages.",
            "No official national designation grammar, legal identity, geometry relation or customer entitlement is inferred."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--archives-dir", required=True, type=Path)
    parser.add_argument("--codes", required=True, help="Explicit comma-separated package codes")
    parser.add_argument("--kommunkod", required=True)
    parser.add_argument("--trakt", required=True)
    parser.add_argument("--block", required=True)
    parser.add_argument("--enhet", required=True, type=int)
    parser.add_argument("--select-reference", help="Explicitly select one listed candidate when ambiguous")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    codes = [item.strip() for item in args.codes.split(",") if item.strip()]
    try:
        report = resolve_batch(args.manifest, args.archives_dir, codes,
            {"kommunkod": args.kommunkod, "trakt": args.trakt, "block": args.block, "enhet": args.enhet},
            selected_reference=args.select_reference)
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    args.output.write_text(rendered + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "package_count": report["package_count"],
        "candidate_count": report["candidate_count"],
        "representation_count": sum(c["representation_count"] for c in report["candidates"]),
        "output": str(args.output)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
