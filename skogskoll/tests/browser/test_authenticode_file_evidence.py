import hashlib
import io
import os
import struct
import unittest
from contextlib import contextmanager
from unittest.mock import patch

import authenticode_file_evidence as m


def fixture(pe32plus=True):
    data = bytearray(544)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, 64)
    data[64:68] = b"PE\0\0"
    struct.pack_into("<H", data, 70, 1)
    directory = 112 if pe32plus else 96
    opt_size = directory + 8*5
    struct.pack_into("<H", data, 84, opt_size)
    struct.pack_into("<H", data, 88, 0x20b if pe32plus else 0x10b)
    struct.pack_into("<I", data, 88+60, 320)
    struct.pack_into("<I", data, 88+directory-4, 5)
    struct.pack_into("<II", data, 88+directory+32, 512, 32)
    struct.pack_into("<II", data, 88+opt_size+16, 192, 320)
    struct.pack_into("<IHH", data, 512, 29, 0x200, 2)
    data[520:541] = b"x"*21
    return bytes(data)


class Reader(io.BytesIO):
    def __init__(self, data):
        super().__init__(data)
        self.token = (1, 2, len(data), 1)
        self.identity_calls = 0

    def identity(self):
        self.identity_calls += 1
        return self.token


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture()
        self.reader = Reader(self.data)
        self.closed = False
        self.open_calls = 0

    @contextmanager
    def opener(self, path):
        self.open_calls += 1
        try:
            yield self.reader
        finally:
            self.reader.close()
            self.closed = True

    def run_case(self, data=None, **kwargs):
        if data is not None:
            self.data = data
            self.reader = Reader(data)
        args = dict(expected_sha256=hashlib.sha256(self.data).hexdigest(),
                    expected_bytes=len(self.data), opener=self.opener)
        args.update(kwargs)
        r = m.inspect(r"C:\Skogssikt\test.exe", **args)
        self.assertEqual(r["decision"], "HOLD")
        for key in ("native_trust_called", "signature_verified", "provenance_verified",
                    "acquisition_allowed", "installation_allowed", "google_requests_allowed",
                    "browser_execution_allowed"):
            self.assertIs(r[key], False)
        return r

    def reject(self, reason, data=None, **kwargs):
        r = self.run_case(data, **kwargs)
        self.assertFalse(r["file_observed"])
        self.assertEqual(r["reason"], reason)
        if self.open_calls:
            self.assertTrue(self.closed)

    def test_pe32plus(self):
        r = self.run_case()
        self.assertTrue(r["file_observed"])
        self.assertTrue(self.closed)
        self.assertEqual(self.open_calls, 1)
        self.assertEqual(self.reader.identity_calls, 4)
        self.assertEqual(r["certificate_table"]["nested_signatures"], "unknown")
        self.assertEqual(r["certificate_table"]["catalog_status"], "unknown")

    def test_pe32(self):
        self.assertTrue(self.run_case(fixture(False))["file_observed"])

    def test_wrong_hash(self):
        self.reject("file_pin", expected_sha256="f"*64)

    def test_wrong_size(self):
        self.reject("file_size_or_links", expected_bytes=len(self.data)-1)

    def test_boolean_size(self):
        self.reject("size", expected_bytes=True)
        self.assertEqual(self.open_calls, 0)

    def test_oversize(self):
        self.reject("size", expected_bytes=m.MAX_BYTES+1)
        self.assertEqual(self.open_calls, 0)

    def test_hardlink(self):
        self.reader.token = (1, 2, len(self.data), 2)
        self.reject("file_size_or_links")

    def test_changed_identity(self):
        original = self.reader.identity
        self.reader.identity = lambda: (1, 3, len(self.data), 1) if self.reader.identity_calls >= 2 else original()
        self.reject("file_changed")

    def test_changed_bytes(self):
        reader = self.reader
        original = reader.identity
        def change():
            if reader.identity_calls == 2:
                reader.seek(400)
                reader.write(b"y")
            return original()
        reader.identity = change
        self.reject("file_changed")

    def test_excess_bytes(self):
        self.reader.write(b"x"*(len(self.data)+1))
        self.reject("excess_bytes")

    def test_short_read(self):
        self.reader.truncate(100)
        self.reject("read")

    def test_bad_dos(self):
        self.reject("dos_header", b"Z"+self.data[1:])

    def test_bad_pe(self):
        d = bytearray(self.data)
        struct.pack_into("<I", d, 60, 0xfffffff0)
        self.reject("pe_header", bytes(d))

    def test_no_table(self):
        d = bytearray(self.data)
        struct.pack_into("<II", d, 232, 0, 0)
        self.reject("certificate_table", bytes(d))

    def test_table_truncated(self):
        self.reject("certificate_bounds", self.data[:-1])

    def test_multiple_entries(self):
        d = bytearray(self.data)
        struct.pack_into("<I", d, 512, 16)
        self.reject("certificate_count", bytes(d))

    def test_nonzero_padding(self):
        self.reject("certificate_padding", self.data[:-1]+b"x")

    def test_wrong_certificate_type(self):
        d = bytearray(self.data)
        struct.pack_into("<H", d, 518, 1)
        self.reject("certificate_type", bytes(d))

    def test_section_overlaps_certificate(self):
        d = bytearray(self.data)
        struct.pack_into("<I", d, 88+152+16, 193)
        self.reject("section_overlap", bytes(d))

    def test_unsigned_overlay(self):
        self.reject("certificate_bounds", self.data+b"x")

    def test_paths_rejected_before_io(self):
        for path in (r"\\server\share\x.exe", r"C:relative.exe", r"C:\x.exe:ads",
                     r"C:\a\..\x.exe", r"\\?\C:\x.exe", r"C:\CON.exe", r"C:\x.exe."):
            with self.subTest(path=path):
                r = m.inspect(path, expected_sha256="a"*64, expected_bytes=1, opener=self.opener)
                self.assertEqual(r["reason"], "path")
        self.assertEqual(self.open_calls, 0)

    def test_native_fails_closed_outside_windows(self):
        with patch.object(m.os, "name", "posix"):
            r = m.inspect(r"C:\Skogssikt\test.exe", expected_sha256="a"*64, expected_bytes=1)
        self.assertEqual(r["reason"], "windows_required")

    def test_os_error_sanitized(self):
        @contextmanager
        def bad(path):
            raise OSError("private path")
            yield
        self.reject("file_observation_failed", opener=bad)


if __name__ == "__main__":
    unittest.main()
