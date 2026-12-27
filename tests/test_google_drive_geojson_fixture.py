import hashlib
import json
import unittest
from unittest.mock import patch

from scripts import google_drive_geojson_fixture as fixture


class TestExactSyntheticGeoJSON(unittest.TestCase):
    def setUp(self):
        self.payload = fixture.build_fixture()

    def test_exact_pins(self):
        self.assertEqual(len(self.payload), 373)
        self.assertEqual(hashlib.sha256(self.payload).hexdigest(),
                         "5170e48d35f9017b66987df5e0dc5f848f97fd16f48bcaf33378a8cc4c8def79")
        self.assertEqual(hashlib.md5(self.payload).hexdigest(),
                         "497089d6408f3aac7df5761a4c97ffcb")

    def test_repeatable(self):
        self.assertEqual(self.payload, fixture.build_fixture())

    def test_utf8(self):
        self.assertIn("– åäö".encode("utf-8"), self.payload)
        self.assertTrue(self.payload.endswith(b"\n"))

    def test_semantics_and_authority(self):
        result = fixture.assess_fixture(self.payload)
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["reason"], "exact_synthetic_fixture")
        self.assertEqual({k for k, v in result.items() if v is True},
                         {"byte_identity_verified", "synthetic_features_verified",
                          "synthetic_geometry_verified"})
        self.assertEqual(json.loads(self.payload)["features"][1]["geometry"]["coordinates"][0][0],
                         json.loads(self.payload)["features"][1]["geometry"]["coordinates"][0][-1])

    def test_wrong_type_and_size_before_parser(self):
        with patch.object(fixture, "_check_features") as parser:
            for candidate in (None, self.payload.decode(), bytearray(self.payload),
                              self.payload[:-1], self.payload + b"\n"):
                self.assertFalse(fixture.assess_fixture(candidate)["byte_identity_verified"])
            parser.assert_not_called()

    def test_same_size_corruption_before_parser(self):
        with patch.object(fixture, "_check_features") as parser:
            for candidate in (self.payload.replace(b"0.01", b"0.02", 1),
                              b"!" + self.payload[1:]):
                r = fixture.assess_fixture(candidate)
                self.assertEqual(r["reason"], "fixture_pin_mismatch")
                self.assertFalse(r["byte_identity_verified"])
            parser.assert_not_called()

    def test_builder_pin_drift(self):
        with patch.object(fixture, "_TEXT", "changed"):
            with self.assertRaisesRegex(ValueError, "fixture_pin_mismatch"):
                fixture.build_fixture()

    def test_parser_error_hold(self):
        with patch.object(fixture.json, "loads", side_effect=ValueError("error")):
            r = fixture.assess_fixture(self.payload)
        self.assertTrue(r["byte_identity_verified"])
        self.assertFalse(r["synthetic_features_verified"])
        self.assertEqual(r["decision"], "HOLD")

    def test_parser_wrong_type_hold(self):
        parsed = json.loads(self.payload)
        parsed["features"][0]["geometry"]["coordinates"][0] = False
        with patch.object(fixture.json, "loads", return_value=parsed):
            self.assertFalse(fixture.assess_fixture(self.payload)["synthetic_geometry_verified"])

    def test_parser_wrong_structure_hold(self):
        parsed = json.loads(self.payload)
        parsed["features"][1]["geometry"]["coordinates"][0].pop()
        with patch.object(fixture.json, "loads", return_value=parsed):
            self.assertFalse(fixture.assess_fixture(self.payload)["synthetic_geometry_verified"])

    def test_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate_key"):
            fixture._check_features(b'{"type": "a", "type": "b"}')

    def test_nonfinite_constants_rejected(self):
        for token in (b"NaN", b"Infinity", b"-Infinity"):
            with self.assertRaisesRegex(ValueError, "nonfinite_constant"):
                fixture._check_features(token)


if __name__ == "__main__":
    unittest.main()
