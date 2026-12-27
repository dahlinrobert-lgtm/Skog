"""Artificial transport-envelope and gzip/JSON parser faults, no actual reads."""
import base64
import gzip
import json
import unittest

from scripts import lansstyrelsen_p1c0a_synthetic_decode as m


class SyntheticDecodeTests(unittest.TestCase):
    def setUp(self):
        self.raw = m.fixture()
        self.body = m._decode_single_member(self.raw)

    def test_exact_synthetic_pins_and_no_authority(self):
        r = m.report()
        self.assertEqual(r["synthetic_raw_bytes"], 360207)
        self.assertEqual(r["synthetic_base64_chars"], 480276)
        self.assertEqual(r["synthetic_decoded_bytes"], 360159)
        self.assertEqual(r["synthetic_features"], 3)
        self.assertEqual(r["synthetic_null_geometry"], 1)
        self.assertEqual(r["decision"], "HOLD")
        self.assertTrue(all(v is False for k, v in r.items() if k.endswith("_allowed")))
        self.assertNotEqual(m.GIT_SHA1, "722061b63e5605a897a0d9507b4ef45e4b6f4ac8")

    def test_base64_invalid_length_and_text(self):
        encoded = base64.b64encode(self.raw).decode("ascii")
        for value in (encoded[:-4], encoded+"AAAA", " " + encoded[1:], "å" + encoded[1:], encoded.encode(), None):
            with self.subTest(kind=type(value)):
                with self.assertRaises(ValueError):
                    m.accept_synthetic_base64(value)

    def test_same_size_corrupt_identity(self):
        raw = bytearray(self.raw)
        raw[-30] ^= 1
        with self.assertRaises(ValueError):
            m.accept_synthetic_base64(base64.b64encode(raw).decode("ascii"))

    def test_gzip_truncated_crc_and_bad_header(self):
        corrupt = self.raw[:-8] + bytes([self.raw[-8] ^ 1]) + self.raw[-7:]
        for value in (self.raw[:-1], corrupt, b"XX"+self.raw[2:]):
            with self.assertRaises(ValueError):
                m._decode_single_member(value)

    def test_gzip_extra_member_or_trailing_bytes(self):
        tiny = gzip.compress(b"synthetic", mtime=0)
        for value in (tiny + tiny, tiny + b"\x00", tiny + b"junk"):
            with self.assertRaises(ValueError):
                m._decode_single_member(value)

    def test_exact_output_limit_and_one_byte_over(self):
        tiny = gzip.compress(b"abcd", mtime=0)
        self.assertEqual(m._decode_single_member(tiny, 4), b"abcd")
        with self.assertRaises(ValueError):
            m._decode_single_member(tiny, 3)

    def test_high_expansion_above_design_limit(self):
        compressed = gzip.compress(b"x" * (m.MAX_DECODED + 1), mtime=0)
        self.assertLess(len(compressed), m.RAW_BYTES)
        with self.assertRaisesRegex(ValueError, "decoded cap"):
            m._decode_single_member(compressed)

    def test_invalid_utf8_json_duplicate_and_nonfinite(self):
        for body in (b"\xff", b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e9999}', b'{"a":}',
                     b'['*2000+b']'*2000):
            with self.subTest(length=len(body)):
                with self.assertRaises(ValueError):
                    m._strict_synthetic_frame(body)

    def test_count_identity_and_null_geometry(self):
        body = json.loads(self.body)
        self.assertEqual(m._strict_synthetic_frame(self.body)["synthetic_null_geometry"], 1)
        for n in (False, 4, -1):
            body["feature_count"] = n
            with self.assertRaises(ValueError):
                m._strict_synthetic_frame(json.dumps(body).encode())
        body = json.loads(self.body)
        body["features"][1]["id"] = body["features"][0]["id"]
        with self.assertRaises(ValueError):
            m._strict_synthetic_frame(json.dumps(body).encode())

    def test_oversized_frame_and_noninvented_shape(self):
        rows = [{"id": "SYN-0000", "geometry": None}] * (m.MAX_ROWS + 1)
        sketch = {"kind": "synthetic-p1c0a-v1", "feature_count": len(rows), "features": rows, "padding": ""}
        with self.assertRaisesRegex(ValueError, "frame count"):
            m._strict_synthetic_frame(json.dumps(sketch).encode())
        sketch = json.loads(self.body)
        sketch["features"][0]["geometry"] = {"rings": []}
        with self.assertRaises(ValueError):
            m._strict_synthetic_frame(json.dumps(sketch).encode())


if __name__ == "__main__":
    unittest.main()
