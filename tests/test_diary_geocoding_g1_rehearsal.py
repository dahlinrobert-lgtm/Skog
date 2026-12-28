from dataclasses import replace
import unittest

from scripts.diary_geocoding_g1_rehearsal import Reference, digest, resolve


def ref(id, name, kind="reserve", municipality="Testköping"):
    return Reference("synthetic", "v1", id, kind, name, municipality,
                     "EPSG:4326", 20.0, 60.0,
                     "label_point" if kind == "place" else "area_reference_point")


ROWS = (ref("A", "Fiktivmyren"), ref("B", "Fiktivmyren", municipality="Provköping"),
        ref("C", "Övningsskogen"), ref("D", "Testån", "place"),
        ref("E", "Övningsskogen", "park"), ref("F", "Låtsas", "reserve"),
        ref("G", "Låtsass", "reserve"))
PIN = "3d1d142b32d69f0b1e3f3509ca531fe7e0b82add76aa3ca2fb03124398080230"


class GeocodingG1(unittest.TestCase):
    def test_independent_title_matrix(self):
        cases = [
            ("Naturvårdsbränning i naturreservatet Fiktivmyren, Testköping kommun", ("A",)),
            ("Ansökan om återvätning inom naturreservatet Fiktivmyren, Provköping kommun", ("B",)),
            ("Naturvårdsbränning i Övningsskogens naturreservat", ("C",)),
            ("Naturvårdsbränning i nationalparken Övningsskogen", ("E",)),
            ("Våtmarksrestaurering vid Testån", ("D",)),
            ("Återvätning i naturreservatet Fiktivmyren och naturreservatet Övningsskogen, Testköping kommun", ("A", "C")),
            ("Återvätning i naturreservatet Fiktivmyren", ()),
            ("Återvätning i naturreservatet Fiktivmyren, Annanköping kommun", ()),
            ("Återvätning i naturreservatet Testån", ()),
            ("Återvätning i Fiktivmyren", ()),
            ("Återvätning i naturreservatet Ovningsskogen", ()),
            ("Återvätning i naturreservatet Övningsskog", ()),
            ("Återvätning i Låtsass naturreservat", ()),
            ("Återvätning i Testköping kommun", ()),
            ("Återvätning i naturreservatet Övningsskogen och naturreservatet Okändmyren", ()),
            ("Återvätning i naturreservatet Övningsskogen och naturreservatet Övningsskogen", ()),
            ("Återvätning i naturreservatet Övningsskogen eller Testån", ()),
            ("Återvätning nära naturreservatet Övningsskogen", ()),
            ("Inte återvätning i naturreservatet Övningsskogen", ()),
            ("Samråd om återvätning i naturreservatet Övningsskogen", ()),
            ("Återvätning i naturreservatet Övningsskogen, avsändare Testköping kommun", ()),
            ("Föranmälan om naturvårdsbränning, Värlekärret i naturreservatet Allgunnen, Högsby kommun", ()),
            ("Föranmälan om naturvårdsbränning, Provkärret i naturreservatet Övningsskogen, Testköping kommun", ()),
            ("Återvätning i naturreservatet O\u0308vningsskogen", ("C",)),
        ]
        for title, expected in cases:
            with self.subTest(title=title):
                got = resolve(title, ROWS, PIN)
                self.assertEqual(tuple(r[2] for r in got.references), expected)
                self.assertEqual(got.decision, "REFERENCE_ONLY" if expected else "HOLD")

    def test_pin_order_independent(self):
        self.assertEqual(digest(ROWS), PIN)
        self.assertEqual(digest(tuple(reversed(ROWS))), PIN)

    def test_changed_version_or_geometry_denied_even_if_name_matches(self):
        title = "Återvätning i naturreservatet Övningsskogen"
        for row in (replace(ROWS[2], version="v2"), replace(ROWS[2], x=21)):
            self.assertEqual(resolve(title, ROWS[:2] + (row,) + ROWS[3:], PIN).reason,
                             "inventory_identity")

    def test_invalid_freshly_pinned_inventories(self):
        for row in (replace(ROWS[2], crs="EPSG:3006"), replace(ROWS[2], x=181),
                    replace(ROWS[2], x=True), replace(ROWS[2], semantics="action_point")):
            rows = (row,)
            self.assertEqual(resolve("Återvätning i naturreservatet Övningsskogen", rows,
                                     digest(rows)).reason, "inventory_identity")
        self.assertEqual(resolve("Återvätning i naturreservatet Övningsskogen",
                                 (ROWS[2], ROWS[2]), digest((ROWS[2], ROWS[2]))).reason,
                         "inventory_identity")

    def test_nonfinite_rejected(self):
        for x in (float("nan"), float("inf")):
            self.assertEqual(resolve("Återvätning i naturreservatet Övningsskogen",
                                     (replace(ROWS[2], x=x),), PIN).reason, "inventory_identity")

    def test_reference_not_action_location(self):
        got = resolve("Återvätning i naturreservatet Övningsskogen", ROWS, PIN)
        self.assertEqual(got.references, (("synthetic", "v1", "C", "area_reference_point"),))
        self.assertEqual(set(vars(got)), {"decision", "reason", "references"})

    def test_type_and_municipality_are_not_optional_fallbacks(self):
        self.assertEqual(resolve("Återvätning i nationalparken Fiktivmyren, Testköping kommun",
                                 ROWS, PIN).reason, "no_exact_reference")

    def test_subsite_never_promoted_to_reserve_point(self):
        self.assertEqual(resolve("Föranmälan om naturvårdsbränning, Provkärret i naturreservatet Övningsskogen, Testköping kommun",
                                 ROWS, PIN).reason, "subsite_not_verified")

    def test_invalid_title(self):
        for title in (None, "x" * 401, ""):
            self.assertEqual(resolve(title, ROWS, PIN).decision, "HOLD")


if __name__ == "__main__":
    unittest.main()
