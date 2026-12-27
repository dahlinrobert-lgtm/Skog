"""Offline GD8a exact synthetic ZIP fixture; no I/O, extraction, or authority.

Only the independently pinned fixture is accepted. This is intentionally not
a validator for arbitrary ZIP files or evidence of provider enforcement.
"""
import hashlib
import io
import json
import zipfile

EXPECTED_SIZE = 640
EXPECTED_SHA256 = "10047c4a52f439aed352e556ca741a33471a78668d42b7a15418fba7c7f291ad"
PROBE_SHA256 = "40aff2e9d2d8922e47afd4648e6967497158785fbd1da870e7110266bf944880"
ENTRY_NAMES = ("manifest.json", "probe.bin")
ENTRY_SIZES = (166, 256)
FIXED_DATE = (1980, 1, 1, 0, 0, 0)


def _members():
    probe = bytes(range(256))
    manifest = json.dumps(
        {"schema": "skogssikt-gd8a-synthetic-1", "synthetic": True,
         "filename": "probe.bin", "size": len(probe), "sha256": PROBE_SHA256},
        sort_keys=True, separators=(",", ":"),
    ).encode("ascii")
    return (manifest, probe)


def build_fixture():
    """Deterministic stored members, fixed order, timestamp and permissions."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED,
                         allowZip64=False) as archive:
        for name, payload in zip(ENTRY_NAMES, _members()):
            info = zipfile.ZipInfo(name, date_time=FIXED_DATE)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, payload)
    result = output.getvalue()
    if len(result) != EXPECTED_SIZE or hashlib.sha256(result).hexdigest() != EXPECTED_SHA256:
        raise ValueError("fixture_pin_mismatch")
    return result


def assess_fixture(payload):
    """Check exact caller-received bytes before ZIP parsing, then fixed members."""
    result = {
        "decision": "HOLD", "reason": "invalid_payload",
        "byte_identity_verified": False, "archive_verified": False,
        "transport_verified": False, "file_read_authorized": False,
        "upload_authorized": False, "pilot_authorized": False,
        "publication_authorized": False,
    }
    if type(payload) is not bytes or len(payload) != EXPECTED_SIZE:
        return result
    if hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        result["reason"] = "fixture_pin_mismatch"
        return result
    result.update(byte_identity_verified=True, reason="archive_invalid")
    try:
        with zipfile.ZipFile(io.BytesIO(payload), "r", allowZip64=False) as archive:
            entries = archive.infolist()
            if archive.comment or tuple(i.filename for i in entries) != ENTRY_NAMES:
                return result
            for info, size, expected in zip(entries, ENTRY_SIZES, _members()):
                if (info.is_dir() or info.flag_bits != 0
                        or info.file_size != size or info.compress_size != size
                        or info.compress_type != zipfile.ZIP_STORED
                        or info.date_time != FIXED_DATE or info.create_system != 3
                        or info.external_attr != 0o100600 << 16
                        or info.extra or info.comment):
                    return result
                with archive.open(info, "r") as member:
                    received = member.read(size + 1)
                    if len(received) != size or received != expected:
                        return result
            # Verify CRCs while reading the exact fixed members above; no extract.
            if hashlib.sha256(_members()[1]).hexdigest() != PROBE_SHA256:
                return result
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile):
        return result
    result.update(archive_verified=True, reason="exact_synthetic_fixture")
    return result
