import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.samrad_archive_custody import git, archive_entries
from scripts.samrad_archive_receipt import (
    COUNTS, LAYERS, MANIFEST, SOURCE, canonical, qualify_receipt, sha,
)
from scripts.samrad_archive_writer import prepare_append
RULE = {"id": 30519055, "name": "Protect-samrad-monitor-history", "target": "branch",
        "source_type": "Repository", "source": "dahlinrobert-lgtm/Skog",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["refs/heads/samrad-monitor-history"], "exclude": []}},
        "bypass_actors": [], "current_user_can_bypass": "never",
        "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}]}


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "source"
        self.reader = self.root / "reader"
        git(self.root, "init", "-q", str(self.source))
        git(self.source, "config", "user.name", "Synthetic")
        git(self.source, "config", "user.email", "synthetic@example.invalid")
        self.seed_path = "data/samrad_snapshots/samrad_20000101T000000Z.json.gz"
        self.write(self.seed_path, gzip.compress(b'{"synthetic":true}', mtime=0))
        self.seed = self.commit()
        self.scope = {"synthetic": True}

    def write(self, name, data):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def commit(self):
        git(self.source, "add", "-A")
        git(self.source, "commit", "-qm", "synthetic")
        return git(self.source, "rev-parse", "HEAD").decode().strip()

    def observation(self, day=2, parent=None, previous=None, mutate=None,
                    corrupt=None, manifest_mutate=None):
        parent = self.seed if parent is None else parent
        checked = f"2000-01-{day:02d}T00:00:00Z"
        path = f"data/samrad_snapshots/samrad_200001{day:02d}T000000Z.json.gz"
        shared = {"schema_version": 1, "source_id": SOURCE, "status": "success",
                  "checked_at": checked, "scope": self.scope, "scope_hash": sha(canonical(self.scope))}
        manifest = {**copy.deepcopy(shared), "completeness_status": "complete_for_configured_scope",
                    "source_total_reconciled": False, "layers": {}}
        value = {**copy.deepcopy(shared), "layers": {}, "counts": {}}
        for name in LAYERS:
            counts = dict.fromkeys(COUNTS, 0)
            counts.update(pages=1, records_fetched_in_envelope=2, records_in_scope=1,
                          records_outside_scope=1)
            native = dict(counts)
            native["records_fetched"] = native.pop("records_fetched_in_envelope")
            value["counts"][name] = dict(counts)
            value["layers"][name] = {**native, "status": "success",
                                     "features": [{"geometry": {"type": "Point", "coordinates": [0, 0]}}]}
            manifest["layers"][name] = {**counts, "status": "complete_for_configured_scope",
                                        "pagination_status": "exhausted"}
        if mutate:
            mutate(value, manifest)
        payload = gzip.compress(canonical(value), mtime=0) if corrupt is None else corrupt
        manifest["snapshot"] = {"path": path, "bytes": len(payload), "sha256": sha(payload)}
        if manifest_mutate:
            manifest_mutate(manifest)
        raw = canonical(manifest)
        self.write(path, payload)
        self.write(MANIFEST, raw)
        source = self.commit()
        blob = archive_entries(self.source, source)[path]
        candidate = prepare_append(self.source, self.seed, parent, source, {path: blob}, RULE)["commit"]
        git(self.source, "update-ref", "refs/heads/readback", candidate)
        if not self.reader.exists():
            git(self.root, "clone", "-q", "--no-local", "--no-hardlinks", "--branch",
                "readback", self.source.as_uri(), str(self.reader))
        else:
            git(self.reader, "fetch", "--no-tags", self.source.as_uri(), "refs/heads/readback")
            git(self.reader, "checkout", "--detach", "FETCH_HEAD")
        return {"seed": self.seed, "parent": parent, "commit": candidate,
                "readback_head": candidate, "source_commit": source,
                "scope_hash": shared["scope_hash"], "checked_at": checked,
                "manifest_sha256": sha(raw), "snapshot_sha256": sha(payload), "path": path,
                "previous_receipt_sha256": sha(previous) if previous is not None else None}

    def qualify(self, pins, previous=None):
        return qualify_receipt(self.source, self.reader, pins, previous)

    def test_exact_receipt_and_second_anchor(self):
        pins = self.observation()
        first = self.qualify(pins)
        self.assertEqual(json.loads(first)["status"], "qualified_offline_only")
        self.assertFalse(json.loads(first)["source_total_reconciled"])
        second = self.observation(3, pins["commit"], first)
        self.assertEqual(json.loads(self.qualify(second, first))["previous_receipt_sha256"], sha(first))

    def test_readback_and_digest_mismatch(self):
        pins = self.observation()
        for key, value in [("readback_head", pins["seed"]), ("manifest_sha256", "0"*64),
                           ("snapshot_sha256", "0"*64), ("scope_hash", "0"*64),
                           ("source_commit", pins["seed"]), ("checked_at", "2000-01-03T00:00:00Z")]:
            with self.subTest(key=key), self.assertRaises((ValueError, KeyError)):
                self.qualify({**pins, key: value})

    def test_missing_and_wrong_previous_anchor(self):
        pins = self.observation()
        first = self.qualify(pins)
        second = self.observation(3, pins["commit"], first)
        for previous in (None, b"wrong"):
            with self.subTest(previous=previous), self.assertRaises(ValueError):
                self.qualify(second, previous)
        with self.assertRaises(ValueError):
            self.qualify({**second, "previous_receipt_sha256": None})
        altered = canonical({**json.loads(first), "scope_hash": "0"*64})
        with self.assertRaises(ValueError):
            self.qualify({**second, "previous_receipt_sha256": sha(altered)}, altered)

    def test_replay_rejected(self):
        pins = self.observation()
        first = self.qualify(pins)
        with self.assertRaises(ValueError):
            self.qualify({**pins, "parent": pins["commit"], "previous_receipt_sha256": sha(first)}, first)

    def test_out_of_order_rejected(self):
        first = self.observation(4)
        receipt = self.qualify(first)
        stale = self.observation(3, first["commit"], receipt)
        with self.assertRaisesRegex(ValueError, "out-of-order"):
            self.qualify(stale, receipt)

    def test_partial_manifest(self):
        pins = self.observation(manifest_mutate=lambda m: m.update(completeness_status="partial_or_unknown"))
        with self.assertRaises(ValueError):
            self.qualify(pins)

    def test_false_census_claim(self):
        pins = self.observation(manifest_mutate=lambda m: m.update(source_total_reconciled=True))
        with self.assertRaises(ValueError):
            self.qualify(pins)

    def test_counts_mismatch(self):
        pins = self.observation(mutate=lambda v, m: v["counts"]["points"].update(records_in_scope=2))
        with self.assertRaises(ValueError):
            self.qualify(pins)

    def test_geometry_failure(self):
        def mutate(v, m):
            for target in (v["counts"]["points"], v["layers"]["points"], m["layers"]["points"]):
                target["records_geometry_error"] = 1
        pins = self.observation(mutate=mutate)
        with self.assertRaises(ValueError):
            self.qualify(pins)

    def test_unreconciled_counts(self):
        def mutate(v, m):
            for target in (v["counts"]["points"], v["layers"]["points"], m["layers"]["points"]):
                target["records_outside_scope"] = 0
        pins = self.observation(mutate=mutate)
        with self.assertRaises(ValueError):
            self.qualify(pins)

    def test_missing_feature(self):
        pins = self.observation(mutate=lambda v, m: v["layers"]["points"].update(features=[]))
        with self.assertRaises(ValueError):
            self.qualify(pins)

    def test_invalid_gzip(self):
        pins = self.observation(corrupt=b"not gzip")
        with self.assertRaises(gzip.BadGzipFile):
            self.qualify(pins)

    def test_duplicate_json_keys(self):
        pins = self.observation(corrupt=gzip.compress(b'{"status":"success","status":"failed"}'))
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            self.qualify(pins)

    def test_stale_reader_head_rejected(self):
        pins = self.observation()
        git(self.reader, "checkout", "--detach", self.seed)
        with self.assertRaisesRegex(ValueError, "reader HEAD mismatch"):
            self.qualify(pins)

    def test_expanded_size_limit(self):
        pins = self.observation()
        with patch("scripts.samrad_archive_receipt.MAX_EXPANDED", 16):
            with self.assertRaisesRegex(ValueError, "expanded snapshot outside bound"):
                self.qualify(pins)

    def test_manifest_size_mismatch(self):
        pins = self.observation(manifest_mutate=lambda m: m["snapshot"].update(bytes=1))
        with self.assertRaisesRegex(ValueError, "manifest snapshot identity mismatch"):
            self.qualify(pins)

    def test_real_receipt_persisted_after_reader_validation(self):
        from scripts.samrad_receipt_ledger import initialize, stage_intent, finish, recovery_status
        pins = self.observation()
        ledger = self.root / "receipt.sqlite"
        anchor = initialize(ledger, self.seed, pins["scope_hash"])
        pending = stage_intent(ledger, self.seed, pins["scope_hash"], anchor, pins)
        self.assertEqual(recovery_status(ledger, self.seed, pins["scope_hash"], pending, pins["commit"])["status"],
                         "pending_readback_required_hold")
        result = finish(ledger, self.seed, pins["scope_hash"], pending, pins, self.source, self.reader)
        self.assertEqual(result["receipt"], self.qualify(pins))
        self.assertEqual(recovery_status(ledger, self.seed, pins["scope_hash"], result["tail"], pins["commit"])["status"],
                         "settled_local_only")

    def test_same_repo_rejected(self):
        pins = self.observation()
        with self.assertRaises(ValueError):
            qualify_receipt(self.source, self.source, pins)


if __name__ == "__main__":
    unittest.main()
