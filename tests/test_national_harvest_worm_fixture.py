import tempfile
import unittest
from pathlib import Path

from scripts.national_harvest_worm_fixture import build_fixture, verify_fixture


class NationalHarvestWormFixtureTests(unittest.TestCase):
    def test_builds_and_verifies_synthetic_full_delta_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixture"
            built = build_fixture(root, "synthetic/worm-chain-test")
            self.assertTrue(built["manifest"]["synthetic_only"])
            self.assertEqual(len(built["manifest"]["objects"]), 4)
            verified = verify_fixture(root)
            self.assertEqual(verified["status"], "ok")
            self.assertEqual(verified["objects_verified"], 4)

    def test_verification_fails_when_payload_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixture"
            build_fixture(root, "synthetic/worm-chain-test")
            target = root / "latest.json.gz"
            target.write_bytes(target.read_bytes() + b"tamper")
            with self.assertRaisesRegex(RuntimeError, "Byte count mismatch|SHA-256 mismatch"):
                verify_fixture(root)


if __name__ == "__main__":
    unittest.main()
