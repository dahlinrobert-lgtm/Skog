"""Domain-separated private geometry replay commitment; no serving approval."""
import hashlib
import json
import re
from .harvest_quarantine_contract import validate_partition

VERSION = "harvest-replay-commitment/v1"
HEX64 = re.compile(r"[0-9a-f]{64}\Z")

def commitment(envelope):
    """Return only a digest, never the underlying private IDs or WKB digests."""
    try:
        rows = [tuple(row) for row in envelope["private_dispositions"]]
        geometries = [tuple(pair) for pair in envelope["private_geometry_digests"]]
        if any(len(row) != 3 for row in rows) or any(len(pair) != 2 for pair in geometries):
            raise ValueError("invalid rows")
        projected = [ident for ident, status, reason in rows if status == "projected" and reason is None]
        quarantined = [(ident, reason) for ident, status, reason in rows if status == "quarantined"]
        if len(projected) + len(quarantined) != len(rows):
            raise ValueError("invalid dispositions")
        partition = validate_partition(
            [ident for ident, status, reason in rows], projected, quarantined)
        if partition != envelope["partition"]:
            raise ValueError("partition mismatch")
        if sorted(projected) != sorted(ident for ident, digest in geometries):
            raise ValueError("digest coverage mismatch")
        if not all(isinstance(digest, str) and HEX64.fullmatch(digest) for _, digest in geometries):
            raise ValueError("invalid digest")
        if not isinstance(envelope["source_sha256"], str) or not HEX64.fullmatch(envelope["source_sha256"]):
            raise ValueError("invalid source")
        if not isinstance(envelope["snapshot_id"], str) or not envelope["snapshot_id"]:
            raise ValueError("invalid snapshot")
        metadata = {k: envelope[k] for k in ("snapshot_id", "source_sha256",
            "projection_version", "diagnostic_version", "partition_version",
            "geometry_binding_version", "runtime")}
        if not all(isinstance(metadata[k], str) and metadata[k] for k in
                   ("projection_version", "diagnostic_version", "partition_version", "geometry_binding_version")):
            raise ValueError("invalid versions")
        if not isinstance(metadata["runtime"], dict) or set(metadata["runtime"]) != {"shapely", "geos", "pyproj", "proj"}:
            raise ValueError("invalid runtime")
        if not all(isinstance(v, str) and v for v in metadata["runtime"].values()):
            raise ValueError("invalid runtime values")
        payload = {
            "domain": VERSION,
            "metadata": metadata,
            "dispositions": sorted(rows),
            "projected_geometry_sha256": sorted(geometries),
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
    except Exception:
        raise ValueError("invalid private replay commitment state") from None
    return hashlib.sha256(encoded).hexdigest()
