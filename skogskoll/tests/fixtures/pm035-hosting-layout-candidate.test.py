import importlib.util
import pathlib
import re
import unittest

here = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("layout", here / "pm035-hosting-layout-candidate.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


class PortalLayout(unittest.TestCase):
    def setUp(self):
        self.source = (here.parent / "browser/customer-journey/pm035-entry.html").read_bytes()
        self.index = q.render_index(self.source).decode()

    def test_exact_source_and_deterministic_index(self):
        self.assertEqual(self.index, q.render_index(self.source).decode())
        with self.assertRaises(ValueError):
            q.render_index(self.source + b"\n")

    def test_brand_and_csp_unchanged(self):
        old = self.source.decode()
        for pattern in (r'<svg\b.*?</svg>', r'<meta http-equiv="Content-Security-Policy"[^>]+>'):
            self.assertEqual(re.findall(pattern, old, re.S), re.findall(pattern, self.index, re.S))

    def test_visible_destinations_and_disabled_releases(self):
        hrefs = re.findall(r'href="([^"]+)"', self.index)
        self.assertEqual(hrefs, [q.LEGACY+q.BASE+"pm035-web-entry.css",
                                q.LEGACY+q.BASE+"pm035-shell-candidate.html",
                                q.LEGACY+q.BASE+"pm035-web-candidate.html", q.LATEST])
        self.assertEqual(self.index.count('type="button" disabled'), 3)
        self.assertIn("Ej publicerad", self.index)
        self.assertIn("ursprunglig version", self.index)
        self.assertIn("Inte samma revision", self.index)

    def test_literal_relative_closure(self):
        files = {"index.html": b'<a href="r/a.html">a</a>',
                 "r/a.html": b'<script src="./b.mjs"></script>',
                 "r/b.mjs": b'import {x} from "../m.mjs";',
                 "m.mjs": b'export const x=1;'}
        self.assertEqual(len(q._link_inventory(files)), 3)

    def test_reject_missing_and_external_link(self):
        for target in ("wrong.html", "https://example.invalid", "/index.html", "../index.html", "index.html?x=1"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                q._link_inventory({"index.html": ('<a href="'+target+'">x</a>').encode()})

    def test_invalid_archive_before_build(self):
        with self.assertRaises((ValueError, q.zipfile.BadZipFile)):
            q.layout(b"invalid", b"invalid", (here/"pm035-entry-acceptance-assets.json").read_bytes())

    def test_unique_anchor(self):
        with self.assertRaises(ValueError):
            q._once("xx", "x", "y")
        with self.assertRaises(ValueError):
            q._once("xx", "z", "y")

    def test_no_service_cli(self):
        with self.assertRaises(ValueError):
            q.main(["--publish", "a", "b"])

    def test_eight_distinct_review_requirements(self):
        self.assertEqual(len(q.REQUIRED), 8)
        self.assertEqual(len(set(q.REQUIRED)), 8)
        self.assertIn("explicit_owner_hosting_approval", q.REQUIRED)
        self.assertIn("owner_access_and_unauthenticated_denial", q.REQUIRED)


if __name__ == "__main__":
    unittest.main()
