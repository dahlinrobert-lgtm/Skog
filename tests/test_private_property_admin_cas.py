import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_admin_intent import body, issue
from scripts.private_property_admin_cas import apply
from scripts.private_property_issuer_lifecycle import fingerprint, change_issuer
from scripts.private_property_ed25519_ledger import provision, accept
from scripts.private_property_ed25519_pin import issue as sign_pin


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


class AdminCASTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger"
        self.admin = Ed25519PrivateKey.generate()
        self.old = Ed25519PrivateKey.generate()
        self.new = Ed25519PrivateKey.generate()
        self.id = "a"*64
        provision(self.path, trusted_key=public(self.old), admin_key=public(self.admin), ledger_id=self.id)

    def signed(self, epoch, current, replacement, action, generation=0):
        return issue(body(self.id, epoch, generation,
                          fingerprint(public(current)) if current else None,
                          fingerprint(public(replacement)) if replacement else None,
                          action), private_key=self.admin)

    def apply(self, envelope, replacement=None):
        return apply(self.path, envelope, trusted_admin=public(self.admin),
                     ledger_id=self.id, replacement=public(replacement) if replacement else None)

    def state(self):
        with sqlite3.connect(self.path) as db:
            return tuple(db.execute(q).fetchall() for q in (
                "SELECT * FROM admin_state", "SELECT * FROM issuer",
                "SELECT * FROM revoked ORDER BY fingerprint", "SELECT * FROM rotation_floor",
                "SELECT * FROM state"))

    def test_replay_and_legacy_denied(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        self.assertEqual(self.apply(intent, self.new), 1)
        state = self.state()
        with self.assertRaises(ValueError):
            self.apply(intent, self.new)
        with self.assertRaises(ValueError):
            change_issuer(self.path, expected_current=public(self.new))
        self.assertEqual(self.state(), state)

    def test_revoke_recover_and_permanent_denial(self):
        self.apply(self.signed(0, self.old, None, "revoke"))
        state = self.state()
        with self.assertRaises(ValueError):
            self.apply(self.signed(1, None, self.old, "recover"), self.old)
        self.assertEqual(self.state(), state)
        self.assertEqual(self.apply(self.signed(1, None, self.new, "recover"), self.new), 2)
        pin = ("a"*64, "b"*64, "c"*64, "d"*64, "v1")
        self.assertEqual(accept(self.path, sign_pin(pin, 1, private_key=self.new),
                                trusted_key=public(self.new), expected_generation=1), pin)

    def test_generation_change_invalidates_intent(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        pin = ("a"*64, "b"*64, "c"*64, "d"*64, "v1")
        accept(self.path, sign_pin(pin, 1, private_key=self.old),
               trusted_key=public(self.old), expected_generation=1)
        state = self.state()
        with self.assertRaises(ValueError):
            self.apply(intent, self.new)
        self.assertEqual(self.state(), state)

    def test_concurrent_same_intent_only_one_commit(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        def attempt(_):
            try:
                return self.apply(intent, self.new)
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(attempt, range(2))), [1, None])

    def test_wrong_admin_or_ledger_preserves_state(self):
        intent = self.signed(0, self.old, self.new, "rotate")
        state = self.state()
        for key, identity in ((public(self.old), self.id), (public(self.admin), "b"*64)):
            with self.assertRaises(ValueError):
                apply(self.path, intent, trusted_admin=key, ledger_id=identity,
                      replacement=public(self.new))
        self.assertEqual(self.state(), state)

    def test_transaction_rolls_back_on_epoch_update_failure(self):
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TRIGGER reject_epoch BEFORE UPDATE ON admin_state BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        state = self.state()
        with self.assertRaises(sqlite3.IntegrityError):
            self.apply(self.signed(0, self.old, self.new, "rotate"), self.new)
        self.assertEqual(self.state(), state)
