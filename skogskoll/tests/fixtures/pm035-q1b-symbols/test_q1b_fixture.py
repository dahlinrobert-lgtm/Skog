"""Isolated H5/F3/G3 integration source contract; no browser, network or live data."""
from pathlib import Path
import hashlib
import importlib.util
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "pm035-b15b-symbols"
PINS = {
    "H5": ("Skogssikt-PM035-Q1a1-H5-kandidat.svg", "29ea085806f14a4c8a4550840cdeaf364af74b0dacd5c5886a67007b8706c384", "484b2795674b20723e59c8d454956f60546c8766", 17337, 303),
    "F3": ("Skogssikt-PM035-Q1a1-F3-kandidat.svg", "f711b41067702d4ee920cb9f98594f0828900388e225f4d652334c7d22640bfa", "00a0330fd1f903e72434faf0f0a42dfee83cc63e", 11619, 203),
    "G3": ("Skogssikt-PM035-Q1b1-G3-kandidat.svg", "d63d0f309191ff2ac79545c9a0e478ad79b948f5ff2c3ff170cdc6e865ea6cc4", "ed046335638e346a5e298a8cb46cdcd5617ae295", 15648, 275),
}
REPLACE = {"H4": "H5", "F2": "F3", "G2": "G3"}

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

# Reuse the retained, byte-pinned B15b validator, never modify its contract.
validator = BASE / "test_fixture.py"
require(git_blob(validator.read_bytes()) == "34a5b0fe484cf350291c121c5f2dbf2870e66818", "baseline validator pin")
spec = importlib.util.spec_from_file_location("pm035_retained_fixture_contract", validator)
require(spec is not None and spec.loader is not None, "validator unavailable")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)

def validate_candidate(data, key):
    _, digest, blob, length, cells = PINS[key]
    require(len(data) == length and hashlib.sha256(data).hexdigest() == digest, "candidate byte pin")
    require(baseline.validate_svg(data, blob) == cells, "candidate cell count")
    return cells

def expected_html():
    raw = (BASE / "index.html").read_bytes()
    require(git_blob(raw) == "86100f12b3a723db039bc93f7c76bee1667228aa", "baseline HTML pin")
    original = raw.decode("utf-8")
    require(baseline.validate_fixture(original) == 16, "baseline fixture")
    expected = original.replace("B15b isolerad symbolfixture", "Q1b isolerad symbolfixture")
    expected = expected.replace("Skogssikt · isolerad symbolfixture", "Skogssikt · isolerad symbolfixture Q1b")
    expected = expected.replace("Enbart fiktiva exempel.", "Testkandidater H5, F3 och G3. Enbart fiktiva exempel.")
    for key, (name, _, _, _) in baseline.ASSETS.items():
        new = REPLACE.get(key)
        if new:
            expected = expected.replace(f'data-id="{key}"', f'data-id="{new}"')
            expected = expected.replace(f'src="assets/{name}"', f'src="assets/{PINS[new][0]}"')
        else:
            expected = expected.replace(f'src="assets/{name}"', f'src="../pm035-b15b-symbols/assets/{name}"')
    return expected

def validate_html(source):
    require(source == expected_html(), "unexpected HTML change")
    parser = baseline.FixtureParser()
    parser.feed(source)
    parser.close()
    expected_rows = [(REPLACE.get(k, k), kind, size) for k, kind, size in baseline.EXPECTED_ROWS]
    require([(r["id"], r["kind"], int(r["size"])) for r in parser.rows] == expected_rows, "row mapping")
    require(parser.geometry == 1 and "inte en gräns som härleds från symbolen" in parser.geometry_text, "separate geometry")
    return len(parser.rows)

class Q1bIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "index.html").read_bytes().decode("utf-8")

    def test_exact_candidates(self):
        self.assertEqual({p.name for p in (ROOT / "assets").iterdir()}, {p[0] for p in PINS.values()})
        for key in PINS:
            self.assertEqual(validate_candidate((ROOT / "assets" / PINS[key][0]).read_bytes(), key), PINS[key][4])

    def test_retained_all_nine_origins(self):
        self.assertEqual({p.name for p in (BASE / "assets").iterdir()}, {a[0] for a in baseline.ASSETS.values()})
        for name, blob, _, _ in baseline.ASSETS.values():
            self.assertGreater(baseline.validate_svg((BASE / "assets" / name).read_bytes(), blob), 0)

    def test_g3_exact_stem_harmonization(self):
        def cells(raw):
            root = ET.fromstring(raw)
            return {(int(n.attrib["x"]), int(n.attrib["y"])): n.attrib["fill"] for n in list(root)[1:]}
        g2 = cells((BASE / "assets" / baseline.ASSETS["G2"][0]).read_bytes())
        g3 = cells((ROOT / "assets" / PINS["G3"][0]).read_bytes())
        f3 = cells((ROOT / "assets" / PINS["F3"][0]).read_bytes())
        self.assertEqual(set(g2), set(g3))
        changed = {(x, y) for x, y in g2 if g2[x, y] != g3[x, y]}
        self.assertEqual(changed, {(24, y) for y in (14, 15, 17, 18, 19, 20)})
        self.assertTrue(all(g2[p] == "#e6dfc7" and g3[p] == "#514d38" for p in changed))
        self.assertTrue(all(f3[x, y] == g3[x+8, y] for x in range(16, 20) for y in range(14, 22)))

    def test_rejects_old_mixed_forest_reference(self):
        with self.assertRaises(ValueError):
            validate_html(self.html.replace(PINS["G3"][0], baseline.ASSETS["G2"][0], 1))

    def test_exact_html_and_rows(self):
        self.assertEqual(validate_html(self.html), 16)

    def test_rejects_candidate_mutation(self):
        raw = (ROOT / "assets" / PINS["H5"][0]).read_bytes()
        with self.assertRaises(ValueError):
            validate_candidate(raw+b" ", "H5")

    def test_rejects_candidate_swap(self):
        raw = (ROOT / "assets" / PINS["F3"][0]).read_bytes()
        with self.assertRaises(ValueError):
            validate_candidate(raw, "H5")

    def test_rejects_old_candidate_reference(self):
        with self.assertRaises(ValueError):
            validate_html(self.html.replace(PINS["H5"][0], baseline.ASSETS["H4"][0], 1))

    def test_rejects_extra_reference_or_active_content(self):
        for changed in [self.html.replace("../pm035-b15b-symbols/assets/", "https://invalid.example/", 1),
                        self.html.replace("<body>", "<body><script>1</script>", 1),
                        self.html.replace("alt=\"\"", "alt=\"\" onload=\"x()\"", 1),
                        self.html.replace("../pm035-b15b-symbols/assets/", "../../other/", 1)]:
            with self.subTest(changed=changed[:100]):
                with self.assertRaises(ValueError):
                    validate_html(changed)

    def test_rejects_semantic_or_layout_change(self):
        for changed in [self.html.replace("data-id=\"F3\"", "data-id=\"F2\"", 1),
                        self.html.replace("Samrådsuppgift – inte godkännande", "Godkänt", 1),
                        self.html.replace("Separat fiktiv exempelgeometri", "Skyddsområdets gräns", 1),
                        self.html.replace('width="72"', 'width="36"', 1),
                        self.html.replace("@media(max-width:700px)", "@media(max-width:300px)", 1)]:
            with self.subTest(changed=changed[:100]):
                with self.assertRaises(ValueError):
                    validate_html(changed)

if __name__ == "__main__":
    unittest.main()
