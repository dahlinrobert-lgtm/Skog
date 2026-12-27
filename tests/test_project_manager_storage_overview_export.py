import hashlib
import json
from pathlib import Path
import unittest

from scripts import project_manager_storage_overview_export as e

DOCS = Path(__file__).resolve().parents[1] / "docs"
INPUTS = tuple((DOCS / name).read_bytes() for name in (
    "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json",
    "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_EXTENSION_V1.json",
    "SKOGSSIKT_GD9_5_RECOVERY_PRIORITY_V1.json",
    "SKOGSSIKT_GD9_5_RECOVERY_GATES_V1.json",
))


class StorageExportTests(unittest.TestCase):
    def test_exact_export(self):
        raw = e.export_storage_overview(*INPUTS)
        self.assertEqual(len(raw), 23948)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "4b6db685f8cf900eca41ceea415f1e57226da5f82524b34d096a539b230a0197")
        self.assertEqual(raw, e.export_storage_overview(*INPUTS))
        self.assertEqual(raw, json.dumps(json.loads(raw), sort_keys=True, separators=(",", ":"),
                                         ensure_ascii=True, allow_nan=False).encode("ascii"))
        model = json.loads(raw)
        self.assertEqual(model["summary"]["documented_aliases"], 21)
        self.assertEqual(model["summary"]["unresolved_gate_requirements"], 96)
        self.assertIs(model["operation_allowed"], False)

    def test_each_bad_input_has_no_export(self):
        for index, exact in enumerate(INPUTS):
            for bad in (None, b"", exact+b"\n", bytearray(exact), b"private-secret"):
                raws = list(INPUTS)
                raws[index] = bad
                self.assertIsNone(e.export_storage_overview(*raws))

    def test_provenance_matches_consumer(self):
        self.assertEqual(e.SOURCE_REPOSITORY, "dahlinrobert-lgtm/Skog")
        self.assertEqual(e.SOURCE_COMMIT, "4e26c5f383ace2f49cca53597103979838b09fbe")
