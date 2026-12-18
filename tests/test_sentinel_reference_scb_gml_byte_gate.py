import hashlib
import io
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_scb_gml_byte_gate as g


def sha(b):
    return hashlib.sha256(b).hexdigest()


def screen(b):
    return g.screen(io.BytesIO(b), len(b), sha(b))


class ByteGateTests(unittest.TestCase):
    def test_exact_bytes(self):
        data = g.PREFIX + b"></wfs:FeatureCollection>"
        self.assertEqual(screen(data)["sha256"], sha(data))

    def test_not_xml_validation(self):
        data = g.PREFIX + b">invalid and unclosed"
        self.assertTrue(screen(data)["observed_prefix_matches"])

    def test_wrong_digest(self):
        data = g.PREFIX + b">"
        with self.assertRaisesRegex(g.Blocked, "sha256_mismatch"):
            g.screen(io.BytesIO(data), len(data), "0" * 64)

    def test_truncated_or_oversized(self):
        data = g.PREFIX + b">"
        for size in (len(data)-1, len(data)+1):
            with self.subTest(size=size), self.assertRaisesRegex(g.Blocked, "byte_length_mismatch"):
                g.screen(io.BytesIO(data), size, sha(data))

    def test_wrong_prefix(self):
        with self.assertRaisesRegex(g.Blocked, "unexpected_byte_prefix"):
            screen(b"<html>not GML</html>")

    def test_markers_cross_chunk_boundaries(self):
        for marker in (b"<!doctype", b"<!ENTITY", b"\x00"):
            with self.subTest(marker=marker), patch.object(g, "CHUNK", 3):
                with self.assertRaisesRegex(g.Blocked, "lexical_marker_blocked"):
                    screen(g.PREFIX + b">" + marker)

    def test_prefix_spans_chunks(self):
        with patch.object(g, "CHUNK", 3):
            self.assertTrue(screen(g.PREFIX + b">")["observed_prefix_matches"])


if __name__ == "__main__":
    unittest.main()
