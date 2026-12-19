"""Offline one-municipality QA-to-delivery binding; never an activation API.

The input bytes must already be in private, authorized staging. A caller-supplied
auditor is a trusted dependency (not an attestation or external trust root).
The returned candidate is deliberately incomplete for the Azure import adapter.
"""
from __future__ import annotations

import hashlib
import re
import tempfile
from pathlib import Path
from typing import Callable
import zipfile

MAX_ZIP_BYTES = 80 * 1024 * 1024
MAX_EXPANDED_BYTES = 1024 * 1024 * 1024
GEOMETRY_LAYERS = {
    "granspunkt", "registerenhetsomradesgrans", "registerenhetsomradeslinje",
    "registerenhetsomradespunkt", "registerenhetsomradesyta", "traktyta",
}


def _count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("invalid QA count")
    return value


def _check_audit(report: dict) -> dict:
    structural = report["structural_validation"]
    geometry = report["geometry_qa"]
    if (structural.get("status") != "complete"
            or structural.get("sqlite_integrity") != "ok"
            or structural.get("import_performed") is not False
            or structural.get("publication_performed") is not False
            or geometry.get("status") != "complete"
            or geometry.get("geometry_audit_read_only") is not True
            or geometry.get("source_geometry_modified") is not False
            or geometry.get("repair_union_simplification_or_deduplication_performed") is not False):
        raise ValueError("incomplete or non-read-only QA")
    layers, geo = structural["layers"], geometry["layers"]
    if (type(layers) is not dict or type(geo) is not dict
            or set(geo) != GEOMETRY_LAYERS
            or {k for k, v in layers.items() if v["data_type"] == "features"} != GEOMETRY_LAYERS):
        raise ValueError("geometry QA coverage mismatch")
    counts = {k: _count(v["feature_count"]) for k, v in layers.items()}
    if (_count(structural["layer_count"]) != len(counts)
            or _count(structural["total_layer_rows"]) != sum(counts.values())):
        raise ValueError("structural QA total mismatch")
    summary = {}
    for name in sorted(geo):
        layer = geo[name]
        if _count(layer["feature_count"]) != counts[name]:
            raise ValueError("QA feature count mismatch")
        for field in ("null_or_empty_geometry", "decode_errors",
                      "invalid_geometry_count", "geometry_type_mismatch_count"):
            if _count(layer[field]) != 0:
                raise ValueError("geometry failure requires review")
        non_simple = _count(layer["non_simple_line_count"])
        if non_simple > counts[name]:
            raise ValueError("invalid QA count")
        summary[name] = {"feature_count": counts[name], "non_simple_line_count": non_simple}
    return {"layer_count": len(counts), "total_layer_rows": sum(counts.values()),
            "geometry_layers": summary}


def municipal_qa_candidate(*, municipality_code: str, delivery_id: str,
                           archive_bytes: bytes, expected_sha256: str,
                           expected_bytes: int, auditor: Callable[[Path], dict]) -> dict:
    """Bind a bounded, single-buffer QA rehearsal to the exact proposed package."""
    if (not re.fullmatch(r"[0-9]{4}", municipality_code)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", delivery_id)):
        raise ValueError("invalid delivery identity")
    if (type(archive_bytes) is not bytes or type(expected_bytes) is not int
            or not 0 < expected_bytes <= MAX_ZIP_BYTES
            or len(archive_bytes) != expected_bytes
            or hashlib.sha256(archive_bytes).hexdigest() != expected_sha256):
        raise ValueError("package pin mismatch")
    with tempfile.TemporaryDirectory(prefix="lm-qa-candidate-") as directory:
        path = Path(directory) / f"{municipality_code}.zip"
        path.write_bytes(archive_bytes)
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            if (not 1 <= len(members) <= 64
                    or sum(m.file_size for m in members) > MAX_EXPANDED_BYTES
                    or sum(not m.is_dir() and m.filename.lower().endswith(".gpkg") for m in members) != 1):
                raise ValueError("archive exceeds candidate limits or has ambiguous GeoPackage")
        summary = _check_audit(auditor(path))
        # Fail if the private QA copy changed. No source path is opened by this function.
        if path.is_symlink() or path.stat().st_size != expected_bytes or path.read_bytes() != archive_bytes:
            raise ValueError("QA copy changed during rehearsal")
    return {
        "status": "qa_candidate_only", "municipality_code": municipality_code,
        "package_sha256": expected_sha256, "package_bytes": expected_bytes,
        "qa": summary,
        "delivery_manifest_candidate": {
            "schema_version": 1, "delivery_id": delivery_id,
            "status": "qa_candidate_only", "complete": False,
            "packages": [{"file": f"packages/{municipality_code}.zip",
                          "sha256": expected_sha256, "bytes": expected_bytes}],
        },
        "azure_write_authorized": False, "pointer_activation_authorized": False,
        "national_release_authorized": False, "customer_publication_authorized": False,
    }
