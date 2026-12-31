"""Offline qualification contract tests; never execute pip or fetch packages."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from scripts import samrad_combined_bootstrap_probe as probe


def report():
    return {"version": "1", "install": [
        {"metadata": {"name": name, "version": version},
         "requested": name in probe.DIRECT, "is_direct": False, "is_yanked": False,
         "download_info": {"url": "https://files.pythonhosted.org/packages/synthetic.whl",
                           "archive_info": {"hashes": {"sha256": "a"*64}}}}
        for name, version in probe.EXPECTED.items()]}


class BootstrapContractTests(unittest.TestCase):
    def test_exact_closure_wheel_provenance(self):
        selected = probe.selected_wheels(report())
        self.assertEqual(set(selected), set(probe.EXPECTED))
        self.assertEqual(sum(row["requested"] for row in selected.values()), 4)
        self.assertEqual(selected["typing-extensions"]["version"], "4.16.0")
        self.assertNotIn("url", repr(selected))

    def test_reject_wrong_closure(self):
        for mutation in ("duplicate", "missing", "extra", "name", "version", "requested", "direct", "yanked"):
            with self.subTest(mutation=mutation):
                value = report()
                item = value["install"][0]
                if mutation == "duplicate": value["install"][-1] = copy.deepcopy(item)
                elif mutation == "missing": value["install"].pop()
                elif mutation == "extra": value["install"].append(copy.deepcopy(item))
                elif mutation == "name": item["metadata"]["name"] = "unknown"
                elif mutation == "version": item["metadata"]["version"] = "0.0"
                elif mutation == "requested": item["requested"] = not item["requested"]
                elif mutation == "direct": item["is_direct"] = True
                elif mutation == "yanked": item["is_yanked"] = True
                with self.assertRaises((ValueError, KeyError)):
                    probe.selected_wheels(value)

    def test_reject_unreviewed_wheel_metadata(self):
        for url in ("http://files.pythonhosted.org/a.whl", "https://example.com/a.whl",
                    "https://files.pythonhosted.org/a.tar.gz", "https://files.pythonhosted.org/a.whl?x=1",
                    "https://files.pythonhosted.org@elsewhere.com/a.whl"):
            value = report()
            value["install"][0]["download_info"]["url"] = url
            with self.assertRaises(ValueError):
                probe.selected_wheels(value)
        value = report()
        value["install"][0]["download_info"]["archive_info"]["hashes"]["sha256"] = "not-a-hash"
        with self.assertRaises(ValueError):
            probe.selected_wheels(value)

    def test_installed_isolation_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp).resolve()
            def dist(name, version, path=prefix):
                item = Mock()
                item.metadata = {"Name": name}
                item.version = version
                item.locate_file.return_value = path
                return item
            good = [dist(name, version) for name, version in probe.EXPECTED.items()]
            good += [dist("pip", "26.3")]
            self.assertEqual(set(probe.installed_inventory(good, prefix)), set(probe.EXPECTED) | {"pip"})
            for bad in (good[:-1], good + [good[0]], good + [dist("surprise", "1")],
                        [dist("shapely", "0")]+good[1:],
                        [dist("shapely", probe.EXPECTED["shapely"], prefix.parent)]+good[1:]):
                with self.assertRaises(ValueError):
                    probe.installed_inventory(bad, prefix)

    def test_unqualified_local_process_holds(self):
        with patch.dict("os.environ", {}, clear=True), patch.object(probe, "observe_runtime") as observation:
            result = probe.probe()
            self.assertEqual(result["status"], "HOLD")
            self.assertEqual(result["reason"], "isolation_hold")
            observation.assert_not_called()
        self.assertFalse(result["data_read_authorized"])
        self.assertFalse(result["publication_authorized"])

    def test_workflow_shared_route_and_inert_live(self):
        path = probe.ROOT / ".github"
        qualification = (path/"workflows/samrad-combined-bootstrap-qualification.yml").read_text()
        live = (path/"workflows/samrad-combined-replay-audit.yml").read_text()
        route = (path/"ci/samrad-combined-bootstrap.sh").read_text()
        self.assertIn("pull_request:", qualification)
        for token in ("workflow_dispatch:", "schedule:", "pull_request_target:", "GITHUB_TOKEN:",
                      "upload-artifact", "contents: write", "samrad_combined_audit_cli"):
            self.assertNotIn(token, qualification)
        for workflow in (qualification, live):
            self.assertIn("bash .github/ci/samrad-combined-bootstrap.sh", workflow)
            self.assertIn('python-version: "3.12.16"', workflow)
            self.assertIn("persist-credentials: false", workflow)
        self.assertIn("if: ${{ false }}", live)
        self.assertIn("EXPECTED_EXECUTION_SHA: UNBOUND", live)
        self.assertIn("ref: UNBOUND", live)
        for token in ("--index-url https://pypi.org/simple", "--only-binary=:all:", "--retries 0",
                      "--no-cache-dir", "timeout --kill-after=5s 180s", "samrad_combined_bootstrap_probe"):
            self.assertIn(token, route)
        constraints = (path/"ci/samrad-combined-runtime-constraints.txt").read_text().splitlines()
        self.assertEqual(dict(line.split("==") for line in constraints), probe.EXPECTED)


if __name__ == "__main__":
    unittest.main()
