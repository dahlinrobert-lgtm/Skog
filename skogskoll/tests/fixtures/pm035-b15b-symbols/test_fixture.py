"""Offline contract checks for PM-035 B15b. No browser, network or production code."""
from __future__ import annotations
from pathlib import Path
from html.parser import HTMLParser
import hashlib
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
NS = "{http://www.w3.org/2000/svg}"
ASSETS = {
    'A3': ('Skogssikt-PM035-B10-A3-kandidat.svg', '0a469cffb56e7a4830d7f2d7e5f9b9c42d64dfe7', 'Avverkningsanmälan', 'Anmäld – inte utförd'),
    'B1': ('Skogssikt-PM035-B11-B1-kandidat.svg', 'f72330fed599bdd4110aca862ee655bee1117f2b', 'Utförd avverkning', 'Rapporterad utförd – endast provuppgift'),
    'C2': ('Skogssikt-PM035-B14-C2-kandidat.svg', '9c91cd7a15c150647ff3c28563ae25b20d347e59', 'Samråd', 'Samrådsuppgift – inte godkännande'),
    'D2': ('Skogssikt-PM035-B14-D2-kandidat.svg', '7ad6b506255155cf70745856cead3ca8491b473b', 'Naturvårdsbränning', 'Planerad naturvårdsbränning – inte aktiv brand'),
    'E2': ('Skogssikt-PM035-B14-E2-kandidat.svg', '9d5946ae2aee32c85621207695e82f9c9e45b2bf', 'Satellitobservation', 'Möjlig förändring – inte bekräftad'),
    'F2': ('Skogssikt-PM035-B14-F2-kandidat.svg', 'd5c6730fd7ded7476a03489c784375e3b9638f7b', 'Björk', 'Trädslagsbeskrivning – inte händelse'),
    'G2': ('Skogssikt-PM035-B14-G2-kandidat.svg', 'e1f25faaeb458555c8580896701b0302e24c13b8', 'Blandskog', 'Blandskog – ingen kvantitativ andel angiven'),
    'H4': ('Skogssikt-PM035-B10-H4-kandidat.svg', '3c80fa2bd425f578749db8988fb6d23ddce256b9', 'Skyddat naturområde', 'Kategoriuppgift – se separat geometri'),
    'I2': ('Skogssikt-PM035-B14-I2-kandidat.svg', 'cd22023a6989a04030febb7843d68c7b431d613a', 'Myndighetsärende', 'Ärendeuppgift – inte beslut eller tillstånd'),
}
EVENTS = ["A3", "B1", "E2", "C2", "D2", "H4", "I2"]
DESCRIPTIONS = ["F2", "G2"]
EXPECTED_ROWS = [(i, "event", 2) for i in EVENTS] + [(i, "event", 1) for i in EVENTS] + [(i, "description", 1) for i in DESCRIPTIONS]

def require(ok, message):
    if not ok:
        raise ValueError(message)

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def validate_svg(data, expected_digest=None):
    if expected_digest is not None:
        require(git_blob(data) == expected_digest, "approved blob mismatch")
    require(b"<!" not in data and b"<?" not in data, "declaration")
    root = ET.fromstring(data)
    require(root.tag == NS + "svg" and root.attrib == {
        "width": "36", "height": "24", "viewBox": "0 0 36 24",
        "shape-rendering": "crispEdges"}, "root")
    require(not (root.text or "").strip(), "root text")
    nodes = list(root)
    require(nodes and nodes[0].tag == NS + "title" and not nodes[0].attrib
        and not list(nodes[0]) and bool(nodes[0].text), "title")
    require(all(not (n.tail or "").strip() for n in nodes), "unexpected text")
    cells = set()
    for node in nodes[1:]:
        require(node.tag == NS + "rect" and set(node.attrib) == {"x", "y", "width", "height", "fill"}
            and not list(node) and not (node.text or "").strip(), "rect only")
        a = node.attrib
        require(a["width"] == a["height"] == "1" and bool(re.fullmatch(r"#[0-9a-f]{6}", a["fill"])), "unit cell")
        require(all(re.fullmatch(r"0|[1-9][0-9]*", a[k]) for k in ("x", "y")), "position")
        x, y = int(a["x"]), int(a["y"])
        require(0 <= x < 36 and 0 <= y < 24 and (x, y) not in cells, "bounds or duplicate")
        cells.add((x, y))
    require(bool(cells), "empty")
    return len(cells)

class FixtureParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = None
        self.field = None
        self.field_tag = None
        self.geometry = 0
        self.geometry_text = ""
        self.geometry_open = False
        self.csp = []
        self.section = None

    def handle_starttag(self, tag, attrs):
        require(len(attrs) == len(dict(attrs)), "duplicate attribute")
        a = dict(attrs)
        require(not tag in {"script", "iframe", "object", "embed", "base", "link", "form", "video", "audio", "canvas", "svg", "input", "a"}, "active or external element")
        require(not any(k.startswith("on") or k in {"srcset", "href", "action", "poster", "style"} for k in a), "active attribute")
        require("src" not in a or tag == "img", "unexpected src")
        if tag == "meta" and a.get("http-equiv", "").lower() == "content-security-policy":
            self.csp.append(a.get("content"))
        elif tag == "section":
            require(self.section is None, "nested section")
            self.section = a.get("id")
        elif tag == "li":
            require(self.row is None and a.get("class") == "symbol-row", "row")
            self.row = {"id": a.get("data-id"), "kind": a.get("data-kind"), "size": a.get("data-size"), "section": self.section, "images": [], "fields": {}}
        elif tag == "img":
            require(self.row is not None and not self.geometry_open, "image outside row")
            require(set(a) == {"src", "width", "height", "alt"}, "image attributes")
            self.row["images"].append(a)
        elif tag in {"strong", "span"} and self.row is not None:
            field = a.get("class")
            require(field in {"motif", "source", "status"} and field not in self.row["fields"] and self.field is None, "label")
            self.field, self.field_tag = field, tag
            self.row["fields"][field] = ""
        if a.get("id") == "example-geometry":
            require(tag == "aside" and self.row is None, "geometry must be independent")
            self.geometry += 1
            self.geometry_open = True

    def handle_endtag(self, tag):
        if tag == self.field_tag:
            self.field = self.field_tag = None
        if tag == "li":
            require(self.row is not None and self.field is None, "close row")
            self.rows.append(self.row)
            self.row = None
        if tag == "aside":
            self.geometry_open = False
        if tag == "section":
            self.section = None

    def handle_data(self, data):
        if self.field is not None:
            self.row["fields"][self.field] += data
        if self.geometry_open:
            self.geometry_text += data

def validate_fixture(source):
    require(not re.search(r"url\s*\(|@import|https?://", source, re.I), "external reference")
    parser = FixtureParser()
    parser.feed(source)
    parser.close()
    require(parser.row is None and parser.field is None and parser.section is None, "unclosed structure")
    require(parser.csp == ["default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; connect-src 'none'; object-src 'none'"], "CSP")
    require(len(parser.rows) == len(EXPECTED_ROWS), "row count")
    for row, (id, kind, size) in zip(parser.rows, EXPECTED_ROWS):
        name, _, motif, status = ASSETS[id]
        section = "descriptions" if kind == "description" else "events" if size == 2 else "legend"
        require((row["id"], row["kind"], row["size"], row["section"]) == (id, kind, str(size), section), "category/size/section mapping")
        require(row["images"] == [{"src": "assets/" + name, "width": str(36*size), "height": str(24*size), "alt": ""}], "image identity/dimensions")
        require(row["fields"] == {"motif": motif, "source": "Fiktiv provkälla", "status": status}, "explicit category/source/status")
    require(parser.geometry == 1 and "inte en gräns som härleds från symbolen" in parser.geometry_text, "independent geometry")
    return len(parser.rows)

class SymbolFixtureTests(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.sample = (ROOT / "assets" / ASSETS["A3"][0]).read_bytes()

    def test_exact_asset_inventory_and_blobs(self):
        self.assertEqual({p.name for p in (ROOT / "assets").iterdir()}, {a[0] for a in ASSETS.values()})
        for name, pin, _, _ in ASSETS.values():
            with self.subTest(asset=name):
                self.assertGreater(validate_svg((ROOT / "assets" / name).read_bytes(), pin), 0)

    def test_asset_pin_rejects_changed_bytes(self):
        with self.assertRaises(ValueError):
            validate_svg(self.sample + b" ", ASSETS["A3"][1])

    def test_svg_rejects_eight_structural_mutations(self):
        first_rect = re.search(rb"<rect[^>]*/>", self.sample).group()
        variants = [
            self.sample.replace(b'width="36"', b'width="37"', 1),
            self.sample.replace(b"<rect ", b"<image ", 1),
            self.sample.replace(b'width="1" height="1"', b'width="2" height="1"', 1),
            self.sample.replace(b' x="', b' href="https://invalid.example/" x="', 1),
            self.sample.replace(b"</svg>", b"<script>1</script></svg>"),
            self.sample.replace(b"</svg>", b'<rect x="36" y="0" width="1" height="1" fill="#ffffff"/></svg>'),
            self.sample.replace(b"</svg>", first_rect + b"</svg>"),
            b"<!DOCTYPE svg>" + self.sample,
        ]
        for i, bad in enumerate(variants):
            with self.subTest(mutation=i):
                with self.assertRaises((ValueError, ET.ParseError)):
                    validate_svg(bad)

    def test_complete_static_fixture(self):
        self.assertEqual(validate_fixture(self.html), 16)

    def test_rejects_category_swap(self):
        changed = self.html.replace('data-id="A3"', 'data-id="B1"', 1)
        with self.assertRaises(ValueError):
            validate_fixture(changed)

    def test_rejects_asset_swap(self):
        changed = self.html.replace(ASSETS["A3"][0], ASSETS["B1"][0], 1)
        with self.assertRaises(ValueError):
            validate_fixture(changed)

    def test_rejects_unsafe_or_external_reference(self):
        for changed in [self.html.replace("assets/" + ASSETS["A3"][0], "https://invalid.example/a.svg", 1),
                        self.html.replace("<body>", "<body><script>1</script>", 1),
                        self.html.replace('alt=""', 'alt="" onload="x()"', 1)]:
            with self.subTest(mutation=changed[:100]):
                with self.assertRaises(ValueError):
                    validate_fixture(changed)

    def test_rejects_status_and_source_changes(self):
        for changed in [self.html.replace(ASSETS["A3"][3], "Utförd", 1),
                        self.html.replace("Fiktiv provkälla", "Verifierad verklig källa", 1)]:
            with self.assertRaises(ValueError):
                validate_fixture(changed)

    def test_rejects_description_as_event(self):
        changed = self.html.replace('data-id="F2" data-kind="description"', 'data-id="F2" data-kind="event"', 1)
        with self.assertRaises(ValueError):
            validate_fixture(changed)

    def test_rejects_geometry_as_category(self):
        changed = self.html.replace('id="example-geometry"', 'id="geometry-missing"', 1)
        with self.assertRaises(ValueError):
            validate_fixture(changed)

    def test_rejects_wrong_size(self):
        changed = self.html.replace('width="72"', 'width="36"', 1)
        with self.assertRaises(ValueError):
            validate_fixture(changed)

if __name__ == "__main__":
    unittest.main()
