from __future__ import annotations

import gzip
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.benchmark_completed_harvest_staging import run_benchmark


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def feature(oid):
    return {
        "attributes": {"OBJECTID": oid, "Arealha": 1.25},
        "geometry": {"rings": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
    }


class FakeSession:
    def __init__(self, ids=(1, 2, 3)):
        self.ids = list(ids)
        self.headers = {}
        self.posts = []

    def get(self, url, params, timeout):
        if params.get("where") == "1=0":
            return FakeResponse({"objectIdField": "OBJECTID"})
        return FakeResponse({"objectIds": self.ids})

    def post(self, url, data, timeout):
        requested = [int(value) for value in data["objectIds"].split(",")]
        self.posts.append(requested)
        return FakeResponse({"features": [feature(value) for value in requested]})


class StagingBenchmarkTests(unittest.TestCase):
    def test_cli_script_imports_sibling_probe_module(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "benchmark_completed_harvest_staging.py"
        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--staging-root", result.stdout)

    def test_stages_batches_and_reports_sizes_without_feature_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession()
            report = run_benchmark(
                tmp, "test-run", sample_size=3, batch_size=2, delay=0,
                session=session, sleep=lambda _: None,
            )
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["totals"]["feature_count"], 3)
            self.assertEqual(len(session.posts), 2)
            self.assertNotIn("features", report)
            files = sorted((Path(tmp) / "test-run").glob("batch-*.jsonl.gz"))
            self.assertEqual(len(files), 2)
            self.assertTrue(gzip.decompress(files[0].read_bytes()).startswith(b'{"attributes"'))

    def test_maximum_sample_size_10000_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(ids=range(1, 10001))
            report = run_benchmark(
                tmp, "max-sample-run", sample_size=10000, batch_size=100,
                delay=0, session=session, sleep=lambda _: None,
            )
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["sample"]["actual_count"], 10000)
            self.assertEqual(report["sample"]["batch_count"], 100)
            self.assertEqual(len(session.posts), 100)

    def test_sample_size_above_maximum_is_rejected_before_source_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession()
            with self.assertRaisesRegex(ValueError, "between 1 and 10000"):
                run_benchmark(
                    tmp, "too-large-run", sample_size=10001, batch_size=100,
                    delay=0, session=session, sleep=lambda _: None,
                )
            self.assertEqual(session.posts, [])

    def test_completed_checkpoint_resumes_without_refetching_batches(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession()
            first = run_benchmark(tmp, "resume-run", 3, 2, 0, session, lambda _: None)
            first_post_count = len(session.posts)
            second = run_benchmark(tmp, "resume-run", 3, 2, 0, session, lambda _: None)
            self.assertEqual(first["fingerprint_sha256"], second["fingerprint_sha256"])
            self.assertEqual(len(session.posts), first_post_count)

    def test_fingerprint_mismatch_refuses_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession()
            run_benchmark(tmp, "mismatch-run", 3, 2, 0, session, lambda _: None)
            with self.assertRaisesRegex(RuntimeError, "fingerprint mismatch"):
                run_benchmark(tmp, "mismatch-run", 3, 1, 0, session, lambda _: None)

    def test_corrupt_staged_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession()
            run_benchmark(tmp, "corrupt-run", 3, 2, 0, session, lambda _: None)
            staged = Path(tmp) / "corrupt-run" / "batch-00001.jsonl.gz"
            staged.write_bytes(b"not gzip")
            with self.assertRaisesRegex(RuntimeError, "Cannot read staged batch"):
                run_benchmark(tmp, "corrupt-run", 3, 2, 0, session, lambda _: None)


if __name__ == "__main__":
    unittest.main()
