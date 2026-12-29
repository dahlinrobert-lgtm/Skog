"""No inference or provisional labels needed for the two-file handoff."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import diary_nature_title_d25_review_handoff as handoff


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="synthetic-review-handoff-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "review"

    def test_exact_two_files_and_no_authority(self):
        result = handoff.prepare_handoff(self.dest)
        self.assertEqual(result["cases"], 96)
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["inference_count"], 0)
        for k in ("review_received", "dispatch_allowed", "independence_verified",
                  "gold_frozen", "scoring_allowed", "production_allowed"):
            self.assertFalse(result[k])
        self.assertEqual(set(p.name for p in self.dest.iterdir()),
                         {handoff.PACKET_NAME, handoff.RUBRIC_NAME})
        self.assertEqual(result, handoff.verify_handoff(self.dest))

    def test_existing_directory_never_overwritten(self):
        self.dest.mkdir()
        (self.dest / "keep").write_text("fixture")
        with self.assertRaises(FileExistsError):
            handoff.prepare_handoff(self.dest)
        self.assertEqual([p.name for p in self.dest.iterdir()], ["keep"])

    def test_missing_extra_or_mutated_output_rejected(self):
        handoff.prepare_handoff(self.dest)
        p = self.dest / handoff.PACKET_NAME
        original = p.read_bytes()
        p.write_bytes(original + b"\n")
        with self.assertRaises(ValueError):
            handoff.verify_handoff(self.dest)
        p.write_bytes(original)
        (self.dest / "other.json").write_text("{}")
        with self.assertRaises(ValueError):
            handoff.verify_handoff(self.dest)
        (self.dest / "other.json").unlink()
        p.unlink()
        with self.assertRaises(ValueError):
            handoff.verify_handoff(self.dest)

    def test_source_pins_before_creation_and_no_label_file(self):
        source = self.root / "source"
        for relative in (handoff.intake.pre.PACKET, handoff.intake.RUBRIC):
            dest = source / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((handoff.intake.pre.ROOT / relative).read_bytes())
        self.assertFalse((source / handoff.intake.pre.LABELS).exists())
        with patch.object(handoff.intake.pre, "ROOT", source):
            handoff.prepare_handoff(self.dest)
            (source / handoff.intake.RUBRIC).write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                handoff.prepare_handoff(self.root / "bad")
        self.assertFalse((self.root / "bad").exists())

    def test_relative_destination_rejected(self):
        with self.assertRaises(ValueError):
            handoff.prepare_handoff(Path("relative"))

    def test_linked_output_rejected_even_with_exact_bytes(self):
        handoff.prepare_handoff(self.dest)
        p = self.dest / handoff.RUBRIC_NAME
        target = self.root / "copy"
        target.write_bytes(p.read_bytes())
        p.unlink()
        try:
            p.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("local symlinks unsupported")
        with self.assertRaises(ValueError):
            handoff.verify_handoff(self.dest)


if __name__ == "__main__":
    unittest.main()
