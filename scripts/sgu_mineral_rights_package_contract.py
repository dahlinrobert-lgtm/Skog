"""MRR-004a: inert ZIP envelope rehearsal, not a live package admission tool.

No file, network, extraction, database or publication API. Only synthetic bytes
are authorized in this phase. A PASS is not a valid or complete GeoPackage.
"""
import io
import re
import stat
import struct
import zipfile
import zlib

MIB = 1024 * 1024
MAX_COMPRESSED = 10 * MIB
MAX_UNCOMPRESSED = 128 * MIB
MAX_MEMBER = 128 * MIB
MAX_MEMBERS = 64
MAX_RATIO = 100
CHUNK = 64 * 1024
GPKG = "mineralrattigheter.gpkg"
# Ancillary extensions are rehearsal candidates, not an observed SGU inventory.
ANCILLARY = frozenset({"pdf", "txt", "qml", "sld", "lyr", "lyrx"})
ROOT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", re.ASCII)


class _Hold(ValueError):
    pass


def _require(condition, code):
    if not condition:
        raise _Hold(code)


def _receipt(result, reason, members=0, uncompressed=0):
    return dict(result=result, reason=reason, members=members,
                uncompressed_bytes=uncompressed, download_authorized=False,
                source_activation=False, publication_authorized=False)


def rehearse_package(data):
    """Bounded synthetic inspection; sanitized aggregate receipt only."""
    try:
        _require(type(data) is bytes and 0 < len(data) <= MAX_COMPRESSED,
                 "compressed_bound")
        _require(data.startswith(b"PK\x03\x04"), "zip_signature")
        with zipfile.ZipFile(io.BytesIO(data), "r") as archive:
            members = archive.infolist()
            _require(0 < len(members) <= MAX_MEMBERS, "member_count")
            seen = set()
            total = packed = 0
            gpkg_found = False
            for item in members:
                name = item.filename
                _require(item.orig_filename == name and ROOT_NAME.fullmatch(name)
                         and not name.endswith(".") and ".." not in name
                         and name.split(".")[0].upper() not in
                         {"CON", "PRN", "AUX", "NUL", *("COM" + str(i) for i in range(1, 10)),
                          *("LPT" + str(i) for i in range(1, 10))}, "member_path")
                key = name.casefold()
                _require(key not in seen, "duplicate_member")
                seen.add(key)
                _require(not item.is_dir() and not (item.external_attr & 0x10)
                         and stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG),
                         "member_type")
                _require(not (item.flag_bits & ~0x080E)
                         and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                         "compression_or_flags")
                _require(name == GPKG or name.rpartition(".")[2].lower() in ANCILLARY,
                         "unexpected_member")
                gpkg_found |= name == GPKG
                _require(0 < item.file_size <= MAX_MEMBER
                         and 0 < item.compress_size <= len(data), "member_size")
                _require(item.file_size <= MAX_RATIO * item.compress_size, "member_ratio")
                total += item.file_size
                packed += item.compress_size
                _require(total <= MAX_UNCOMPRESSED and packed <= len(data), "aggregate_size")
            _require(gpkg_found, "missing_gpkg")
            _require(total <= MAX_RATIO * packed, "aggregate_ratio")

            consumed = 0
            for item in members:
                count = 0
                header = b""
                crc = 0
                with archive.open(item, "r") as stream:
                    while True:
                        block = stream.read(CHUNK)
                        if not block:
                            break
                        count += len(block)
                        consumed += len(block)
                        _require(count <= item.file_size and consumed <= MAX_UNCOMPRESSED,
                                 "stream_bound")
                        crc = zlib.crc32(block, crc)
                        if item.filename == GPKG and len(header) < 100:
                            header += block[:100 - len(header)]
                _require(count == item.file_size and crc == item.CRC, "size_or_crc")
                if item.filename == GPKG:
                    _require(len(header) == 100 and header[:16] == b"SQLite format 3\x00"
                             and header[68:72] == b"GPKG", "gpkg_header")
            _require(consumed == total, "aggregate_stream_size")
            return _receipt("PASS", "synthetic_envelope_only", len(members), consumed)
    except _Hold as exc:
        return _receipt("HOLD", str(exc))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, EOFError, ValueError,
            RuntimeError, NotImplementedError, struct.error, zlib.error):
        return _receipt("HOLD", "invalid_archive")
