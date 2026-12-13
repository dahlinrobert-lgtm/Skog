import tempfile
import unittest
from pathlib import Path
from scripts.harvest_national_replay_cli import run

class NationalReplayCLITests(unittest.TestCase):
    def test_wrong_size_no_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "national-harvest.json").write_bytes(b"{}")
            output = root / "report.json"
            with self.assertRaisesRegex(ValueError, "export size mismatch"):
                run(root, output)
            self.assertFalse(output.exists())

    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "report.json"
            output.write_text("existing")
            with self.assertRaisesRegex(ValueError, "output already exists"):
                run(root, output)
            self.assertEqual(output.read_text(), "existing")
