"""Bounded byte-only screening of two archived SCB annual GML candidates.

No XML parser, geometry interpretation, supplier calls, or native topology.
The lexical screen is not XML validation or security clearance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import stat

PINS = {
    2022: (19938255, "28a2a595815f0629adef989b5073ca07577ab550011b74c15451d09fe8feaeb8"),
    2025: (16184604, "a532caf52079c9d7a7ea08c181a16dfc0b16828c99b0ba44305ea587d7825b04"),
}
CHUNK = 1024 * 1024
PREFIX = b'<?xml version=\'1.0\' encoding="UTF-8" ?>\n<wfs:FeatureCollection'
BLOCK_MARKERS = (b"<!DOCTYPE", b"<!ENTITY", b"\x00")
TAIL = max(map(len, BLOCK_MARKERS)) - 1


class Blocked(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def screen(source, expected_bytes, expected_sha):
    """Scan exact bytes only; carry a tail so markers spanning chunks are seen."""
    digest = hashlib.sha256()
    total = 0
    prefix = b""
    previous = b""
    while total <= expected_bytes:
        data = source.read(min(CHUNK, expected_bytes + 1 - total))
        if not data:
            break
        total += len(data)
        require(total <= expected_bytes, "byte_length_mismatch")
        digest.update(data)
        prefix = (prefix + data[:len(PREFIX)])[:len(PREFIX)]
        window = (previous + data).upper()
        require(not any(marker in window for marker in BLOCK_MARKERS),
                "lexical_marker_blocked")
        previous = window[-TAIL:]
    require(total == expected_bytes, "byte_length_mismatch")
    require(digest.hexdigest() == expected_sha, "sha256_mismatch")
    require(prefix == PREFIX, "unexpected_byte_prefix")
    return {"bytes": total, "sha256": digest.hexdigest(),
            "observed_prefix_matches": True, "blocked_lexical_markers_found": False}


def review(directory):
    directory = Path(directory)
    require(directory.is_dir() and not directory.is_symlink(), "invalid_directory")
    reports = {}
    for year, (size, sha) in PINS.items():
        path = directory / f"Kommun_{year}.gml"
        before = path.lstat()
        require(stat.S_ISREG(before.st_mode) and before.st_size == size, "file_metadata_mismatch")
        with path.open("rb") as source:
            reports[str(year)] = screen(source, size, sha)
        after = path.lstat()
        require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns),
                "observed_file_metadata_changed")
    return {"status": "scb_2022_2025_byte_screen_complete", "files": reports,
            "xml_parsed": False, "xml_well_formed_verified": False,
            "external_entity_safety_verified": False, "schema_verified": False,
            "municipality_codes_verified": False, "geometry_values_read": False,
            "geometry_verified": False, "topology_verified": False,
            "historical_fitness_verified": False, "supplier_checksum_verified": False,
            "accepted_reference": False, "actual_selection_verified": False,
            "model_evaluation_authorized": False, "customer_publication": False,
            "network_requests": 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-offline-byte-screen", action="store_true")
    parser.add_argument("directory", nargs="?")
    args = parser.parse_args()
    if not args.confirm_offline_byte_screen:
        print(json.dumps({"status": "blocked", "reason": "confirmation_required"}))
        return 2
    try:
        require(args.directory, "directory_required")
        report = review(args.directory)
    except Blocked as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}))
        return 2
    except OSError:
        print(json.dumps({"status": "blocked", "reason": "local_file_error"}))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
