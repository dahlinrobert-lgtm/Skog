"""Generate small SQLite GeoPackage fixtures entirely offline."""
import io
import sqlite3
import struct
import unittest
import zipfile
from unittest.mock import patch

from scripts import sgu_mineral_rights_gpkg_contract as contract

WGS84 = ('GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,'
         '298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]]')
SWEREF99 = ('PROJCS["SWEREF99 TM",GEOGCS["SWEREF99",DATUM["SWEREF99",'
            'SPHEROID["GRS 1980",6378137,298.257222101]],PRIMEM["Greenwich",0],'
            'UNIT["degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],'
            'PARAMETER["latitude_of_origin",0],PARAMETER["central_meridian",15],'
            'PARAMETER["scale_factor",0.9996],PARAMETER["false_easting",500000],'
            'PARAMETER["false_northing",0],UNIT["metre",1]]')


def polygon():
    points = [(500000, 7000000), (500010, 7000000), (500010, 7000010),
              (500000, 7000010), (500000, 7000000)]
    return (b"GP\x00\x01" + struct.pack("<iBIII", 3006, 1, 3, 1, 5)
            + b"".join(struct.pack("<dd", *p) for p in points))


def make_db(mutate=None):
    con = sqlite3.connect(":memory:")
    try:
        con.execute("PRAGMA application_id=1196444487")  # GPKG
        con.execute("PRAGMA user_version=10300")
        for ddl in contract.DDL.values():
            con.execute(ddl)
        con.executemany("INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)", [
            ("undefined Cartesian", -1, "NONE", -1, "undefined", ""),
            ("undefined geographic", 0, "NONE", 0, "undefined", ""),
            ("WGS 84", 4326, "EPSG", 4326, WGS84, ""),
            ("SWEREF99 TM", 3006, "EPSG", 3006, SWEREF99, ""),
        ])
        for i, (name, dates) in enumerate(contract.LAYERS.items()):
            con.execute("INSERT INTO gpkg_contents VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (name, "features", name, "", "2026-01-01T00:00:00.000Z",
                         None, None, None, None, 3006))
            con.execute("INSERT INTO gpkg_geometry_columns VALUES (?,?,?,?,?,?)",
                        (name, "geom", "POLYGON", 3006, 0, 0))
            # Deliberately include a zero-count layer.
            for j in range(i):
                values = (j + 1, f"fixture-{i}-{j}", *("2026-01-01" for _ in dates), polygon())
                con.execute(f"INSERT INTO {name} VALUES ({','.join('?' for _ in values)})",
                            values)
        if mutate:
            mutate(con)
        con.commit()
        return con.serialize()
    finally:
        con.close()


def package(db, compression=zipfile.ZIP_DEFLATED, extra=False, comment=False):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=compression) as z:
        info = zipfile.ZipInfo("mineralrattigheter.gpkg")
        info.compress_type = compression
        if extra:
            info.extra = b"\x99\x99\x01\x00x"
        z.writestr(info, db)
        z.writestr("guide.pdf", b"fixture guide")
        if comment:
            z.comment = b"not allowed"
    return out.getvalue()


class GpkgContract(unittest.TestCase):
    def assert_hold(self, data, reason=None):
        receipt = contract.rehearse_gpkg_package(data)
        self.assertEqual(receipt["result"], "HOLD", receipt)
        if reason:
            self.assertEqual(receipt["reason"], reason)
        self.assertEqual(receipt["synthetic_counts"], {})
        self.assertTrue(all(receipt[k] is False for k in ("download_authorized",
            "source_activation", "publication_authorized", "baseline_authorized")))

    def test_synthetic_sqlite_geopackage_counts(self):
        for method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            receipt = contract.rehearse_gpkg_package(package(make_db(), method))
            self.assertEqual(receipt, {
                "result": "PASS", "reason": "synthetic_gpkg_profile_only",
                "synthetic_counts": dict(zip(contract.LAYERS, range(4))),
                "download_authorized": False, "source_activation": False,
                "publication_authorized": False, "baseline_authorized": False})

    def test_no_header_only_database(self):
        data = b"SQLite format 3\x00" + bytes(52) + b"GPKG" + bytes(28)
        self.assert_hold(package(data), "gpkg_header")

    def test_schema_mutation(self):
        name = next(iter(contract.LAYERS))
        for sql in (f"ALTER TABLE {name} ADD COLUMN owners TEXT",
                    f"CREATE VIEW shadow AS SELECT * FROM {name}",
                    f"CREATE TRIGGER mutate AFTER INSERT ON {name} BEGIN SELECT 1; END",
                    f"CREATE INDEX extra_index ON {name}(permitid)"):
            with self.subTest(sql=sql):
                self.assert_hold(package(make_db(lambda c: c.execute(sql))),
                                 "gpkg_fixture_schema")

    def test_wrong_crs(self):
        self.assert_hold(package(make_db(lambda c: c.execute(
            "UPDATE gpkg_spatial_ref_sys SET organization='OTHER' WHERE srs_id=3006"))),
            "gpkg_crs_metadata")

    def test_missing_layer_metadata(self):
        self.assert_hold(package(make_db(lambda c: c.execute(
            "DELETE FROM gpkg_geometry_columns WHERE table_name=?",
            (next(iter(contract.LAYERS)),)))), "gpkg_geometry_metadata")

    def test_wrong_layer_crs(self):
        self.assert_hold(package(make_db(lambda c: c.execute(
            "UPDATE gpkg_geometry_columns SET srs_id=4326"))), "gpkg_geometry_metadata")
        self.assert_hold(package(make_db(lambda c: c.execute(
            "UPDATE gpkg_contents SET srs_id=4326"))), "gpkg_layer_scope")

    def test_foreign_key(self):
        self.assert_hold(package(make_db(lambda c: c.execute(
            "UPDATE gpkg_geometry_columns SET srs_id=9999"))), "gpkg_foreign_keys")

    def test_page_extent(self):
        db = make_db()
        self.assert_hold(package(db + b"x"), "gpkg_page_extent")

    def test_corrupted_page(self):
        db = bytearray(make_db())
        # First b-tree page header after SQLite database header.
        db[100] = 0xff
        self.assert_hold(package(bytes(db)))

    def test_synthetic_count_cap(self):
        with patch.object(contract, "MAX_FEATURES", 5):
            self.assert_hold(package(make_db()), "gpkg_fixture_count_bound")

    def test_vm_progress_cap(self):
        with patch.object(contract, "MAX_PROGRESS_CALLBACKS", 0), \
                patch.object(contract, "PROGRESS_INTERVAL", 1):
            self.assert_hold(package(make_db()), "invalid_fixture_or_runtime")

    def test_sql_authorizer_denies_feature_values_and_mutations(self):
        con = sqlite3.connect(":memory:")
        try:
            con.deserialize(make_db())
            con.set_authorizer(contract._authorize)
            name = next(iter(contract.LAYERS))
            self.assertEqual(con.execute(f"SELECT count(*) FROM {name}").fetchone(), (0,))
            for sql in (f"SELECT permitid FROM {name}", f"SELECT geom FROM {name}",
                        f"DELETE FROM {name}", "ATTACH DATABASE ':memory:' AS other",
                        "PRAGMA query_only=OFF", "SELECT random()",
                        "CREATE TEMP TABLE extra (a INTEGER)"):
                with self.subTest(sql=sql), self.assertRaises(sqlite3.DatabaseError):
                    con.execute(sql)
        finally:
            con.close()

    def test_zip_extra_comment_and_truncation(self):
        self.assert_hold(package(make_db(), extra=True), "zip_central_profile")
        self.assert_hold(package(make_db(), comment=True), "zip_directory")
        self.assert_hold(package(make_db())[:-1], "zip_directory")

    def test_local_header_disagreement(self):
        data = bytearray(package(make_db()))
        data[14] ^= 1  # local CRC differs from central directory
        self.assert_hold(bytes(data), "zip_local_mismatch")

    def test_zip_gap_and_duplicate_offset(self):
        data = bytearray(package(make_db()))
        # Force two members to claim offset zero.
        central = struct.unpack_from("<I", data, len(data) - 6)[0]
        nlen = struct.unpack_from("<H", data, central + 28)[0]
        second = central + 46 + nlen
        struct.pack_into("<I", data, second + 42, 0)
        self.assert_hold(bytes(data), "zip_topology")

    def test_zip_deflate_trailing_data(self):
        # Insert a byte after the raw deflate stream, then reconcile metadata.
        data = bytearray(package(make_db()))
        packed = struct.unpack_from("<I", data, 18)[0]
        nlen = struct.unpack_from("<H", data, 26)[0]
        end = 30 + nlen + packed
        data[end:end] = b"x"
        struct.pack_into("<I", data, 18, packed + 1)
        central = struct.unpack_from("<I", data, len(data) - 6)[0] + 1
        struct.pack_into("<I", data, len(data) - 6, central)
        struct.pack_into("<I", data, central + 20, packed + 1)
        second = central + 46 + nlen
        old_offset = struct.unpack_from("<I", data, second + 42)[0]
        struct.pack_into("<I", data, second + 42, old_offset + 1)
        self.assert_hold(bytes(data), "zip_deflate_boundary")

    def test_fixture_size_bound(self):
        with patch.object(contract, "MAX_FIXTURE_BYTES", 100):
            self.assert_hold(package(make_db()), "zip_fixture_bound")


if __name__ == "__main__":
    unittest.main()
