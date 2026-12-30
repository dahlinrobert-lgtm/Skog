
from __future__ import annotations

import sys
import json
import tempfile
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import collect_samrad as collector
from collect_samrad import (
    PAGE_SIZE,
    query_envelope,
    query_params,
    fetch_layer,
    filter_to_radius,
    build_small_manifest,
)  # noqa: E402


class FakeResponse:
    def __init__(self, payload, url="https://example.test/query"):
        self.payload = payload
        self.url = url

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = []

    def get(self, url, params, timeout, headers):
        self.calls.append(params)
        return FakeResponse(self.payloads.pop(0), url)


def feature(oid, lon=19.66455, lat=63.74646):
    return {
        "type": "Feature",
        "id": oid,
        "properties": {
            "ObjectId": oid,
            "Beteckn": f"S {oid}-2026",
            "UUID": f"uuid-{oid}",
        },
        "geometry": {
            "type": "Point",
            "coordinates": [lon, lat],
        },
    }


class SamradCollectorTests(unittest.TestCase):

    def test_workflow_checks_out_pr_head_but_main_for_non_pr_runs(self):
        workflow = (
            ROOT / ".github" / "workflows" / "collect-samrad.yml"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "ref: ${{ github.event.pull_request.head.sha || 'main' }}",
            workflow,
        )

    def test_query_envelope_contains_area_center(self):
        env = query_envelope(63.74646, 19.66455, 10000)

        self.assertLess(env["xmin"], 19.66455)
        self.assertGreater(env["xmax"], 19.66455)
        self.assertLess(env["ymin"], 63.74646)
        self.assertGreater(env["ymax"], 63.74646)

    def test_query_params_are_ordered_and_paged(self):
        params = query_params(
            {"xmin": 1, "ymin": 2, "xmax": 3, "ymax": 4},
            600,
        )

        self.assertEqual(params["resultOffset"], "600")
        self.assertEqual(params["resultRecordCount"], str(PAGE_SIZE))
        self.assertEqual(params["orderByFields"], "ObjectId")

    def test_fetch_layer_reads_multiple_pages_and_deduplicates(self):
        first = [feature(i) for i in range(PAGE_SIZE)]
        second = [
            feature(PAGE_SIZE),
            feature(PAGE_SIZE + 1),
        ]

        session = FakeSession([
            {
                "features": first,
                "exceededTransferLimit": True,
            },
            {
                "features": second,
                "exceededTransferLimit": False,
            },
        ])

        result = fetch_layer(
            session,
            "points",
            "https://example.test/query",
            {"xmin": 19, "ymin": 63, "xmax": 20, "ymax": 64},
        )

        self.assertEqual(result["records_fetched"], PAGE_SIZE + 2)
        self.assertEqual(len(session.calls), 2)
        self.assertEqual(
            session.calls[1]["resultOffset"],
            str(PAGE_SIZE),
        )

    def test_fetch_layer_rejects_page_without_stable_id(self):
        session = FakeSession([
            {
                "features": [
                    {
                        "type": "Feature",
                        "properties": {},
                        "geometry": None,
                    }
                ]
            }
        ])

        with self.assertRaises(RuntimeError):
            fetch_layer(
                session,
                "points",
                "https://example.test/query",
                {"xmin": 19, "ymin": 63, "xmax": 20, "ymax": 64},
            )

    def test_filter_to_radius_keeps_only_intersecting_features(self):
        collection = {
            "features": [
                feature(1),
                feature(2, lon=20.5, lat=64.5),
            ]
        }

        result = filter_to_radius(
            collection,
            63.74646,
            19.66455,
            10000,
        )

        self.assertEqual(
            [f["id"] for f in result["features"]],
            [1],
        )
        self.assertEqual(result["records_in_scope"], 1)

    def test_filter_to_radius_counts_missing_and_invalid_geometries(self):
        collection = {
            "features": [
                feature(1),
                {
                    "type": "Feature",
                    "id": 2,
                    "properties": {},
                    "geometry": None,
                },
                {
                    "type": "Feature",
                    "id": 3,
                    "properties": {},
                    "geometry": {
                        "type": "Unsupported",
                        "coordinates": [],
                    },
                },
            ]
        }

        result = filter_to_radius(
            collection,
            63.74646,
            19.66455,
            10000,
        )

        self.assertEqual(result["records_in_scope"], 1)
        self.assertEqual(result["records_missing_geometry"], 1)
        self.assertEqual(result["records_geometry_error"], 1)

    @staticmethod
    def clean_snapshot():
        return {
            "source_id": "skogsstyrelsen.samrad",
            "status": "success",
            "checked_at": "2026-11-24T17:58:36Z",
            "scope_hash": "scope-hash",
            "scope": {"radius_m": 10000},
            "layers": {
                name: {"status": "success", "features": [{}, {}, {}]}
                for name in ("points", "lines", "areas")
            },
            "counts": {
                name: {
                    "pages": 1,
                    "records_fetched_in_envelope": 4,
                    "records_in_scope": 3,
                    "records_outside_scope": 1,
                    "records_missing_geometry": 0,
                    "records_geometry_error": 0,
                }
                for name in ("points", "lines", "areas")
            },
        }

    def test_small_manifest_is_complete_only_for_all_three_clean_layers(self):
        result = self.clean_snapshot()
        manifest = build_small_manifest(
            result,
            "data/samrad_snapshots/test.json.gz",
            123,
            "a" * 64,
        )

        self.assertEqual(
            manifest["completeness_status"],
            "complete_for_configured_scope",
        )
        self.assertFalse(manifest["source_total_reconciled"])
        self.assertEqual(
            manifest["layers"]["points"]["pagination_status"],
            "exhausted",
        )

        result["counts"]["lines"]["records_geometry_error"] = 1

        partial = build_small_manifest(
            result,
            "data/samrad_snapshots/test.json.gz",
            123,
            "a" * 64,
        )

        self.assertEqual(
            partial["completeness_status"],
            "partial_or_unknown",
        )
        self.assertEqual(
            partial["layers"]["lines"]["status"],
            "partial_or_unknown",
        )


    def test_manifest_rejects_reproduced_s2_gaps(self):
        for mutation in ("count", "negative", "bool", "partial"):
            with self.subTest(mutation=mutation):
                result = self.clean_snapshot()
                if mutation == "count":
                    result["counts"]["lines"]["records_fetched_in_envelope"] = 5
                elif mutation == "negative":
                    result["counts"]["lines"]["records_outside_scope"] = -1
                    result["counts"]["lines"]["records_fetched_in_envelope"] = 2
                elif mutation == "bool":
                    result["counts"]["lines"]["pages"] = True
                else:
                    result["status"] = "partial"
                manifest = build_small_manifest(result, "synthetic", 123, "a" * 64)
                self.assertEqual(manifest["status"], "partial")
                self.assertTrue(manifest["completeness_reason_codes"])

    def test_invalid_or_failed_attempt_keeps_existing_files(self):
        for mode in ("partial", "transport"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                data = root / "data"
                data.mkdir()
                snapshots = data / "samrad_snapshots"
                snapshots.mkdir()
                latest = data / "samrad_latest.json"
                manifest = data / "samrad_latest_manifest.json"
                archive = snapshots / "previous.json.gz"
                for file in (latest, manifest, archive):
                    file.write_bytes(b"synthetic previous")
                cfg = root / "area.json"
                cfg.write_text("{}", encoding="utf-8")
                result = self.clean_snapshot()
                result["status"] = "partial"
                with patch.multiple(collector, ROOT=root, DATA=data,
                                    SNAPSHOTS=snapshots, LATEST=latest, CONFIG_PATH=cfg), \
                     patch.object(collector, "collect", return_value=result,
                                  side_effect=RuntimeError("synthetic transport") if mode == "transport" else None), \
                     redirect_stdout(StringIO()) as out:
                    self.assertEqual(collector.main(), 1)
                self.assertEqual(json.loads(out.getvalue())["status"],
                                 "partial" if mode == "partial" else "failed")
                self.assertEqual(list(snapshots.iterdir()), [archive])
                for file in (latest, manifest, archive):
                    self.assertEqual(file.read_bytes(), b"synthetic previous")

    def test_complete_attempt_writes_manifest_and_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            snapshots = data / "samrad_snapshots"
            cfg = root / "area.json"
            cfg.write_text("{}", encoding="utf-8")
            latest = data / "samrad_latest.json"
            result = self.clean_snapshot()
            with patch.multiple(collector, ROOT=root, DATA=data,
                                SNAPSHOTS=snapshots, LATEST=latest, CONFIG_PATH=cfg), \
                 patch.object(collector, "collect", return_value=result), redirect_stdout(StringIO()):
                self.assertEqual(collector.main(), 0)
            manifest = json.loads((data / "samrad_latest_manifest.json").read_text())
            self.assertEqual(manifest["status"], "success")
            self.assertEqual(json.loads(latest.read_text()), result)
            archive = root / manifest["snapshot"]["path"]
            self.assertEqual(collector.sha256_file(archive), manifest["snapshot"]["sha256"])
            self.assertEqual(archive.stat().st_size, manifest["snapshot"]["bytes"])

    def test_archive_collision_keeps_existing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = root / "data"
            snapshots = data / "samrad_snapshots"
            snapshots.mkdir(parents=True)
            latest = data / "samrad_latest.json"
            manifest = data / "samrad_latest_manifest.json"
            archive = snapshots / "samrad_20261124T175836Z.json.gz"
            for file in (latest, manifest, archive):
                file.write_bytes(b"synthetic previous")
            cfg = root / "area.json"
            cfg.write_text("{}", encoding="utf-8")
            with patch.multiple(collector, ROOT=root, DATA=data,
                                SNAPSHOTS=snapshots, LATEST=latest, CONFIG_PATH=cfg), \
                 patch.object(collector, "collect", return_value=self.clean_snapshot()):
                with self.assertRaises(FileExistsError):
                    collector.main()
            for file in (latest, manifest, archive):
                self.assertEqual(file.read_bytes(), b"synthetic previous")
            self.assertEqual(list(snapshots.iterdir()), [archive])

    def test_monthly_source_audit_pr_includes_samrad_latest_manifest(self):
        workflow = (
            ROOT / ".github" / "workflows" / "skogsstyrelsen-monthly-source-audit.yml"
        ).read_text(encoding="utf-8")
        add_paths = workflow.split("add-paths:", 1)[1].split("commit-message:", 1)[0]

        self.assertIn("data/samrad_latest_manifest.json", add_paths)


if __name__ == "__main__":
    unittest.main()
