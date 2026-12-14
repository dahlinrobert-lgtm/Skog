import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_admin_intent import body, issue, verify


class AdminIntentTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.intent = body("a"*64, 1, 2, "b"*64, "c"*64, "rotate")

    def check(self, envelope, expected=None, key=None):
        return verify(envelope, trusted_admin=self.public if key is None else key,
                      expected_intent=self.intent if expected is None else expected)

    def test_exact_intent(self):
        self.assertEqual(self.check(issue(self.intent, private_key=self.key)), self.intent)

    def test_wrong_admin(self):
        other = Ed25519PrivateKey.generate()
        with self.assertRaises(ValueError):
            self.check(issue(self.intent, private_key=other))

    def test_tampering(self):
        envelope = issue(self.intent, private_key=self.key)
        envelope["body"]["replacement"] = "d"*64
        with self.assertRaises(ValueError):
            self.check(envelope, envelope["body"])

    def test_stale_epoch_generation_or_wrong_ledger(self):
        envelope = issue(self.intent, private_key=self.key)
        for field, value in (("epoch", 2), ("generation", 3), ("ledger_id", "d"*64)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check(envelope, dict(self.intent, **{field: value}))

    def test_recovery_requires_empty_current(self):
        recovery = body("a"*64, 2, 2, None, "d"*64, "recover")
        self.assertEqual(self.check(issue(recovery, private_key=self.key), recovery), recovery)
        with self.assertRaises(ValueError):
            body("a"*64, 2, 2, "b"*64, "d"*64, "recover")

    def test_strict_types_and_actions(self):
        for changes in ({"epoch": True}, {"generation": -1}, {"replacement": "b"*64},
                        {"action": "revoke"}, {"ledger_id": "bad"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                issue(dict(self.intent, **changes), private_key=self.key)
