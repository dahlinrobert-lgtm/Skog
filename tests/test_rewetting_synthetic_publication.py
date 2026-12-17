"""Integrated synthetic source-side publication tests against a local bare Git repo."""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import rewetting_synthetic_publication as pub
from scripts import rewetting_publication_contract as contract

T1 = "2026-12-01T10:00:00+00:00"
T2 = "2026-12-02T10:00:00+00:00"
T3 = "2026-12-03T10:00:00+00:00"


def feature(oid, uuid, value=1):
    return {"attributes": {"OBJECTID": oid, "Uuid": uuid, "value": value},
            "geometry": {"rings": []}}


class SyntheticPublicationTests(unittest.TestCase):
    def setUp(self):
        self.repo = pub.SyntheticRepository()
        self.addCleanup(self.repo.close)
        self.initial = self.repo.head()
        self.items = [feature(1, "{A}"), feature(2, "B")]
        for name in ("request_json", "request_post_json", "fetch_features"):
            guard = patch.object(pub.collector, name, side_effect=AssertionError("Authority access forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def stage(self, time=T1, items=None, **options):
        items = self.items if items is None else items
        ids = [f["attributes"]["OBJECTID"] for f in items]
        return self.repo.stage(**{"features": items, "before_ids": ids, "after_ids": ids,
                                  "observed_at": time, **options})

    def publish(self, time=T1, items=None):
        staged = self.stage(time, items)
        return self.repo.publish(staged)

    def files(self, commit=None):
        return self.repo.files_at(commit or self.repo.head())

    def report(self, commit=None):
        return json.loads(self.files(commit)[contract.REPORT])

    def assert_bound(self, commit):
        files = self.files(commit)
        report = self.report(commit)
        for key, name in (("archive", contract.SNAPSHOT), ("history", contract.HISTORY)):
            raw = files[name]
            if raw is None:
                self.assertIsNone(report[key])
            else:
                self.assertEqual(report[key]["bytes"], len(raw))
                self.assertEqual(report[key]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.repo._read_at(commit, "sentinel.txt"), b"unrelated project data\n")

    def test_baseline_stages_then_atomically_publishes_all_available_files(self):
        staged = self.stage()
        self.assertEqual(self.repo.head(), self.initial)
        self.assertTrue(all(v is None for v in self.files().values()))
        self.assert_bound(staged.commit)
        self.assertTrue(self.report(staged.commit)["baseline_created"])
        self.assertEqual(self.report(staged.commit)["change_counts"]["history_events_written"], 0)
        self.assertIsNone(self.files(staged.commit)[contract.HISTORY])
        commit = self.repo.publish(staged)
        self.assertEqual(commit, self.repo.head())
        self.assertEqual(self.files(commit), self.files(staged.commit))
        self.assertEqual(self.repo._git("remote").strip(), b"")

    def test_unchanged_second_generation_publishes_only_new_report(self):
        first = self.publish()
        before = self.files(first)
        second = self.publish(T2)
        after = self.files(second)
        self.assertNotEqual(first, second)
        self.assertEqual(after[contract.SNAPSHOT], before[contract.SNAPSHOT])
        self.assertEqual(after[contract.HISTORY], before[contract.HISTORY])
        self.assertNotEqual(after[contract.REPORT], before[contract.REPORT])
        self.assertEqual(self.report(second)["observed_at_utc"], T2)
        self.assertEqual(self.report(second)["archive_observed_at_utc"], T1)
        self.assertEqual(self.repo._git("diff", "--name-only", first, second).decode().splitlines(),
                         [pub.PREFIX + contract.REPORT])
        self.assert_bound(second)

    def test_changes_append_history_and_retain_previous_commit(self):
        first = self.publish()
        first_files = self.files(first)
        changed = [feature(9, "a", 2), feature(3, "C")]
        second = self.publish(T2, changed)
        report = self.report(second)
        self.assertEqual(report["change_counts"], dict(added=1, updated=1,
                        removed_from_source=1, history_events_written=3))
        self.assert_bound(second)
        self.assertEqual(self.files(first), first_files)
        previous_history = self.files(second)[contract.HISTORY]
        third = self.publish(T3, changed + [feature(4, "D")])
        self.assertTrue(self.files(third)[contract.HISTORY].startswith(previous_history))
        self.assertEqual(self.report(third)["change_counts"]["history_events_written"], 1)
        self.assert_bound(third)

    def test_legacy_archive_migration_without_prior_report(self):
        # The real source currently has an archive/history but no main report.
        # Construct only synthetic legacy bytes, without reading that source.
        with tempfile.TemporaryDirectory(dir=self.repo.root) as scratch:
            directory = Path(scratch)
            archive = directory / contract.SNAPSHOT
            pub.collector.write_snapshot(archive, {
                "schema_version": 1, "source": contract.LAYER_URL,
                "query_endpoint": contract.LEGACY_QUERY_URL,
                "layer_name": pub.SYNTHETIC_LAYER, "spatial_reference": 3006,
                "observed_at": T1, "feature_count": len(self.items), "features": self.items,
            })
            old_history = b'{"legacy":"preserve even if historical baseline events exist"}\n'
            before = self.repo.head()
            tree = self.repo._tree(before, {
                pub.PREFIX + contract.SNAPSHOT: archive.read_bytes(),
                pub.PREFIX + contract.HISTORY: old_history,
            }, directory / "index")
            legacy = self.repo._commit(tree, before)
            self.repo._git("update-ref", pub.BRANCH, legacy, before)
        original = self.files(legacy)
        self.assertIsNone(original[contract.REPORT])
        current = self.publish(T2)
        self.assertEqual(self.files(current)[contract.SNAPSHOT], original[contract.SNAPSHOT])
        self.assertEqual(self.files(current)[contract.HISTORY], old_history)
        self.assertFalse(self.report(current)["baseline_created"])
        self.assertEqual(self.report(current)["change_counts"]["history_events_written"], 0)
        self.assert_bound(current)

    def test_incomplete_or_drifting_inventory_never_advances_ref(self):
        first = self.publish()
        before = self.files()
        for options in ({"before_ids": [1]}, {"after_ids": [1, 3]},
                        {"after_ids": [1, 2, 2]}, {"before_ids": [True, 2]},
                        {"query_endpoint": contract.LEGACY_QUERY_URL},
                        {"spatial_filter": True}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.stage(T2, **options)
            self.assertEqual(self.repo.head(), first)
            self.assertEqual(self.files(), before)

    def test_report_time_cannot_regress_even_without_archive_change(self):
        self.publish()
        second = self.publish(T3)
        before = self.files()
        with self.assertRaises(ValueError):
            self.stage(T2)
        self.assertEqual(self.repo.head(), second)
        self.assertEqual(self.files(), before)

    def test_duplicate_uuid_cannot_publish(self):
        first = self.publish()
        with self.assertRaises((ValueError, RuntimeError)):
            self.stage(T2, [feature(1, "A"), feature(2, "{a}")])
        self.assertEqual(self.repo.head(), first)

    def test_tampered_staged_archive_rejected_before_publication(self):
        first = self.publish()
        original = pub.collector.write_snapshot

        def corrupt(path, payload):
            original(path, {**payload, "feature_count": 999})

        with patch.object(pub.collector, "write_snapshot", side_effect=corrupt):
            with self.assertRaises(ValueError):
                self.stage(T2, [feature(3, "C")])
        self.assertEqual(self.repo.head(), first)
        self.assert_bound(first)

    def test_readback_failure_leaves_previous_head_and_retry_is_possible(self):
        first = self.publish()
        before = self.files()
        original = self.repo.files_at

        def corrupt_readback(commit):
            actual = original(commit)
            if commit != first:
                actual[contract.REPORT] = b"invalid"
            return actual

        with patch.object(self.repo, "files_at", side_effect=corrupt_readback):
            with self.assertRaises(ValueError):
                self.stage(T2)
        self.assertEqual(self.repo.head(), first)
        self.assertEqual(self.files(), before)
        self.assert_bound(self.publish(T2))

    def test_two_prepared_candidates_cannot_overwrite_winner(self):
        self.publish()
        first, second = self.stage(T2), self.stage(T3)
        winner = self.repo.publish(first)
        with self.assertRaises(ValueError):
            self.repo.publish(second)
        self.assertEqual(self.repo.head(), winner)
        self.assert_bound(winner)
        with self.assertRaises(ValueError):
            self.repo.publish(first)

    def test_real_compare_and_swap_rejects_race_after_precheck(self):
        self.publish()
        loser, winner = self.stage(T2), self.stage(T3)
        original = self.repo._git
        def interleave(*args, **kwargs):
            if args[:2] == ("update-ref", pub.BRANCH):
                original("update-ref", pub.BRANCH, winner.commit, winner.base)
            return original(*args, **kwargs)
        with patch.object(self.repo, "_git", side_effect=interleave):
            with self.assertRaises(subprocess.CalledProcessError):
                self.repo.publish(loser)
        self.assertEqual(self.repo.head(), winner.commit)
        self.assert_bound(winner.commit)

    def test_ref_update_failure_never_changes_previous_head(self):
        first = self.publish()
        pending = self.stage(T2)
        before = self.files()
        original = self.repo._git

        def fail(*args, **kwargs):
            if args[:2] == ("update-ref", pub.BRANCH):
                raise subprocess.CalledProcessError(1, "synthetic ref update interruption")
            return original(*args, **kwargs)
        with patch.object(self.repo, "_git", side_effect=fail):
            with self.assertRaises(subprocess.CalledProcessError):
                self.repo.publish(pending)
        self.assertEqual(self.repo.head(), first)
        self.assertEqual(self.files(), before)
        self.assert_bound(self.repo.publish(pending))


if __name__ == "__main__":
    unittest.main()
