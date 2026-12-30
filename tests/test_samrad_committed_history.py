"""Synthetic Git/SQLite integration: one committed membership, two producers."""
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.samrad_archive_custody import git, archive_entries
from scripts.samrad_archive_receipt import COUNTS, LAYERS, MANIFEST, SOURCE, canonical, sha
from scripts.samrad_archive_writer import prepare_append
from scripts.samrad_receipt_ledger import initialize, finish
from scripts.samrad_committed_history import read_committed_history, stage_producer

RULE = {"id": 30519055, "name": "Protect-samrad-monitor-history", "target": "branch",
        "source_type": "Repository", "source": "dahlinrobert-lgtm/Skog",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["refs/heads/samrad-monitor-history"], "exclude": []}},
        "bypass_actors": [], "current_user_can_bypass": "never",
        "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}]}
SCOPE = {"synthetic": True}
SCOPE_HASH = sha(canonical(SCOPE))
NOW = "2000-01-05T00:00:00Z"


def observation(day):
    checked = f"2000-01-{day:02d}T00:00:00Z"
    path = f"data/samrad_snapshots/samrad_200001{day:02d}T000000Z.json.gz"
    shared = {"schema_version": 1, "source_id": SOURCE, "status": "success",
              "checked_at": checked, "scope": SCOPE, "scope_hash": SCOPE_HASH}
    counts = dict.fromkeys(COUNTS, 0)
    payload = {**shared, "counts": {n: dict(counts) for n in LAYERS},
               "layers": {n: {"status": "success", "features": [], "records_fetched": 0,
                              **{k: v for k, v in counts.items() if k != "records_fetched_in_envelope"}}
                          for n in LAYERS}}
    raw = gzip.compress(canonical(payload), mtime=0)
    manifest = {**shared, "completeness_status": "complete_for_configured_scope",
                "source_total_reconciled": False,
                "snapshot": {"path": path, "bytes": len(raw), "sha256": sha(raw)},
                "layers": {n: {"status": "complete_for_configured_scope",
                               "pagination_status": "exhausted", **counts} for n in LAYERS}}
    # Archive uses sorted canonical JSON; legacy latest must match exact rendering.
    latest = (json.dumps(json.loads(canonical(payload)), ensure_ascii=False, indent=2) + "\n").encode()
    return path, raw, canonical(manifest), latest


class CommittedHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source"
        self.reader = self.root / "reader"
        self.baseline_data = self.root / "baseline" / "data"
        self.ledger = self.root / "receipts.sqlite"
        git(self.root, "init", "-q", str(self.source))
        git(self.source, "config", "user.name", "Synthetic")
        git(self.source, "config", "user.email", "synthetic@example.invalid")
        path, raw, manifest, latest = observation(1)
        self.write(self.source / path, raw)
        self.seed = self.commit()
        self.write(self.baseline_data / Path(path).relative_to("data"), raw)
        self.write(self.baseline_data / "samrad_latest.json", latest)
        self.write(self.baseline_data / "samrad_latest_manifest.json", manifest)
        self.pins = {"archive_sha256": sha(raw), "manifest_sha256": sha(manifest),
                     "latest_sha256": sha(latest)}
        git(self.source, "update-ref", "refs/heads/readback", self.seed)
        git(self.root, "clone", "-q", "--no-local", "--no-hardlinks", "--branch",
            "readback", self.source.as_uri(), str(self.reader))
        self.tail = initialize(self.ledger, self.seed, SCOPE_HASH)
        self.head = self.seed

    @staticmethod
    def write(path, raw):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def commit(self):
        git(self.source, "add", "-A")
        git(self.source, "commit", "-qm", "synthetic")
        return git(self.source, "rev-parse", "HEAD").decode().strip()

    def candidate(self, day, previous=None):
        path, raw, manifest, _ = observation(day)
        self.write(self.source / path, raw)
        self.write(self.source / MANIFEST, manifest)
        source = self.commit()
        blob = archive_entries(self.source, source)[path]
        commit = prepare_append(self.source, self.seed, self.head, source, {path: blob}, RULE)["commit"]
        return {"seed": self.seed, "parent": self.head, "commit": commit,
                "readback_head": commit, "source_commit": source, "scope_hash": SCOPE_HASH,
                "checked_at": f"2000-01-{day:02d}T00:00:00Z", "path": path,
                "manifest_sha256": sha(manifest), "snapshot_sha256": sha(raw),
                "previous_receipt_sha256": sha(previous) if previous else None}

    def stage(self, pins, producer="daily", tail=None, observed=None):
        return stage_producer(self.ledger, self.seed, SCOPE_HASH, tail or self.tail,
                              observed or self.head, producer, pins)

    def publish(self, pins):
        # Actual local Git ref CAS only, no remote access.
        git(self.source, "update-ref", "refs/heads/readback", pins["commit"], pins["parent"])
        git(self.reader, "fetch", "--no-tags", self.source.as_uri(), "refs/heads/readback")
        git(self.reader, "checkout", "--detach", "FETCH_HEAD")

    def complete(self, pins, producer="daily"):
        pending = self.stage(pins, producer)
        self.publish(pins)
        result = finish(self.ledger, self.seed, SCOPE_HASH, pending["tail"], pins,
                        self.source, self.reader)
        self.head, self.tail = pins["commit"], result["tail"]
        return result["receipt"]

    def read(self, **kwargs):
        args = dict(ledger=self.ledger, reader_repo=self.reader, seed=self.seed,
                    scope=SCOPE_HASH, expected_tail=self.tail, observed_head=self.head,
                    baseline_data=self.baseline_data, baseline_pins=self.pins,
                    observed_at=NOW, max_age_seconds=86400)
        return read_committed_history(**{**args, **kwargs})

    def test_seed_only_no_orphan_and_no_publication_authority(self):
        path, raw, _, _ = observation(4)
        self.write(self.reader / path, raw)
        result = self.read()
        self.assertEqual(len(result["rows"]), 1)
        self.assertTrue(result["baseline_only"])
        self.assertEqual(result["receipt_count"], 0)
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(result["baseline_freshness"], "stale")

    def test_daily_then_monthly_same_ledger_exact_membership(self):
        first = self.candidate(2)
        receipt = self.complete(first)
        second = self.candidate(3, receipt)
        self.complete(second, "monthly")
        result = self.read()
        self.assertEqual([x[0] for x in result["rows"]], [observation(i)[0] for i in (1, 2, 3)])
        self.assertEqual((result["seed_count"], result["receipt_count"]), (1, 2))
        self.assertFalse(result["baseline_only"])

    def test_pending_before_and_after_ref_write_not_readable(self):
        pins = self.candidate(2)
        pending = self.stage(pins)
        with self.assertRaisesRegex(ValueError, "pending intent"):
            self.read(expected_tail=pending["tail"])
        self.publish(pins)
        with self.assertRaisesRegex(ValueError, "pending intent"):
            self.read(expected_tail=pending["tail"], observed_head=pins["commit"])
        with self.assertRaisesRegex(ValueError, "external anchor mismatch"):
            self.read(observed_head=pins["commit"])

    def test_two_producers_race_one_shared_tail(self):
        pins = self.candidate(2)
        def run(producer):
            try:
                return self.stage(pins, producer)
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(run, ("daily", "monthly")))
        self.assertEqual(sum(r is not None for r in outcomes), 1)
        with self.assertRaisesRegex(ValueError, "external anchor mismatch"):
            self.stage(pins)

    def test_stale_observed_head_and_unknown_producer(self):
        pins = self.candidate(2)
        with self.assertRaisesRegex(ValueError, "observed protected head"):
            self.stage(pins, observed="0"*40)
        with self.assertRaisesRegex(ValueError, "unknown producer"):
            self.stage(pins, "unexpected")
        self.assertTrue(self.read()["baseline_only"])

    def test_unreceipted_ref_advance_and_stale_ref_cas(self):
        pins = self.candidate(2)
        self.publish(pins)
        with self.assertRaisesRegex(ValueError, "ledger/protected head mismatch"):
            self.read(observed_head=pins["commit"])
        with self.assertRaises(subprocess.CalledProcessError):
            git(self.source, "update-ref", "refs/heads/readback", self.seed, self.seed)

    def test_bad_legacy_pin_and_seed_tip_mismatch(self):
        with self.assertRaises(ValueError):
            self.read(baseline_pins={**self.pins, "archive_sha256": "0"*64})
        path, raw, manifest, latest = observation(2)
        self.write(self.baseline_data / Path(path).relative_to("data"), raw)
        self.write(self.baseline_data / "samrad_latest.json", latest)
        self.write(self.baseline_data / "samrad_latest_manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "seed tip"):
            self.read(baseline_pins={"archive_sha256": sha(raw), "manifest_sha256": sha(manifest),
                                    "latest_sha256": sha(latest)})

    def test_history_bounds_stop_not_truncate(self):
        self.complete(self.candidate(2))
        with patch("scripts.samrad_committed_history.MAX_HISTORY_ENTRIES", 1):
            with self.assertRaisesRegex(ValueError, "entry bound"):
                self.read()
        with patch("scripts.samrad_committed_history.MAX_HISTORY_EXPANDED", 1):
            with self.assertRaisesRegex(ValueError, "expanded byte bound"):
                self.read()

    def test_receipt_blob_mismatch_not_silent_skip(self):
        pins = self.candidate(2)
        pending = self.stage(pins)
        self.publish(pins)
        from scripts.samrad_archive_receipt import qualify_receipt
        receipt = json.loads(qualify_receipt(self.source, self.reader, pins))
        receipt["blob"] = "0"*40
        with patch("scripts.samrad_receipt_ledger.qualify_receipt", return_value=canonical(receipt)):
            result = finish(self.ledger, self.seed, SCOPE_HASH, pending["tail"], pins,
                            self.source, self.reader)
        with self.assertRaisesRegex(ValueError, "not exact committed membership"):
            self.read(expected_tail=result["tail"], observed_head=pins["commit"])

    def test_incompatible_seed_member_stops_entire_history(self):
        # Make an independently pinned new seed with an older invalid member.
        path = "data/samrad_snapshots/samrad_19991231T000000Z.json.gz"
        self.write(self.source / path, gzip.compress(b'{"synthetic":true}'))
        seed = self.commit()
        git(self.source, "update-ref", "refs/heads/readback", seed, self.seed)
        git(self.reader, "fetch", "--no-tags", self.source.as_uri(), "refs/heads/readback")
        git(self.reader, "checkout", "--detach", "FETCH_HEAD")
        ledger = self.root / "new.sqlite"
        tail = initialize(ledger, seed, SCOPE_HASH)
        with self.assertRaises(ValueError):
            self.read(ledger=ledger, seed=seed, expected_tail=tail, observed_head=seed)


if __name__ == "__main__":
    unittest.main()
