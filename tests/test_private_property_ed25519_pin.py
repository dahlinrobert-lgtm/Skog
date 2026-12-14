import copy
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_ed25519_pin import issue, verify
from scripts.private_property_authenticated_pin import issue as hmac_issue


class Ed25519PinTests(unittest.TestCase):
    def setUp(self):
        self.private = Ed25519PrivateKey.generate()
        self.public = self.private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.pin = ("a"*64, "b"*64, "c"*64, "d"*64, "v1")
        self.envelope = issue(self.pin, 2, private_key=self.private)

    def verify(self, envelope, generation=2, key=None):
        return verify(envelope, trusted_key=self.public if key is None else key,
                      expected_generation=generation)

    def test_public_only_verification(self):
        self.assertEqual(self.verify(self.envelope), self.pin)
        with self.assertRaises(ValueError):
            issue(self.pin, 2, private_key=self.public)

    def test_wrong_issuer(self):
        other = Ed25519PrivateKey.generate()
        with self.assertRaises(ValueError):
            self.verify(issue(self.pin, 2, private_key=other))
        e = copy.deepcopy(self.envelope)
        e["public_key"] = self.public.hex()
        with self.assertRaises(ValueError):
            self.verify(e)

    def test_each_field_tamper(self):
        for i in range(5):
            e = copy.deepcopy(self.envelope)
            e["body"]["pin"][i] = "f"*64 if i < 4 else "v2"
            with self.assertRaises(ValueError):
                self.verify(e)
        for field, value in (("schema", True), ("scope", "production"), ("generation", 3)):
            e = copy.deepcopy(self.envelope)
            e["body"][field] = value
            with self.assertRaises(ValueError):
                self.verify(e, 3 if field == "generation" else 2)

    def test_signature_and_generation(self):
        for sig in ("0"*128, "a"*127, "A"*128, None):
            with self.assertRaises(ValueError):
                self.verify({**self.envelope, "signature": sig})
        for generation in (1, 3, True):
            with self.assertRaises(ValueError):
                self.verify(self.envelope, generation)

    def test_no_hmac_downgrade(self):
        with self.assertRaises(ValueError):
            self.verify(hmac_issue(self.pin, 2, fixture_key=self.public))

    def test_canonical_order(self):
        e = copy.deepcopy(self.envelope)
        e["body"] = dict(reversed(list(e["body"].items())))
        self.assertEqual(self.verify(e), self.pin)
