import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "burn_archive", "scripts/collect_skogsstyrelsen_burn_areas.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


WORKFLOW = (Path(__file__).resolve().parents[1] / ".github/workflows/skogsstyrelsen-burn-area-archive.yml").read_text(encoding="utf-8")


class BurnAreaArchiveTests(unittest.TestCase):
    def test_hash_is_order_independent_for_json_objects(self):
        self.assertEqual(
            module.canonical_hash({"a": 1, "b": 2}),
            module.canonical_hash({"b": 2, "a": 1}),
        )

    def test_snapshot_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot.json.gz"
            payload = {"features": [{"attributes": {"OBJECTID": 7}}]}
            module.write_snapshot(path, payload)
            self.assertEqual(module.read_snapshot(path), payload)

    def test_required_schema_includes_actual_rest_fields(self):
        self.assertIn("BrandTyp", module.REQUIRED_FIELDS)
        self.assertIn("DatumBrand", module.REQUIRED_FIELDS)
        self.assertIn("ArealHa", module.REQUIRED_FIELDS)

    def test_layer_query_endpoint_is_used(self):
        self.assertTrue(module.LAYER_URL.endswith("/MapServer/0"))

    def test_post_request_builder_exists(self):
        self.assertTrue(callable(module.request_post_json))

    def test_workflow_uses_pull_request_publication_not_direct_main_push(self):
        self.assertIn("contents: write", WORKFLOW)
        self.assertIn("pull-requests: write", WORKFLOW)
        self.assertIn("uses: peter-evans/create-pull-request@v7", WORKFLOW)
        self.assertIn("branch: automation/skogsstyrelsen-burn-area-archive", WORKFLOW)
        self.assertIn("data/skogsstyrelsen-brandomraden/", WORKFLOW)
        self.assertNotIn("git push origin HEAD:main", WORKFLOW)

    def test_pull_request_validation_does_not_run_live_collection(self):
        self.assertIn("if: github.event_name != 'pull_request'", WORKFLOW)
        self.assertIn("if: github.event_name != 'pull_request' && github.ref == 'refs/heads/main'", WORKFLOW)

    def test_archive_workflow_remains_scheduled_and_manually_dispatchable(self):
        self.assertIn("workflow_dispatch:", WORKFLOW)
        self.assertIn('cron: "17 5 * * *"', WORKFLOW)


if __name__ == "__main__":
    unittest.main()
