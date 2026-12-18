import hashlib
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile

from scripts import sentinel_reference_boundary_2025 as b


def fixture(change=None):
    db = sqlite3.connect(":memory:")
    db.executescript("""
      PRAGMA application_id=1196444487;
      PRAGMA user_version=10400;
      CREATE TABLE gpkg_contents(table_name,data_type,srs_id);
      CREATE TABLE gpkg_geometry_columns(table_name,column_name,geometry_type_name,srs_id,z,m);
      CREATE TABLE gpkg_spatial_ref_sys(srs_id,organization,organization_coordsys_id);
      INSERT INTO gpkg_spatial_ref_sys VALUES(3006,'EPSG',3006);
      CREATE TABLE kommun(geometri MULTIPOLYGON,kommunkod,lanskod,beslutatnamn,referensdatumfran,referensdatumtill);
      CREATE TABLE lan(geometri MULTIPOLYGON,lanskod,beslutatnamn,referensdatumfran,referensdatumtill);
      CREATE TABLE rike(geometri MULTIPOLYGON,referensdatumfran,referensdatumtill);
    """)
    for t in b.COUNTS:
        db.execute("INSERT INTO gpkg_contents VALUES(?,'features',3006)", (t,))
        db.execute("INSERT INTO gpkg_geometry_columns VALUES(?,'geometri','MULTIPOLYGON',3006,0,0)", (t,))
    codes = [f"{i:02}" for i in range(1,21)] + ["25"]
    db.executemany("INSERT INTO lan(lanskod,beslutatnamn,referensdatumfran,referensdatumtill) VALUES(?,?,?,?)",
                   [(c, "Norrbottens län" if c == "25" else "fiction", b.START,b.END) for c in codes])
    db.executemany("INSERT INTO kommun(kommunkod,lanskod,beslutatnamn,referensdatumfran,referensdatumtill) VALUES(?,?,?,?,?)",
                   [(f"{i//15+1:02}{i%15:02}", f"{i//15+1:02}", "fiction",b.START,b.END)
                    for i in range(288)] + [(c,"25",n,b.START,b.END) for c,n in b.TARGETS.items()])
    db.execute("INSERT INTO rike(referensdatumfran,referensdatumtill) VALUES(?,?)", (b.START,b.END))
    if change:
        db.execute(change)
    return db


class BoundaryTests(unittest.TestCase):
    def test_pass(self):
        with fixture() as db:
            report = b.census(db)
            self.assertEqual(report["reference_period_rows"], 312)
            self.assertEqual(report["target_municipality_counts"], {"2580":1,"2582":1})

    def test_reject_bad_period(self):
        with fixture("UPDATE kommun SET referensdatumtill='2026-12-31' WHERE kommunkod='2580'") as db:
            with self.assertRaisesRegex(b.Blocked, "reference_period"):
                b.census(db)

    def test_reject_duplicate_code(self):
        with fixture("UPDATE kommun SET kommunkod='2580' WHERE kommunkod='2582'") as db:
            with self.assertRaisesRegex(b.Blocked, "municipality_codes"):
                b.census(db)

    def test_reject_missing_geometry_column(self):
        with fixture("ALTER TABLE kommun DROP COLUMN geometri") as db:
            with self.assertRaisesRegex(b.Blocked, "geometry_column"):
                b.census(db)

    def test_reject_wrong_crs(self):
        with fixture("UPDATE gpkg_spatial_ref_sys SET organization='OTHER'") as db:
            with self.assertRaisesRegex(b.Blocked, "crs"):
                b.census(db)

    def test_reject_target_name(self):
        with fixture("UPDATE kommun SET beslutatnamn='fiction' WHERE kommunkod='2582'") as db:
            with self.assertRaisesRegex(b.Blocked, "target_identity"):
                b.census(db)

    def test_reject_missing_row(self):
        with fixture("DELETE FROM kommun WHERE kommunkod='2580'") as db:
            with self.assertRaisesRegex(b.Blocked, "layer_count"):
                b.census(db)

    def test_reject_wrong_zip_member(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data,"w") as archive:
            archive.writestr("../" + b.MEMBER,b"test")
        with self.assertRaisesRegex(b.Blocked,"member_metadata"):
            b.member_bytes(data.getvalue(),4)

    def test_valid_zip_member(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data,"w") as archive:
            archive.writestr(b.MEMBER,b"test")
        self.assertEqual(b.member_bytes(data.getvalue(),4),b"test")

    def test_pin_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"file"
            p.write_bytes(b"test")
            self.assertEqual(b.read_pinned(p,4,hashlib.sha256(b"test").hexdigest()),b"test")
            with self.assertRaisesRegex(b.Blocked,"byte_pin_mismatch"):
                b.read_pinned(p,4,"0"*64)
            with self.assertRaisesRegex(b.Blocked,"byte_pin_mismatch"):
                b.read_pinned(p,3,hashlib.sha256(b"tes").hexdigest())


if __name__ == "__main__":
    unittest.main()
