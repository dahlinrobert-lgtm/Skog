"""Inert synthetic ZIP readback checker. No actual artifact, I/O or extraction.

This contract deliberately accepts a narrow synthetic single-disk ZIP shape.
It is not a GitHub artifact compatibility or authenticity attestation.
"""
import hashlib
import io
import stat
import struct
import zipfile
import zlib

SCHEMA = "pm035-private-synthetic-archive-v1"
MAX_OVERHEAD = 64 * 1024
CUSTODY_PIN = "2003b9051f172f084db5091839ceb24dbbba16215884e115fe107574ee308262"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def review_archive(custody, raw, declaration, packet):
    """Compare synthetic archive bytes with a declared envelope and member receipt.

    The caller supplies the previously reviewed custody module; tests load its
    exact pinned bytes. Nothing here retrieves archives or receives real data.
    """
    require(type(declaration) is dict and set(declaration) == {
        "schema", "kind", "visibility", "archive_bytes", "archive_sha256",
        "artifact_id", "run_id"}, "archive envelope")
    require(declaration["schema"] == SCHEMA and
            declaration["kind"] == "SYNTHETIC_ONLY" and
            declaration["visibility"] == "PRIVATE_DECLARED" and
            declaration["artifact_id"] == "SYNTHETIC-ARTIFACT-001" and
            declaration["run_id"] == "SYNTHETIC-RUN-001", "synthetic scope")
    require(type(raw) is bytes and 22 <= len(raw) <= custody.MAX_TOTAL + MAX_OVERHEAD,
            "archive size")
    require(type(declaration["archive_bytes"]) is int and
            declaration["archive_bytes"] == len(raw) and
            declaration["archive_sha256"] == sha(raw), "archive receipt")
    # Standard non-ZIP64, single disk, no comment, prefix or trailing bytes.
    require(raw[-22:-18] == b"PK\x05\x06" and
            raw[:4] in (b"PK\x03\x04", b"PK\x05\x06"), "archive framing")
    sig, disk, start_disk, disk_count, count, central_size, central_offset, comment = \
        struct.unpack("<4s4H2LH", raw[-22:])
    require(disk == start_disk == comment == 0 and disk_count == count and
            count <= len(custody.LIMITS) and
            central_offset + central_size == len(raw) - 22,
            "central directory bounds")
    if count == 0:
        require(central_size == central_offset == 0, "empty archive framing")
    contents = {}
    total = 0
    try:
        with zipfile.ZipFile(io.BytesIO(raw), "r") as archive:
            members = archive.infolist()
            require(len(members) == count and not archive.comment, "member count")
            if members:
                require(min(x.header_offset for x in members) == 0, "archive prefix")
            # Full inventory before any member body is read.
            names = set()
            offsets = set()
            for item in members:
                name = item.filename
                require(item.orig_filename == name and name in custody.LIMITS
                        and name not in names and not item.is_dir(), "member roster")
                require(item.header_offset not in offsets and
                        0 <= item.header_offset < central_offset, "member offset")
                names.add(name)
                offsets.add(item.header_offset)
                mode = stat.S_IFMT(item.external_attr >> 16)
                require(mode in (0, stat.S_IFREG) and not (item.external_attr & 0x10),
                        "member not regular")
                # No encrypted entries, ambiguous features, ZIP64 or extensions.
                require(item.flag_bits & ~0x800 == 0 and
                        item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        and not item.extra and not item.comment, "member feature")
                require(0 < item.file_size <= custody.LIMITS[name] and
                        0 < item.compress_size <= len(raw), "member size")
                total += item.file_size
                require(total <= custody.MAX_TOTAL, "expanded size")
            for item in members:
                with archive.open(item, "r") as stream:
                    body = stream.read(item.file_size + 1)
                    require(len(body) == item.file_size and not stream.read(1),
                            "expanded body length")
                contents[item.filename] = body
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError,
            OSError, zlib.error) as error:
        raise ValueError("archive invalid") from None
    reviewed = custody.review_synthetic(packet, contents)
    # No artifact ID, path, digest, member name or original bytes in this output.
    return {"archive_state": "SYNTHETIC_BYTE_READBACK_MATCH",
            "member_state": reviewed["state"],
            "present_count": reviewed["present_count"],
            "expected_count": reviewed["expected_count"],
            "actual_artifact_readback_verified": False, **custody.hold()}
