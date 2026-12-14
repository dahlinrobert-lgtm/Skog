import io
import unittest
import zipfile
from scripts.validate_satmosaik_metadata import HEADER, YEARS, validate


def archive(change=None, mismatch=False):
    files = {}
    for year in YEARS:
        row = ["1", "scene", "mission", "sensor", "mode", f"{year}-06-01 10:00:00", "", "", "", "", "", "", "", "", "", ""]
        body = ",".join(HEADER) + "\n" + ",".join(row) + "\n"
        files[year] = body
    if change:
        change(files)
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as z:
        for year, body in files.items():
            z.writestr(f"mosaik{year}.txt", body)
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as z:
        for year, body in files.items():
            z.writestr(f"Satmosaik_2_0/Metadata/mosaik{year}.txt", body)
        z.writestr("Satmosaik_2_0/Metadata/mosaik2025.zip", b"bad" if mismatch else inner.getvalue())
    return outer.getvalue()


class ValidatorTests(unittest.TestCase):
    def test_valid(self):
        result = validate(archive())
        self.assertEqual(result["rows"], 22)
        self.assertEqual(result["missing_wkid"], 22)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate index"):
            validate(archive(lambda f: f.update({2004: f[2004] + f[2004].splitlines()[1] + "\n"})))

    def test_date(self):
        with self.assertRaises(ValueError):
            validate(archive(lambda f: f.update({2004: f[2004].replace("06-01", "02-30")})))

    def test_missing_year(self):
        with self.assertRaisesRegex(ValueError, "year coverage"):
            validate(archive(lambda f: f.pop(2004)))

    def test_schema(self):
        with self.assertRaisesRegex(ValueError, "schema"):
            validate(archive(lambda f: f.update({2004: f[2004].replace("ImageID", "Wrong")})))

    def test_bad_zip(self):
        with self.assertRaises(zipfile.BadZipFile):
            validate(b"bad")

    def test_bad_inner(self):
        with self.assertRaises(zipfile.BadZipFile):
            validate(archive(mismatch=True))

    def test_gap(self):
        result = validate(archive(lambda f: f.update({2004: f[2004].replace("\n1,", "\n3,")})))
        self.assertEqual(result["index_gaps_from_one"], 2)


if __name__ == "__main__":
    unittest.main()
