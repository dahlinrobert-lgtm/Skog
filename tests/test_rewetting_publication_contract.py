"""Offline-only synthetic publication contract tests (no source or Azure access)."""
import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts import rewetting_publication_contract as contract

OLD = "2026-12-01T10:00:00+00:00"
NOW = "2026-12-17T10:00:00+00:00"
LAYER = "Synthetic rewetting layer"


def feature(oid, uuid, value=1):
    return {"attributes": {"OBJECTID": oid, "Uuid": uuid, "value": value},
            "geometry": {"rings": []}}


class PublicationContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.old = Path(self.temp.name) / "previous"
        self.new = Path(self.temp.name) / "candidate"
        self.old.mkdir()
        self.new.mkdir()
        self.features = [feature(1, "{A}"), feature(2, "B")]

    def snapshot(self, directory, items, timestamp=NOW, **overrides):
        payload = {"schema_version": 1, "source": contract.LAYER_URL,
                   "query_endpoint": contract.QUERY_URL, "layer_name": LAYER,
                   "spatial_reference": 3006, "observed_at": timestamp,
                   "feature_count": len(items), "features": items, **overrides}
        path = directory / contract.SNAPSHOT
        path.write_bytes(gzip.compress(json.dumps(payload).encode(), mtime=0))
        return path.read_bytes()

    def history(self, directory, raw):
        path = directory / contract.HISTORY
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(raw)

    def report(self, **overrides):
        return contract.build_report(**{
            "previous_dir": self.old, "candidate_dir": self.new,
            "observed_features": self.features,
            "expected_object_ids": [f["attributes"]["OBJECTID"] for f in self.features],
            "final_object_ids": [f["attributes"]["OBJECTID"] for f in self.features],
            "observed_at": NOW, "query_endpoint": contract.QUERY_URL,
            "query_where": "1=1", "spatial_filter": False, "layer_name": LAYER, **overrides,
        })

    def unchanged(self):
        old_bytes = self.snapshot(self.old, self.features, OLD)
        (self.new / contract.SNAPSHOT).write_bytes(old_bytes)
        return old_bytes

    def test_baseline_no_history_no_historical_events(self):
        raw = self.snapshot(self.new, self.features)
        report = self.report()
        self.assertTrue(report["baseline_created"])
        self.assertEqual(report["change_counts"], dict(added=0, updated=0,
                            removed_from_source=0, history_events_written=0))
        self.assertEqual(report["archive"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["archive"]["bytes"], len(raw))
        self.assertEqual(report["completeness"]["expected_ids"], 2)
        self.assertEqual(report["completeness"]["unique_source_uuids"], 2)
        self.assertEqual(report["completeness"]["inventory_checks"], 2)
        self.assertTrue(report["completeness"]["inventory_stable"])
        self.assertIsNone(report["history"])
        self.assertFalse(report["scope"]["coverage_verified"])
        self.assertNotIn("features", report)
        self.assertNotIn("OBJECTID", json.dumps(report))

    def test_unchanged_preserves_file_time_and_history_exactly(self):
        raw = self.unchanged()
        prefix = b'{"previous":"legacy history preserved"}\n'
        self.history(self.old, prefix)
        self.history(self.new, prefix)
        report = self.report()
        self.assertFalse(report["baseline_created"])
        self.assertEqual(report["observed_at_utc"], NOW)
        self.assertEqual(report["archive_observed_at_utc"], OLD)
        self.assertEqual(report["archive"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["history"]["sha256"], hashlib.sha256(prefix).hexdigest())
        self.assertEqual(report["change_counts"]["history_events_written"], 0)

    def test_changed_set_uuid_identity_reconciles_exact_append(self):
        self.snapshot(self.old, [feature(1, "A"), feature(3, "C")], OLD)
        self.features = [feature(9, "{a}", 2), feature(2, "B")]
        self.snapshot(self.new, self.features)
        prefix = b'{"legacy":true}\n'
        self.history(self.old, prefix)
        events = [
            {"observed_at": NOW, "change": "updated", "source_uuid": "a",
             "object_id": 9, "feature": self.features[0]},
            {"observed_at": NOW, "change": "added", "source_uuid": "b",
             "object_id": 2, "feature": self.features[1]},
            {"observed_at": NOW, "change": "removed_from_source", "source_uuid": "c", "object_id": 3},
        ]
        suffix = b"".join(json.dumps(e).encode() + b"\n" for e in events)
        self.history(self.new, prefix + suffix)
        report = self.report()
        self.assertEqual(report["change_counts"], dict(added=1, updated=1,
                            removed_from_source=1, history_events_written=3))
        self.assertEqual(report["history"]["bytes"], len(prefix + suffix))
        for bad in (b"tamper\n" + suffix, prefix + suffix + suffix, prefix + suffix[:-1],
                    prefix, prefix + suffix.replace(b'"object_id": 3', b'"object_id": 99')):
            with self.subTest(bad=bad[:25]):
                self.history(self.new, bad)
                with self.assertRaises(ValueError):
                    self.report()

    def test_invalid_id_inventories_rejected(self):
        self.snapshot(self.new, self.features)
        for ids in ([], [1], [1, 2, 3], [1, 1, 2], [True, 2], ["1", 2], [0, 2]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.report(expected_object_ids=ids)

    def test_final_inventory_drift_and_spatial_filter_rejected(self):
        self.snapshot(self.new, self.features)
        for options in ({"final_object_ids": [1]}, {"final_object_ids": [1, 3]},
                        {"final_object_ids": [1, 2, 2]}, {"final_object_ids": [True, 2]},
                        {"query_where": "OBJECTID=1"}, {"spatial_filter": True},
                        {"spatial_filter": 0}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.report(**options)
        self.assertEqual(self.report(final_object_ids=[2, 1])["completeness"]["expected_ids"], 2)

    def test_duplicate_or_empty_normalized_uuid_objectid_and_geometry_rejected(self):
        self.snapshot(self.new, self.features)
        for items in ([feature(1, "{A}"), feature(2, " a ")],
                      [feature(1, "{}"), feature(2, "B")],
                      [feature(1, "A"), feature(1, "B")],
                      [feature(True, "A"), feature(2, "B")],
                      [{"attributes": {"OBJECTID": 1, "Uuid": "A"}}, feature(2, "B")]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                self.report(observed_features=items)

    def test_candidate_changed_or_count_wrong_or_other_layer_rejected(self):
        for overrides in ({"feature_count": 1}, {"feature_count": True}, {"source": "other"},
                          {"layer_name": "other"}, {"schema_version": True},
                          {"spatial_reference": 3006.0}, {"observed_at": "2026-12-17"},
                          {"query_endpoint": contract.LEGACY_QUERY_URL}):
            with self.subTest(overrides=overrides):
                self.snapshot(self.new, self.features, **overrides)
                with self.assertRaises(ValueError):
                    self.report()
        self.snapshot(self.new, [feature(1, "{A}", 2), feature(2, "B")])
        with self.assertRaises(ValueError):
            self.report()

    def test_baseline_historical_events_rejected(self):
        self.snapshot(self.new, self.features)
        self.history(self.new, b'{"change":"added"}\n')
        with self.assertRaises(ValueError):
            self.report()
        self.history(self.old, b'{"legacy":true}\n')
        with self.assertRaises(ValueError):
            self.report()

    def test_unchanged_rewrite_and_nonmonotonic_observation_rejected(self):
        self.unchanged()
        with self.assertRaises(ValueError):
            self.report(observed_at=OLD)
        self.snapshot(self.new, self.features, NOW)
        with self.assertRaises(ValueError):
            self.report()

    def test_ambiguous_endpoint_or_missing_timezone_rejected(self):
        self.snapshot(self.new, self.features)
        for params in ({"query_endpoint": contract.LEGACY_QUERY_URL},
                       {"query_endpoint": "https://example.invalid/query"},
                       {"observed_at": "2026-12-17T10:00:00"}, {"layer_name": ""}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                self.report(**params)

    def test_same_directory_or_missing_archive_rejected(self):
        with self.assertRaises(ValueError):
            self.report(previous_dir=self.new)
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.report()

    def test_previous_report_prevents_older_observation_and_binds_prior_bytes(self):
        self.unchanged()
        first = self.report(observed_at="2026-12-15T10:00:00+00:00")
        path = self.old / contract.REPORT
        path.write_text(json.dumps(first), encoding="utf-8")
        self.assertEqual(self.report()["observed_at_utc"], NOW)
        for timestamp in ("2026-12-14T10:00:00+00:00", "2026-12-15T10:00:00+00:00"):
            with self.subTest(timestamp=timestamp), self.assertRaises(ValueError):
                self.report(observed_at=timestamp)
        first["archive"]["sha256"] = "0" * 64
        path.write_text(json.dumps(first), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.report()

    def test_bad_json_and_oversize_rejected(self):
        from unittest.mock import patch
        path = self.new / contract.SNAPSHOT
        path.write_bytes(gzip.compress(b'{"source":1,"source":2}'))
        with self.assertRaises(ValueError):
            self.report()
        self.snapshot(self.new, self.features)
        with patch.object(contract, "MAX_SNAPSHOT_JSON_BYTES", 10), self.assertRaises(ValueError):
            self.report()

    def test_validation_never_writes_or_changes_staged_files(self):
        raw = self.unchanged()
        before = {p.relative_to(self.new): p.read_bytes() for p in self.new.rglob("*") if p.is_file()}
        self.report()
        with self.assertRaises(ValueError):
            self.report(expected_object_ids=[1])
        after = {p.relative_to(self.new): p.read_bytes() for p in self.new.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        self.assertEqual((self.old / contract.SNAPSHOT).read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
