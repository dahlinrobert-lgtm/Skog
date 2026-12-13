"""Offline-only synthetic versioned private property catalog store.

Local files model integrity and last-step activation; no cloud atomicity,
trusted provenance, rights authorization or real cadastral data.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from scripts.private_property_reference_catalog import build_catalog, lookup_catalog
from scripts.lantmateriet_inventory_envelope import (
    canonical_json, municipality_codes, validate_inventory_envelope,
)

_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_HEX = re.compile(r"^[0-9a-f]{64}$")


def _bytes(value):
    return canonical_json(value)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _write(path, raw):
    with path.open("wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _activate(pointer, value):
    fd, name = tempfile.mkstemp(prefix=".active.", suffix=".tmp", dir=pointer.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(_bytes(value))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, pointer)
    finally:
        Path(name).unlink(missing_ok=True)


class SyntheticIndexStore:
    """Immutable version directory with checksum-bound index and manifest."""

    def __init__(self, root):
        self.root = Path(root)

    def current(self):
        pointer = self.root / "active.json"
        if not pointer.exists():
            return None
        current = json.loads(pointer.read_bytes())
        if type(current) is not dict or set(current) != {"version_id", "manifest_sha256"}:
            raise ValueError("invalid active pointer")
        version = current["version_id"]
        if type(version) is not str or not _TOKEN.fullmatch(version):
            raise ValueError("invalid active version")
        if type(current["manifest_sha256"]) is not str or not _HEX.fullmatch(current["manifest_sha256"]):
            raise ValueError("invalid active checksum")
        folder = self.root / "versions" / version
        raw_manifest = (folder / "manifest.json").read_bytes()
        if _digest(raw_manifest) != current["manifest_sha256"]:
            raise ValueError("active manifest checksum mismatch")
        manifest = json.loads(raw_manifest)
        if (type(manifest) is not dict or manifest.get("version_id") != version
                or manifest.get("status") != "complete"
                or type(manifest.get("catalog_sha256")) is not str
                or not _HEX.fullmatch(manifest["catalog_sha256"])):
            raise ValueError("invalid active manifest")
        raw_catalog = (folder / "catalog.json").read_bytes()
        if _digest(raw_catalog) != manifest["catalog_sha256"]:
            raise ValueError("active catalog checksum mismatch")
        catalog = json.loads(raw_catalog)
        self._validate_bound(catalog, manifest["release"], manifest["inventory_envelope"])
        if catalog["packages"] != manifest["packages"] or catalog["source_row_count"] != manifest["source_row_count"]:
            raise ValueError("active catalog census mismatch")
        return {"manifest": manifest, "catalog": catalog}

    @staticmethod
    def _validate_bound(catalog, release, envelope):
        valid = validate_inventory_envelope(envelope)
        expected = municipality_codes(valid)
        if type(release) is not dict or release.get("status") != "complete":
            raise ValueError("release incomplete")
        if (release.get("source_inventory") != valid
                or release.get("source_inventory_sha256") != valid["inventory_sha256"]):
            raise ValueError("release inventory mismatch")
        members = release.get("members")
        if (type(members) is not list or [m.get("municipality_code") for m in members
                if type(m) is dict] != expected or len(members) != len(expected)):
            raise ValueError("release membership mismatch")
        if type(catalog) is not dict or catalog.get("synthetic") is not True:
            raise ValueError("synthetic catalog only")
        if set(catalog.get("packages", {})) != set(expected):
            raise ValueError("catalog package scope mismatch")
        total = 0
        for member in members:
            code = member["municipality_code"]
            pkg = catalog["packages"][code]
            if pkg.get("archive_sha256") != member.get("source_sha256"):
                raise ValueError("catalog source hash mismatch")
            if type(pkg.get("source_row_count")) is not int or pkg["source_row_count"] < 0:
                raise ValueError("invalid package census")
            total += pkg["source_row_count"]
        if total != catalog.get("source_row_count"):
            raise ValueError("catalog row census mismatch")
        representations = [r for records in catalog.get("references", {}).values() for r in records]
        representations.extend(catalog.get("unresolved", []))
        if len(representations) != total:
            raise ValueError("catalog representation census mismatch")
        by_code = {code:0 for code in expected}
        seen = set()
        for row in representations:
            s = row["source"]
            code = s["package_municipality_code"]
            key = (code,s["archive_sha256"],s["layer"],s["fid"])
            if code not in by_code or s["archive_sha256"] != catalog["packages"][code]["archive_sha256"] or key in seen:
                raise ValueError("catalog provenance mismatch")
            seen.add(key)
            by_code[code] += 1
        if any(by_code[code] != catalog["packages"][code]["source_row_count"] for code in expected):
            raise ValueError("catalog per-package census mismatch")

    def publish(self, *, version_id, packages, release, inventory_envelope):
        if type(version_id) is not str or not _TOKEN.fullmatch(version_id):
            raise ValueError("invalid version_id")
        # Always verify preexisting active bytes before new staging or pointer update.
        self.current()
        catalog = build_catalog(packages)
        self._validate_bound(catalog, release, inventory_envelope)
        manifest = {
            "version_id": version_id, "status": "complete",
            "release": release, "inventory_envelope": validate_inventory_envelope(inventory_envelope),
            "source_row_count":catalog["source_row_count"], "packages":catalog["packages"],
            "catalog_sha256": _digest(_bytes(catalog)), "customer_publication":False,
            "source_attested":False,
        }
        raw_manifest, raw_catalog = _bytes(manifest), _bytes(catalog)
        versions = self.root / "versions"
        versions.mkdir(parents=True,exist_ok=True)
        final = versions / version_id
        if final.exists():
            if ((final / "manifest.json").read_bytes() != raw_manifest
                    or (final / "catalog.json").read_bytes() != raw_catalog):
                raise ValueError("version id reused with different content")
        else:
            stage = Path(tempfile.mkdtemp(prefix=f".{version_id}.",dir=versions))
            try:
                _write(stage / "catalog.json",raw_catalog)
                _write(stage / "manifest.json",raw_manifest)
                os.rename(stage,final)
            finally:
                if stage.exists():
                    shutil.rmtree(stage)
        _activate(self.root / "active.json",{
            "version_id":version_id,"manifest_sha256":_digest(raw_manifest)})
        return manifest

    def search_current(self, designation):
        active = self.current()
        if active is None:
            return {"status":"blocked","reason":"no_active_version",
                    "customer_publication":False}
        result = lookup_catalog(active["catalog"],designation)
        return {**result,"active_version_id":active["manifest"]["version_id"],
                "source_attested":False, "customer_publication":False}
