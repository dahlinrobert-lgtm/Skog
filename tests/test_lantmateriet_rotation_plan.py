import csv
import io
import unittest
from pathlib import Path

from scripts.lantmateriet_rotation_plan import rotation_day_plan

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (ROOT / "data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv").read_bytes()
REFERENCE = (ROOT / "data-platform/reference/municipality_codes_scb_2026.csv").read_bytes()


class RotationPlanTests(unittest.TestCase):
    def plan(self, day=1, manifest=MANIFEST, reference=REFERENCE):
        return rotation_day_plan(manifest, reference, calendar_day=day)

    def mutated(self, change):
        rows = list(csv.reader(io.StringIO(MANIFEST.decode("utf-8-sig"))))
        change(rows)
        out = io.StringIO(newline="")
        csv.writer(out).writerows(rows)
        return out.getvalue().encode()

    def test_group_one_includes_boden_and_is_inert(self):
        r = self.plan()
        self.assertEqual(len(r["packages"]), 10)
        self.assertIn({"municipality_code": "2582", "zip_size_bytes": 16967303}, r["packages"])
        self.assertEqual(r["planned_zip_bytes"], 156559992)
        self.assertEqual(r["municipality_count"], 290)
        self.assertTrue(r["plan_only"])
        for key in ("download_authorized", "azure_write_authorized", "rotation_activated",
                    "national_release_authorized", "retention_change_authorized"):
            self.assertIs(r[key], False)

    def test_all_days_one_to_27_cover_exactly_290(self):
        plans = [self.plan(i) for i in range(1, 28)]
        codes = [p["municipality_code"] for r in plans for p in r["packages"]]
        self.assertEqual(len(set(codes)), len(codes))
        self.assertEqual(len(codes), 290)
        self.assertEqual(sum(r["planned_zip_bytes"] for r in plans), 4077550214)
        self.assertEqual(sum(len(r["packages"]) == 11 for r in plans), 20)

    def test_reserve_days_do_not_infer_retry(self):
        for day in range(28, 32):
            r = self.plan(day)
            self.assertEqual(r["status"], "reserve_window_only")
            self.assertEqual(r["packages"], [])
            self.assertIsNone(r["group"])
            self.assertFalse(r["download_authorized"])

    def test_invalid_calendar_day_rejected(self):
        for day in (0, 32, True, "1", None):
            with self.subTest(day=day), self.assertRaises(ValueError):
                self.plan(day)

    def test_duplicate_missing_or_unknown_any_group_blocks_even_day_one(self):
        for change in (lambda r: r[-1].__setitem__(2, r[-2][2]),
                       lambda r: r.pop(), lambda r: r[-1].__setitem__(2, "9999")):
            with self.assertRaises(ValueError):
                self.plan(manifest=self.mutated(change))

    def test_invalid_day_size_or_group_balance(self):
        for change in (lambda r: r[-1].__setitem__(1, "1"),
                       lambda r: r[-1].__setitem__(3, "0"),
                       lambda r: [row.__setitem__(slice(0, 2), ["1", "1"]) for row in r[-2:]]):
            with self.assertRaises(ValueError):
                self.plan(manifest=self.mutated(change))

    def test_manifest_digest_binds_exact_bytes(self):
        r = self.plan()
        changed = self.plan(manifest=MANIFEST.replace(b"\n", b"\r\n"))
        self.assertNotEqual(r["manifest_sha256"], changed["manifest_sha256"])
        self.assertEqual(r["packages"], changed["packages"])


if __name__ == "__main__":
    unittest.main()
