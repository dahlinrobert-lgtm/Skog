"""F1R-A3 read-only file evidence stage. No signature trust decision or CLI."""
import ctypes
import hashlib
import ntpath
import os
import re
import struct
from contextlib import contextmanager

from authenticode_policy import MAX_BYTES, Hold, require, sha

CHUNK = 65536
MAX_CERT_TABLE = 4 * 1024 * 1024


def checked_path(path):
    """Conservative local drive path; reject device, relative and stream aliases."""
    require(type(path) is str and re.fullmatch(r"[A-Za-z]:\\[^\x00-\x1f]*", path),
            "path")
    require("/" not in path and len(path) <= 240, "path")
    for item in path[3:].split("\\"):
        require(item not in ("", ".", "..") and not item.endswith((" ", "."))
                and not any(c in item for c in ':*?<>|"'), "path")
        require(not re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",
                                 item.split(".")[0]), "path")
    return path


def certificate_table(data):
    """Conservative PE census, not CMS parsing or Authenticode validation."""
    def unpack(fmt, offset):
        require(0 <= offset <= len(data) - struct.calcsize(fmt), "pe_bounds")
        return struct.unpack_from(fmt, data, offset)

    require(len(data) >= 64 and data[:2] == b"MZ", "dos_header")
    pe, = unpack("<I", 60)
    require(pe >= 64 and data[pe:pe+4] == b"PE\0\0", "pe_header")
    sections, = unpack("<H", pe+6)
    opt_size, = unpack("<H", pe+20)
    opt = pe+24
    require(0 < sections <= 96 and opt + opt_size + sections*40 <= len(data),
            "pe_bounds")
    magic, = unpack("<H", opt)
    require(magic in (0x10b, 0x20b), "pe_magic")
    directory = 96 if magic == 0x10b else 112
    require(opt_size >= directory + 5*8, "optional_header")
    count, = unpack("<I", opt+directory-4)
    require(count >= 5 and directory + 8*count <= opt_size, "directory_count")
    headers_size, = unpack("<I", opt+60)
    require(opt+opt_size+sections*40 <= headers_size <= len(data), "header_size")
    start, size = unpack("<II", opt+directory+4*8)
    require(start and size and start % 8 == 0 and size % 8 == 0, "certificate_table")
    require(8 < size <= MAX_CERT_TABLE and headers_size <= start <= len(data)-size
            and start+size == len(data), "certificate_bounds")
    for i in range(sections):
        length, offset = unpack("<II", opt+opt_size+40*i+16)
        require(not length or (headers_size <= offset <= start-length), "section_overlap")
    length, revision, kind = unpack("<IHH", start)
    require(8 < length <= size and (length+7)//8*8 == size, "certificate_count")
    require(revision == 0x0200 and kind == 2, "certificate_type")
    require(not any(data[start+length:start+size]), "certificate_padding")
    return {"table_entries": 1, "certificate_bytes": length-8,
            "cms_sha256": hashlib.sha256(data[start+8:start+length]).hexdigest(),
            "nested_signatures": "unknown", "catalog_status": "unknown"}


def snapshot(handle, expected_bytes):
    identity = handle.identity()
    require(type(identity) is tuple and len(identity) == 4 and
            all(type(n) is int and n >= 0 for n in identity), "file_identity")
    require(identity[2] == expected_bytes and identity[3] == 1, "file_size_or_links")
    handle.seek(0)
    chunks = []
    remaining = expected_bytes
    while remaining:
        block = handle.read(min(CHUNK, remaining))
        require(type(block) is bytes and 0 < len(block) <= min(CHUNK, remaining), "read")
        chunks.append(block)
        remaining -= len(block)
    require(handle.read(1) == b"", "excess_bytes")
    require(handle.identity() == identity, "file_changed")
    data = b"".join(chunks)
    return identity, hashlib.sha256(data).hexdigest(), data


def inspect(path, *, expected_sha256, expected_bytes, opener=None):
    """Only file observation. Native opener is default; injectable for fixtures."""
    result = dict(decision="HOLD", file_observed=False, native_trust_called=False,
                  signature_verified=False, provenance_verified=False, acquisition_allowed=False,
                  installation_allowed=False, google_requests_allowed=False,
                  browser_execution_allowed=False)
    try:
        checked_path(path)
        sha(expected_sha256)
        require(type(expected_bytes) is int and 0 < expected_bytes <= MAX_BYTES, "size")
        with (windows_reader if opener is None else opener)(path) as handle:
            before, first_hash, data = snapshot(handle, expected_bytes)
            require(first_hash == expected_sha256, "file_pin")
            table = certificate_table(data)
            del data
            after, second_hash, data = snapshot(handle, expected_bytes)
            require(before == after and first_hash == second_hash, "file_changed")
        result.update(file_observed=True, file_sha256=first_hash, file_bytes=expected_bytes,
                      identity_sha256=hashlib.sha256(struct.pack("<4Q", *before)).hexdigest(),
                      certificate_table=table, reason="file_observation_only")
    except (Hold, OSError, ValueError, OverflowError, struct.error) as exc:
        # Never disclose paths or raw system errors.
        result["reason"] = str(exc) if isinstance(exc, Hold) else "file_observation_failed"
    return result


@contextmanager
def windows_reader(path):
    """Windows-only candidate backend; actual execution not yet reviewed or exercised."""
    require(os.name == "nt", "windows_required")
    from ctypes import wintypes as w
    import msvcrt

    checked_path(path)
    k = ctypes.WinDLL("kernel32.dll", use_last_error=True, winmode=0x800)

    class Info(ctypes.Structure):
        _fields_ = [("attributes", w.DWORD), ("created", w.FILETIME),
                    ("accessed", w.FILETIME), ("written", w.FILETIME),
                    ("volume", w.DWORD), ("size_high", w.DWORD),
                    ("size_low", w.DWORD), ("links", w.DWORD),
                    ("index_high", w.DWORD), ("index_low", w.DWORD)]

    def bind(name, args, restype):
        fn = getattr(k, name)
        fn.argtypes, fn.restype = args, restype
        return fn

    drive = bind("GetDriveTypeW", [w.LPCWSTR], w.UINT)
    attributes = bind("GetFileAttributesW", [w.LPCWSTR], w.DWORD)
    create = bind("CreateFileW", [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID,
                                w.DWORD, w.DWORD, w.HANDLE], w.HANDLE)
    close = bind("CloseHandle", [w.HANDLE], w.BOOL)
    info = bind("GetFileInformationByHandle", [w.HANDLE, ctypes.POINTER(Info)], w.BOOL)
    file_type = bind("GetFileType", [w.HANDLE], w.DWORD)
    final_path = bind("GetFinalPathNameByHandleW", [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD],
                      w.DWORD)

    def verify_path():
        require(drive(path[:3]) == 3, "fixed_drive_required")
        current = path[:3]
        parts = path[3:].split("\\")
        for i, part in enumerate(parts):
            current = ntpath.join(current, part)
            attr = attributes(current)
            require(attr != 0xffffffff and not attr & 0x400, "reparse_or_missing")
            require(bool(attr & 0x10) == (i < len(parts)-1), "file_type")

    verify_path()
    # Read-only, share read alone (no write/delete sharing), OPEN_EXISTING,
    # open final reparse itself rather than resolving it.
    raw = create(path, 0x80000000, 1, None, 3, 0x00200000, None)
    require(raw not in (None, ctypes.c_void_p(-1).value), "open_failed")
    fd = None
    try:
        require(file_type(raw) == 1, "disk_file_required")

        def identity():
            verify_path()
            buf = ctypes.create_unicode_buffer(512)
            n = final_path(raw, buf, len(buf), 0)
            require(0 < n < len(buf) and buf.value.lower() == ("\\\\?\\"+path).lower(),
                    "final_path")
            metadata = Info()
            require(info(raw, ctypes.byref(metadata)) and not metadata.attributes & 0x410,
                    "handle_info")
            index = (metadata.index_high << 32) | metadata.index_low
            require(index != 0 and metadata.links == 1, "file_identity")
            return (metadata.volume, index, (metadata.size_high << 32) | metadata.size_low,
                    metadata.links)

        identity()
        fd = msvcrt.open_osfhandle(raw, os.O_RDONLY | os.O_BINARY)
        try:
            stream = os.fdopen(fd, "rb", buffering=0)
        except BaseException:
            os.close(fd)
            raise
        with stream:
            class Reader:
                seek = staticmethod(stream.seek)
                read = staticmethod(stream.read)
            reader = Reader()
            reader.identity = identity
            yield reader
    finally:
        if fd is None:
            close(raw)
