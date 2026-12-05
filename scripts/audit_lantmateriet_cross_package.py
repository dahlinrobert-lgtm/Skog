"""Read-only cross-package identity and geometry audit for Lantmäteriet packages."""
from __future__ import annotations

import argparse
import itertools
import json
import sqlite3
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from scripts.audit_lantmateriet_fastighetsindelning_geometry import decode_gpkg_geometry
from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive

IDENTITY_LAYERS = (
    "granspunkt",
    "registerenhetsomradesgrans",
    "registerenhetsomradeslinje",
    "registerenhetsomradespunkt",
    "registerenhetsomradesyta",
    "traktyta",
)


def collect_package_features(archive_path: str | Path) -> dict[str, list[dict[str, Any]]]:
    """Validate an archive and read identity-bearing features without modifying source."""
    archive = Path(archive_path)
    validate_archive(archive)
    output: dict[str, list[dict[str, Any]]] = {}
    with zipfile.ZipFile(archive) as zipped:
        member = next(
            item for item in zipped.infolist()
            if not item.is_dir() and item.filename.lower().endswith(".gpkg")
        )
        with tempfile.TemporaryDirectory(prefix="skog-lm-cross-package-") as temp_dir:
            gpkg = Path(temp_dir) / "delivery.gpkg"
            with zipped.open(member) as source, gpkg.open("wb") as target:
                while chunk := source.read(1024 * 1024):
                    target.write(chunk)
            connection = sqlite3.connect(f"file:{gpkg}?mode=ro", uri=True)
            connection.row_factory = sqlite3.Row
            try:
                for layer in IDENTITY_LAYERS:
                    rows = connection.execute(
                        f'SELECT fid, geom, objektidentitet FROM "{layer}" '
                        "WHERE objektidentitet IS NOT NULL ORDER BY fid"
                    )
                    records = []
                    for row in rows:
                        records.append({
                            "package": archive.stem.replace("fastighetsindelning_kn", ""),
                            "layer": layer,
                            "fid": row["fid"],
                            "identity": str(row["objektidentitet"]),
                            "geometry": decode_gpkg_geometry(row["geom"]),
                        })
                    output[layer] = records
            finally:
                connection.close()
    return output


def compare_identity_records(
    package_records: dict[str, dict[str, list[dict[str, Any]]]]
) -> dict[str, Any]:
    """Compare same-layer identities across packages; retain every source observation."""
    layer_reports: dict[str, Any] = {}
    for layer in IDENTITY_LAYERS:
        by_identity: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for package, layers in package_records.items():
            for record in layers.get(layer, []):
                by_identity[record["identity"]].append({**record, "package": package})

        shared_groups = []
        pair_counts: Counter[tuple[str, str]] = Counter()
        pair_outcomes: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        group_outcomes = Counter()
        for identity, records in sorted(by_identity.items()):
            package_values = sorted({item["package"] for item in records})
            if len(package_values) < 2:
                continue
            group_result = Counter()
            comparisons_count = 0
            for left, right in itertools.combinations(records, 2):
                if left["package"] == right["package"]:
                    continue
                same = bool(left["geometry"].equals(right["geometry"]))
                intersects = bool(left["geometry"].intersects(right["geometry"]))
                outcome = "equal_geometry" if same else "different_geometry"
                outcome += "_intersects" if intersects else "_disjoint"
                pair_key = tuple(sorted((left["package"], right["package"])))
                pair_counts[pair_key] += 1
                pair_outcomes[pair_key][outcome] += 1
                group_outcomes[outcome] += 1
                group_result[outcome] += 1
                comparisons_count += 1
            if comparisons_count:
                shared_groups.append({
                    "identity": identity,
                    "package_count": len(package_values),
                    "packages": package_values,
                    "observations": [
                        {"package": item["package"], "fid": item["fid"]}
                        for item in records
                    ],
                    "comparison_count": comparisons_count,
                    "comparison_results": dict(sorted(group_result.items())),
                })

        layer_reports[layer] = {
            "shared_identity_count": len(shared_groups),
            "cross_package_comparison_count": sum(pair_counts.values()),
            "comparison_results": dict(sorted(group_outcomes.items())),
            "by_package_pair": [
                {
                    "package_a": key[0],
                    "package_b": key[1],
                    "shared_identity_pairs": count,
                    "comparison_results": dict(sorted(pair_outcomes[key].items())),
                }
                for key, count in sorted(pair_counts.items())
            ],
            "shared_identity_groups": shared_groups,
        }

    return {
        "status": "complete",
        "read_only": True,
        "source_features_modified": False,
        "deduplication_performed": False,
        "package_count": len(package_records),
        "packages": sorted(package_records),
        "identity_layers": layer_reports,
        "interpretation": (
            "Identity matches are diagnostic only. Every source-package observation "
            "is retained. Equal geometry does not authorize deletion; different "
            "geometry does not authorize merging. No global identity semantics are assumed."
        ),
    }


def audit_archives(archive_paths: list[str | Path]) -> dict[str, Any]:
    if len(archive_paths) < 2:
        raise ValueError("at least two municipal archives are required")
    records: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for path in archive_paths:
        package = Path(path).stem.replace("fastighetsindelning_kn", "")
        if package in records:
            raise ValueError(f"duplicate package code: {package}")
        records[package] = collect_package_features(path)
    return compare_identity_records(records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", help="Two or more municipal ZIP packages")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    try:
        report = audit_archives(args.archives)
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
