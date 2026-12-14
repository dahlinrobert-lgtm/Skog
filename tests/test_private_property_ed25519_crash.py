"""Synthetic Ed25519 SQLite crash boundaries; no power-loss durability claim."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_ed25519_ledger import provision, accept
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_issuer_lifecycle import change_issuer


def public(private):
    return private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


class Ed25519CrashBoundaryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "ledger.sqlite3"
        self.key = Ed25519PrivateKey.generate()
        self.trust = public(self.key)
        self.replacement = Ed25519PrivateKey.generate()
        self.other = public(self.replacement)
        provision(self.path, trusted_key=self.trust)
        self.pin = ("a" * 64, "b" * 64, "c" * 64, "d" * 64, "v1")
        self.accept(self.pin, 2)

    def accept(self, pin, generation):
        return accept(self.path, issue(pin, generation, private_key=self.key),
                      trusted_key=self.trust, expected_generation=generation)

    def child_exit(self, code, *args):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
        result = subprocess.run([sys.executable, "-c", code, *map(str, args)],
                                capture_output=True, timeout=20, env=env)
        self.assertEqual(result.returncode, 73, result.stderr.decode(errors="replace"))

    def test_signed_admission_exit_before_commit_preserves_old_generation(self):
        child = """
import os,sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts import private_property_ed25519_ledger as ledger
from scripts.private_property_ed25519_pin import issue
def die(db): os._exit(73)
ledger._commit=die
key=Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sys.argv[2]))
pin=('a'*64,'b'*64,'c'*64,'d'*64,'v2')
ledger.accept(sys.argv[1],issue(pin,3,private_key=key),
              trusted_key=key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw),expected_generation=3)
"""
        from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
        seed = self.key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()).hex()
        self.child_exit(child, self.path, seed)
        self.assertEqual(self.accept(self.pin, 2), self.pin)
        self.assertEqual(self._state()[0], 2)

    def test_signed_admission_exit_after_commit_keeps_new_generation(self):
        child = """
import os,sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts import private_property_ed25519_ledger as ledger
from scripts.private_property_ed25519_pin import issue
def die(db): db.commit(); os._exit(73)
ledger._commit=die
key=Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sys.argv[2]))
pin=('a'*64,'b'*64,'c'*64,'d'*64,'v2')
ledger.accept(sys.argv[1],issue(pin,3,private_key=key),
              trusted_key=key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw),expected_generation=3)
"""
        from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
        seed = self.key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption()).hex()
        self.child_exit(child, self.path, seed)
        self.assertEqual(self._state()[0], 3)
        with self.assertRaises(ValueError):
            self.accept(self.pin, 2)
        accepted = ("a" * 64, "b" * 64, "c" * 64, "d" * 64, "v2")
        self.assertEqual(self.accept(accepted, 3), accepted)

    def test_rotation_exit_before_commit_preserves_current_issuer(self):
        child = """
import os,sqlite3,sys
from scripts.private_property_issuer_lifecycle import change_issuer
class Die(sqlite3.Connection):
    def __exit__(self,kind,value,tb):
        if kind is None: os._exit(73)
        return super().__exit__(kind,value,tb)
orig=sqlite3.connect
def connect(*a,**kw):
    kw['factory']=Die
    return orig(*a,**kw)
sqlite3.connect=connect
change_issuer(sys.argv[1],expected_current=bytes.fromhex(sys.argv[2]),
              replacement=bytes.fromhex(sys.argv[3]))
"""
        self.child_exit(child, self.path, self.trust.hex(), self.other.hex())
        self.assertEqual(self._issuer(), self.trust)
        self.assertEqual(self.accept(self.pin, 2), self.pin)

    def test_rotation_revocation_exit_after_commit_is_monotone(self):
        child = """
import os,sqlite3,sys
from scripts.private_property_issuer_lifecycle import change_issuer
class Die(sqlite3.Connection):
    def __exit__(self,kind,value,tb):
        result=super().__exit__(kind,value,tb)
        if kind is None: os._exit(73)
        return result
orig=sqlite3.connect
def connect(*a,**kw):
    kw['factory']=Die
    return orig(*a,**kw)
sqlite3.connect=connect
change_issuer(sys.argv[1],expected_current=bytes.fromhex(sys.argv[2]),
              replacement=bytes.fromhex(sys.argv[3]))
"""
        self.child_exit(child, self.path, self.trust.hex(), self.other.hex())
        self.assertEqual(self._issuer(), self.other)
        with self.assertRaises(ValueError):
            self.accept(self.pin, 2)
        with self.assertRaises(ValueError):
            change_issuer(self.path, expected_current=self.other,
                          replacement=self.trust)
        self.assertEqual(self._state()[0], 2)
        self.assertEqual(self._rotation_floor(), 2)

    def _state(self):
        import sqlite3
        with sqlite3.connect(self.path) as db:
            return db.execute("SELECT generation,pin FROM state WHERE id=1").fetchone()

    def _issuer(self):
        import sqlite3, hashlib
        with sqlite3.connect(self.path) as db:
            record = db.execute("SELECT fingerprint FROM issuer").fetchone()
            for candidate in (self.trust, self.other):
                if record == (hashlib.sha256(candidate).hexdigest(),):
                    return candidate
            return None

    def _rotation_floor(self):
        import sqlite3
        with sqlite3.connect(self.path) as db:
            return db.execute("SELECT generation FROM rotation_floor").fetchone()[0]
