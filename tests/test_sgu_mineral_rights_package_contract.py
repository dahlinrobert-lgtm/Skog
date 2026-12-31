"""Synthetic fixture-only ZIP contract verification."""
import io
import stat
import struct
import unittest
import warnings
import zipfile
from unittest.mock import patch

from scripts import sgu_mineral_rights_package_contract as contract


def header():
    # Deliberately NOT a usable SQLite database.
    return b"SQLite format 3\x00" + bytes(52) + b"GPKG" + bytes(28)


def pack(entries, method=zipfile.ZIP_STORED):
    out = io.BytesIO()
    with warnings.catch_warnings(), zipfile.ZipFile(out, "w", method) as archive:
        warnings.simplefilter("ignore", UserWarning)
        for name, body in entries:
            archive.writestr(name, body)
    return out.getvalue()


class PackageContract(unittest.TestCase):
    def assert_hold(self, data, reason=None):
        receipt = contract.rehearse_package(data)
        self.assertEqual(receipt["result"], "HOLD")
        if reason:
            self.assertEqual(receipt["reason"], reason)
        self.assertEqual(receipt["members"], 0)
        self.assertEqual(receipt["uncompressed_bytes"], 0)
        for field in ("download_authorized", "source_activation", "publication_authorized"):
            self.assertIs(receipt[field], False)

    def test_valid_synthetic_envelope(self):
        for method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            receipt = contract.rehearse_package(pack([
                (contract.GPKG, header()), ("guide.pdf", b"fixture")], method))
            self.assertEqual(receipt, dict(result="PASS", reason="synthetic_envelope_only",
                members=2, uncompressed_bytes=107, download_authorized=False,
                source_activation=False, publication_authorized=False))

    def test_compressed_bound(self):
        for data in (b"", bytearray(b"PK"), bytes(contract.MAX_COMPRESSED + 1)):
            self.assert_hold(data, "compressed_bound")

    def test_truncation_and_magic(self):
        blob = pack([(contract.GPKG, header())])
        self.assert_hold(blob[:-15], "invalid_archive")
        self.assert_hold(b"not zip", "zip_signature")

    def test_path_escape_and_reserved_names(self):
        for name in ("../a.pdf", "/a.pdf", "dir/a.pdf", r"dir\a.pdf",
                     "C:a.pdf", "NUL.pdf", "a..b.pdf", "COM1.pdf"):
            with self.subTest(name=name):
                self.assert_hold(pack([(contract.GPKG, header()), (name, b"x")]),
                                 "member_path")

    def test_nul_name(self):
        data = pack([(contract.GPKG, header()), ("bad.pdf", b"x")])
        self.assert_hold(data.replace(b"bad.pdf", b"b\x00d.pdf"), "member_path")

    def test_duplicate_casefold(self):
        for name in ("guide.pdf", "Guide.PDF"):
            self.assert_hold(pack([(contract.GPKG, header()), ("guide.pdf", b"x"),
                                   (name, b"y")]), "duplicate_member")

    def test_special_file(self):
        item = zipfile.ZipInfo("link.pdf")
        item.create_system = 3
        item.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.assert_hold(pack([(contract.GPKG, header()), (item, b"x")]), "member_type")

    def test_missing_or_unexpected_member(self):
        self.assert_hold(pack([("guide.pdf", b"x")]), "missing_gpkg")
        for name in ("other.gpkg", "nested.zip", "run.py"):
            self.assert_hold(pack([(contract.GPKG, header()), (name, b"x")]), "unexpected_member")

    def test_header_not_database(self):
        self.assert_hold(pack([(contract.GPKG, b"SQLite format 3\x00")]), "gpkg_header")
        self.assert_hold(pack([(contract.GPKG, header().replace(b"GPKG", b"NOPE"))]),
                         "gpkg_header")

    def test_limits(self):
        data = pack([(contract.GPKG, header()), ("guide.pdf", b"x")])
        for attr, cap, reason in (("MAX_MEMBERS", 1, "member_count"),
                                  ("MAX_MEMBER", 99, "member_size"),
                                  ("MAX_UNCOMPRESSED", 100, "aggregate_size")):
            with patch.object(contract, attr, cap):
                self.assert_hold(data, reason)
        self.assert_hold(pack([(contract.GPKG, header()), ("guide.pdf", b"x" * 100000)],
                              zipfile.ZIP_DEFLATED), "member_ratio")

    def test_bad_crc(self):
        data = pack([(contract.GPKG, header()), ("guide.pdf", b"fixture")])
        self.assert_hold(data.replace(b"fixture", b"fiXture"), "invalid_archive")

    def test_encrypted_flag_or_unsupported_method(self):
        data = pack([(contract.GPKG, header())])
        central = data.index(b"PK\x01\x02")
        for offset, value in ((8, 1), (10, 99)):
            changed = bytearray(data)
            struct.pack_into("<H", changed, central + offset, value)
            self.assert_hold(bytes(changed), "compression_or_flags")

    def test_empty_member(self):
        self.assert_hold(pack([(contract.GPKG, header()), ("guide.pdf", b"")]), "member_size")


if __name__ == "__main__":
    unittest.main()
