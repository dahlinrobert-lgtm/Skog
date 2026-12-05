"""Read-only attribute-semantic inventory for Lantmäteriet Fastighetsindelning 2026.12.

The audit inventories identifiers, references, labels and structured designation
components in the three register-unit representation layers. It does not parse
or normalize labels, infer legal identity, merge features, or modify source data.
Only Python's standard library is required.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any

LAYERS = (
    "registerenhetsomradesyta",
    "registerenhetsomradespunkt",
    "registerenhetsomradeslinje",
)
FIELDS = (
    "fid",
    "objektidentitet",
    "registerenhetsreferens",
    "objekttyp",
    "etikett",
    "kommunkod",
    "kommunnamn",
    "trakt",
    "block",
    "enhet",
    "omradesnummer",
)
COMPONENT_FIELDS = ("kommunkod", "trakt", "block", "enhet", "omradesnummer")
AREA_OPTIONAL_FIELDS = ("samjelittera",)


def _stable(value: Any) -> str:
    """Stable typed representation; preserves exact source values."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _display(value: Any) -> Any:
    if isinstance(value, bytes):
        return {"bytes_hex": value.hex()}
    return value


def _distinct(values) -> int:
    return len({_stable(value) for value in values})


def _group_summary(rows: list[dict[str, Any]], key: str, component_fields: tuple[str, ...] = COMPONENT_FIELDS) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        value = row.get(key)
        if value is not None and str(value) != "":
            groups[str(value)].append(row)

    multi_feature = []
    multi_type = []
    multi_label = []
    multi_components = []
    for value, items in sorted(groups.items()):
        types = sorted({str(x["objekttyp"]) for x in items if x["objekttyp"] is not None})
        labels = sorted({str(x["etikett"]) for x in items if x["etikett"] is not None})
        components = sorted({
            _stable([x.get(field) for field in component_fields])
            for x in items
        })
        sample = {
            key: value,
            "feature_count": len(items),
            "object_types": types,
            "labels_exact": labels[:20],
            "component_signatures": len(components),
            "fids": [x["fid"] for x in items[:20]],
        }
        if len(items) > 1:
            multi_feature.append(sample)
        if len(types) > 1:
            multi_type.append(sample)
        if len(labels) > 1:
            multi_label.append(sample)
        if len(components) > 1:
            multi_components.append(sample)

    return {
        "distinct_non_null": len(groups),
        "groups_with_multiple_features": len(multi_feature),
        "groups_with_multiple_object_types": len(multi_type),
        "groups_with_multiple_exact_labels": len(multi_label),
        "groups_with_multiple_component_signatures": len(multi_components),
        "multiple_feature_examples": multi_feature[:50],
        "multiple_type_examples": multi_type[:50],
        "multiple_label_examples": multi_label[:50],
        "multiple_component_examples": multi_components[:50],
    }


def audit_connection(connection: sqlite3.Connection, source_name: str = "in-memory") -> dict[str, Any]:
    """Inventory attribute relationships without reading or changing geometry."""
    connection.row_factory = sqlite3.Row
    layer_rows: dict[str, list[dict[str, Any]]] = {}
    layer_reports: dict[str, Any] = {}

    for layer in LAYERS:
        columns = {
            row["name"] for row in connection.execute(f'PRAGMA table_info("{layer}")')
        }
        if not columns:
            raise ValueError(f"required layer missing or empty schema: {layer}")
        required = set(FIELDS)
        missing = sorted(required - columns)
        if missing:
            raise ValueError(f"{layer}: required columns missing: {', '.join(missing)}")

        optional_fields = [field for field in AREA_OPTIONAL_FIELDS
                           if layer == "registerenhetsomradesyta" and field in columns]
        selected_fields = FIELDS + tuple(optional_fields)
        component_fields = COMPONENT_FIELDS + tuple(optional_fields)
        query = (
            "SELECT " + ", ".join(f'"{field}"' for field in selected_fields)
            + f' FROM "{layer}" ORDER BY "fid"'
        )
        rows = [{key: _display(value) for key, value in dict(row).items()}
                for row in connection.execute(query)]
        layer_rows[layer] = rows

        null_counts = {
            field: sum(row[field] is None or row[field] == "" for row in rows)
            for field in selected_fields if field != "fid"
        }
        identities = [row["objektidentitet"] for row in rows if row["objektidentitet"] not in (None, "")]
        duplicate_identity = _group_summary(rows, "objektidentitet", component_fields)
        reference = _group_summary(rows, "registerenhetsreferens", component_fields)

        layer_reports[layer] = {
            "feature_count": len(rows),
            "null_or_empty_counts": null_counts,
            "distinct_objectidentities": _distinct(identities),
            "duplicate_objectidentity_groups": duplicate_identity["groups_with_multiple_features"],
            "duplicate_objectidentity_examples": duplicate_identity["multiple_feature_examples"],
            "registerenhetsreferens": reference,
            "label_values_exact_top_50": _top_values(rows, "etikett"),
            "object_types": _top_values(rows, "objekttyp"),
            "samjelittera_values": _top_values(rows, "samjelittera") if "samjelittera" in selected_fields else [],
        }

    # Cross-layer views are summaries only. Shared values never cause rows to be merged.
    reference_groups: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    identity_groups: dict[str, list[str]] = defaultdict(list)
    for layer, rows in layer_rows.items():
        for row in rows:
            ref = row["registerenhetsreferens"]
            if ref not in (None, ""):
                reference_groups[str(ref)].append((layer, row))
            identity = row["objektidentitet"]
            if identity not in (None, ""):
                identity_groups[str(identity)].append(layer)

    shared_refs = []
    for ref, items in sorted(reference_groups.items()):
        layers = sorted({layer for layer, _ in items})
        if len(layers) > 1:
            shared_refs.append({
                "registerenhetsreferens": ref,
                "feature_count": len(items),
                "layers": layers,
                "object_types": sorted({
                    str(row["objekttyp"]) for _, row in items if row["objekttyp"] is not None
                }),
                "labels_exact": sorted({
                    str(row["etikett"]) for _, row in items if row["etikett"] is not None
                })[:20],
            })

    shared_identities = [
        {"objektidentitet": identity, "layers": sorted(set(layers))}
        for identity, layers in sorted(identity_groups.items())
        if len(set(layers)) > 1
    ]

    return {
        "status": "complete",
        "source": source_name,
        "audit_type": "attribute_semantics_read_only",
        "read_only": True,
        "geometry_read": False,
        "source_data_modified": False,
        "labels_parsed_or_normalized": False,
        "features_merged_or_deduplicated": False,
        "layers": layer_reports,
        "cross_layer": {
            "registerenhetsreferenser_present_in_multiple_layers": len(shared_refs),
            "shared_reference_examples": shared_refs[:100],
            "objektidentiteter_present_in_multiple_layers": len(shared_identities),
            "shared_identity_examples": shared_identities[:100],
        },
        "interpretation": [
            "registerenhetsreferens is inventoried as a source reference; this audit does not establish a legal or customer-facing resolution rule.",
            "objektidentitet remains a source-feature identifier with layer and delivery provenance.",
            "etikett is retained and compared as exact source text; no parser or normalization is inferred.",
            "trakt, block, enhet, omradesnummer and (where present) samjelittera are compared as separate source components, not assumed to be a complete designation grammar.",
            "shared references or labels do not merge source features or imply identical geometry.",
        ],
    }


def _top_values(rows: list[dict[str, Any]], field: str, limit: int = 50) -> list[dict[str, Any]]:
    counts: dict[str, dict[str, Any]] = {}
    for row in rows:
        value = row[field]
        if value is None or value == "":
            continue
        key = _stable(value)
        if key not in counts:
            counts[key] = {"value_exact": _display(value), "count": 0}
        counts[key]["count"] += 1
    return sorted(counts.values(), key=lambda item: (-item["count"], _stable(item["value_exact"])))[:limit]


def audit_geopackage(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    uri = path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        return audit_connection(connection, path.name)
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gpkg", type=Path, help="2026.12 municipal GeoPackage")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    try:
        report = audit_geopackage(args.gpkg)
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
