"""Read-only, manifest-verified batch audit for Lantmäteriet 2026.12 attributes."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from scripts.audit_lantmateriet_attribute_semantics import audit_geopackage, LAYERS


def _read_manifest(path: Path) -> dict[str, dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, delimiter=";")
        required = {"KommunKod", "Status", "ActualBytes", "SHA256"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError(f"manifest missing columns: {sorted(required - set(rows.fieldnames or []))}")
        return {row["KommunKod"]: row for row in rows}


def _audit_relations(connection: sqlite3.Connection) -> dict[str, int]:
    tables = {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    if "outrettomradesinformation" not in tables:
        return {}
    return {
        "rows": connection.execute(
            "SELECT COUNT(*) FROM outrettomradesinformation"
        ).fetchone()[0],
        "null_omradesreferens": connection.execute(
            "SELECT COUNT(*) FROM outrettomradesinformation WHERE omradesreferens IS NULL OR omradesreferens = ''"
        ).fetchone()[0],
        "duplicate_omradesreferens": connection.execute(
            "SELECT COUNT(*) - COUNT(DISTINCT omradesreferens) FROM outrettomradesinformation"
        ).fetchone()[0],
        "orphan_objectidentity": connection.execute("""
            SELECT COUNT(*) FROM outrettomradesinformation o
            LEFT JOIN registerenhetsomradesyta p
              ON p.objektidentitet = o.omradesreferens
            WHERE p.objektidentitet IS NULL
        """).fetchone()[0],
        "orphan_local_fid": connection.execute("""
            SELECT COUNT(*) FROM outrettomradesinformation o
            LEFT JOIN registerenhetsomradesyta p
              ON p.fid = o.registerenhetsomradesytaid
            WHERE p.fid IS NULL
        """).fetchone()[0],
        "outrett_polygon_without_information": connection.execute("""
            SELECT COUNT(*) FROM registerenhetsomradesyta p
            LEFT JOIN outrettomradesinformation o
              ON o.omradesreferens = p.objektidentitet
            WHERE p.objekttyp IN ('outrett fastighetsområde', 'outrett samfällighetsområde')
              AND o.omradesreferens IS NULL
        """).fetchone()[0],
    }


def audit_batch(manifest_path: str | Path, archives_dir: str | Path,
                municipality_codes: list[str]) -> dict[str, Any]:
    manifest = _read_manifest(Path(manifest_path))
    root = Path(archives_dir)
    results = []

    base_key_refs: dict[tuple[Any, ...], set[str]] = defaultdict(set)
    label_key_refs: dict[tuple[Any, ...], set[str]] = defaultdict(set)
    ref_base_signatures: dict[str, set[tuple[Any, ...]]] = defaultdict(set)
    ref_packages: dict[str, set[str]] = defaultdict(set)
    ref_types: dict[str, set[str]] = defaultdict(set)
    identity_packages: dict[tuple[str, str], set[str]] = defaultdict(set)
    samjelittera = Counter()
    null_reference_types = Counter()
    total_outrett = Counter()

    for code in municipality_codes:
        if code not in manifest:
            raise ValueError(f"{code}: no row in download manifest")
        row = manifest[code]
        if row["Status"] != "downloaded":
            raise ValueError(f"{code}: manifest status is not downloaded")
        archive = root / f"fastighetsindelning_kn{code}.zip"
        if not archive.is_file():
            raise FileNotFoundError(f"{code}: archive not found: {archive}")
        size = archive.stat().st_size
        if size != int(row["ActualBytes"]):
            raise ValueError(f"{code}: archive size differs from download manifest")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest().upper()
        if digest != row["SHA256"].upper():
            raise ValueError(f"{code}: archive SHA-256 differs from download manifest")

        with zipfile.ZipFile(archive) as zipped:
            members = [item for item in zipped.infolist()
                       if not item.is_dir() and item.filename.lower().endswith(".gpkg")]
            if len(members) != 1:
                raise ValueError(f"{code}: expected exactly one GeoPackage, found {len(members)}")
            with tempfile.TemporaryDirectory(prefix=f"lantmateriet-{code}-") as tmp:
                gpkg = Path(tmp) / f"fastighetsindelning_kn{code}.gpkg"
                with zipped.open(members[0]) as source, gpkg.open("wb") as target:
                    while chunk := source.read(1024 * 1024):
                        target.write(chunk)

                package_report = audit_geopackage(gpkg)
                uri = gpkg.resolve().as_uri() + "?mode=ro"
                connection = sqlite3.connect(uri, uri=True)
                try:
                    relation_report = _audit_relations(connection)
                    for layer in LAYERS:
                        optional = ", samjelittera" if layer == "registerenhetsomradesyta" else ""
                        query = (
                            "SELECT objektidentitet, registerenhetsreferens, objekttyp, "
                            "etikett, kommunkod, trakt, block, enhet, omradesnummer"
                            + optional + f' FROM "{layer}"'
                        )
                        for values in connection.execute(query):
                            identity, ref, object_type, label, municipality, tract, block, unit, area = values[:9]
                            if ref is None or ref == "":
                                null_reference_types[(code, str(object_type))] += 1
                                continue
                            ref = str(ref)
                            base = (municipality, tract, block, unit)
                            base_key_refs[base].add(ref)
                            ref_base_signatures[ref].add(base)
                            ref_packages[ref].add(code)
                            if object_type is not None:
                                ref_types[ref].add(str(object_type))
                            if identity not in (None, ""):
                                identity_packages[(layer, str(identity))].add(code)
                            if label not in (None, ""):
                                label_key_refs[(municipality, tract, label)].add(ref)
                            if layer == "registerenhetsomradesyta":
                                samjelittera[values[9]] += 1
                finally:
                    connection.close()

        for key, value in relation_report.items():
            total_outrett[key] += value
        package_report["municipality_code"] = code
        package_report["zip_bytes"] = size
        package_report["zip_sha256"] = digest
        package_report["outrett_relation"] = relation_report
        results.append(package_report)

    base_collisions = [
        {"key": list(key), "registerenhetsreferenser": sorted(refs)[:20]}
        for key, refs in base_key_refs.items() if len(refs) > 1
    ]
    label_collisions = [
        {"key": list(key), "registerenhetsreferenser": sorted(refs)[:20]}
        for key, refs in label_key_refs.items() if len(refs) > 1
    ]
    identity_repeats = [
        {"layer": layer, "objektidentitet": identity, "packages": sorted(packages)}
        for (layer, identity), packages in identity_packages.items() if len(packages) > 1
    ]

    return {
        "status": "complete",
        "audit_type": "manifest_verified_attribute_semantics_read_only",
        "read_only": True,
        "geometry_read": False,
        "source_data_modified": False,
        "municipality_codes": municipality_codes,
        "package_count": len(results),
        "total_features": sum(
            report["layers"][layer]["feature_count"]
            for report in results for layer in LAYERS
        ),
        "total_null_register_reference_rows": sum(null_reference_types.values()),
        "register_references_unique_across_packages": len(ref_packages),
        "register_references_in_multiple_packages": sum(len(v) > 1 for v in ref_packages.values()),
        "register_references_with_multiple_object_types": sum(len(v) > 1 for v in ref_types.values()),
        "register_references_with_multiple_base_signatures": sum(
            len(v) > 1 for v in ref_base_signatures.values()
        ),
        "base_component_key_count": len(base_key_refs),
        "base_component_keys_with_multiple_register_references": len(base_collisions),
        "base_component_key_collision_examples": base_collisions[:50],
        "exact_label_key_count": len(label_key_refs),
        "exact_label_keys_with_multiple_register_references": len(label_collisions),
        "exact_label_key_collision_examples": label_collisions[:50],
        "objectidentities_repeated_across_packages_same_layer": len(identity_repeats),
        "objectidentity_repeat_examples": identity_repeats[:50],
        "samjelittera_values": dict(samjelittera),
        "null_reference_object_types": {
            f"{code}|{object_type}": count
            for (code, object_type), count in sorted(null_reference_types.items())
        },
        "outrett_relation_totals": dict(total_outrett),
        "packages": results,
        "interpretation": [
            "All summaries are empirical for the explicitly selected packages only.",
            "Shared references across packages retain each package and feature provenance.",
            "Base component and exact-label collisions are reported, never resolved by merging.",
            "No designation parser, geometry operation, import, or publication is performed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--archives-dir", required=True, type=Path)
    parser.add_argument("--codes", required=True,
                        help="Comma-separated municipality codes; no implicit national run")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    codes = [item.strip() for item in args.codes.split(",") if item.strip()]
    if not codes or len(codes) != len(set(codes)):
        parser.error("--codes must contain unique municipality codes")
    try:
        report = audit_batch(args.manifest, args.archives_dir, codes)
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        return 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
                           encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "package_count": report["package_count"],
        "total_features": report["total_features"],
        "base_key_collisions": report["base_component_keys_with_multiple_register_references"],
        "label_key_collisions": report["exact_label_keys_with_multiple_register_references"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
