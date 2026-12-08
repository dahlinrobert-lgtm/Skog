import ast
import unittest
from pathlib import Path


class SentinelPlannedHarvestWorkflowTests(unittest.TestCase):
    def test_workflow_runs_probe_as_package_module(self):
        workflow = Path(".github/workflows/sentinel-planned-harvest-stac-pilot.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "python -m scripts.probe_sentinel_planned_harvest_stac",
            workflow,
        )
        self.assertNotIn(
            "python scripts/probe_sentinel_planned_harvest_stac.py",
            workflow,
        )

    def test_probe_module_imports_shared_archive_preparer(self):
        source = Path("scripts/probe_sentinel_planned_harvest_stac.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
        }
        self.assertIn("prepare_events", imports)
        self.assertTrue(
            any(
                isinstance(node, ast.ImportFrom)
                and node.module == "scripts.prepare_national_harvest_event_pilot"
                for node in ast.walk(tree)
            )
        )


if __name__ == "__main__":
    unittest.main()
