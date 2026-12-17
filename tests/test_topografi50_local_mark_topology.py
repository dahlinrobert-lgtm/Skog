"""Run fake-engine logic everywhere; real GEOS checks require pinned dependencies."""
import hashlib
from pathlib import Path
import tempfile
import zlib
import struct
import unittest
from unittest.mock import patch
from scripts import topografi50_local_mark_topology as topo
from test_topografi50_local_mark_headers import blob
import test_topografi50_local_mark_coordinates as prior
from scripts import topografi50_local_mark_crc as crc, topografi50_local_mark_schema as schema

class FakeGEOSException(Exception):
    pass

class Engine:
    class errors:
        GEOSException = FakeGEOSException
    class Geometry:
        geom_type = "MultiPolygon"
        is_empty = False
        is_valid = True
        area = 0.5
    def from_wkb(self, payload, on_invalid):
        assert payload[0] in (0, 1)
        assert on_invalid == "raise"
        return self.Geometry()

class TopologyLogicTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(topo._topology(blob(), Engine()), (None, 4, 1, 0.5))
    def test_structure_precedes_engine(self):
        engine = Engine()
        with patch.object(engine, "from_wkb", side_effect=AssertionError):
            self.assertTrue(topo._topology(blob()+b"x", engine)[0].startswith("structure_"))
    def test_invalid_no_area(self):
        engine = Engine()
        with patch.object(engine.Geometry, "is_valid", False):
            self.assertEqual(topo._topology(blob(), engine), ("geos_invalid", 4, 1, None))
    def test_invalid_area(self):
        for area in (0, float("nan"), float("inf"), -1):
            with patch.object(Engine.Geometry, "area", area):
                self.assertEqual(topo._topology(blob(), Engine())[0], "nonpositive_or_nonfinite_area")
    def test_geos_error_sanitized(self):
        engine = Engine()
        with patch.object(engine, "from_wkb", side_effect=FakeGEOSException("private coordinates")):
            self.assertEqual(topo._topology(blob(), engine), ("geos_operation_failed", 4, 1, None))
    def test_confirmation(self):
        with self.assertRaisesRegex(topo.Error, "confirmation_required"):
            topo.review("unused")

    def test_pinned_fixture_full_census(self):
        with tempfile.TemporaryDirectory() as temp:
            self.root = Path(temp).resolve()
            self.path = self.root / "mark_ln25.zip"
            data = prior.CoordinateTests.fixture(self)
            raw = self.path.read_bytes()
            with patch.multiple(crc, EXPECTED_BYTES=len(raw), EXPECTED_SHA256=hashlib.sha256(raw).hexdigest(),
                                EXPECTED_EXPANDED=len(data)), patch.multiple(schema, EXPECTED_CRC32=zlib.crc32(data), RESERVE=0), patch.multiple(topo, EXPECTED_MEMBER_SHA256=hashlib.sha256(data).hexdigest(), MAX_BLOB=len(blob()), EXPECTED_POINTS=8, EXPECTED_RINGS=2, CLASSES={2631:("Hav","sea",1),2635:("Glaciär","glacier",1)}), patch.object(topo, "_runtime", return_value=Engine()):
                result = topo.review(self.path, confirmed=True)
            self.assertTrue(result["topology_verified"])
            self.assertEqual(result["valid_feature_area_sum_m2_by_class"], {"sea":0.5,"glacier":0.5})
            self.assertFalse(result["area_is_union"])
            self.assertFalse(result["accepted_reference"])
            self.assertEqual(self.path.read_bytes(), raw)
            self.assertEqual(list(self.root.iterdir()), [self.path])

class ActualGEOSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.engine = topo._runtime()
        except topo.Error as exc:
            import os
            if os.environ.get("TOPO50_REQUIRE_GEOS") == "1":
                raise
            raise unittest.SkipTest(str(exc))
    def test_valid_triangle(self):
        self.assertEqual(topo._topology(blob(), self.engine), (None, 4, 1, 0.5))
    def test_degenerate(self):
        d = bytearray(blob())
        for offset in range(62, len(d), 16):
            struct.pack_into("<dd", d, offset, 0., 0.)
        struct.pack_into("<dddd", d, 8, 0., 0., 0., 0.)
        self.assertEqual(topo._topology(bytes(d), self.engine)[0], "geos_invalid")
    def test_self_intersection(self):
        # A closed, structurally valid crossing ring.
        pts = [(0.,0.),(1.,1.),(1.,0.),(0.,1.),(0.,0.)]
        d = bytearray(blob()[:62])
        struct.pack_into("<I", d, 58, len(pts))
        d.extend(b"".join(struct.pack("<dd", *p) for p in pts))
        self.assertEqual(topo._topology(bytes(d), self.engine)[0], "geos_invalid")
