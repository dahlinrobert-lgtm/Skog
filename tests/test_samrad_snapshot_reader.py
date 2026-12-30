"""Synthetic only: current receipt vs legacy migration and interrupted writes."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.samrad_archive_receipt import canonical, sha
from scripts.samrad_completeness import COUNTS, LAYERS
from scripts.samrad_snapshot_state import create_archive, publish_complete, record_attempt
from scripts.samrad_snapshot_reader import read_current, read_legacy_baseline

A = "2026-12-30T10:00:00Z"
C = "2026-12-30T10:00:01Z"
A2 = "2026-12-30T11:00:00Z"
C2 = "2026-12-30T11:00:01Z"
NOW = "2026-12-30T11:00:02Z"
SCOPE = {"synthetic": True}
SCOPE_HASH = sha(canonical(SCOPE))


def payload(checked=C):
    counts = dict.fromkeys(COUNTS, 0)
    return {"schema_version": 1, "source_id": "skogsstyrelsen.samrad",
            "status": "success", "checked_at": checked, "scope": SCOPE,
            "scope_hash": SCOPE_HASH,
            "layers": {n: {"status": "success", "features": [], "records_fetched": 0,
                            **{k: v for k, v in counts.items() if k != "records_fetched_in_envelope"}}
                       for n in LAYERS},
            "counts": {n: dict(counts) for n in LAYERS}}


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


class ReaderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.archive = self.data / "samrad_snapshots"
        self.state = self.data / "samrad_snapshot_state.json"
        self.latest = self.data / "samrad_latest.json"
        self.manifest = self.data / "samrad_latest_manifest.json"

    def current(self, age=7200):
        return read_current(self.data, SCOPE_HASH, NOW, age)

    def commit(self):
        record_attempt(self.state, A, "started")
        return publish_complete(self.state, self.archive, A, payload())

    def legacy(self):
        p = payload()
        f = self.archive / "samrad_20261230T100001Z.json.gz"
        create_archive(f, p)
        m = {"schema_version": 1, "source_id": p["source_id"], "status": "success",
             "checked_at": C, "scope": SCOPE, "scope_hash": SCOPE_HASH,
             "completeness_status": "complete_for_configured_scope",
             "source_total_reconciled": False,
             "snapshot": {"path": "data/samrad_snapshots/" + f.name,
                          "bytes": f.stat().st_size, "sha256": sha(f.read_bytes())},
             "layers": {n: {"status": "complete_for_configured_scope",
                            "pagination_status": "exhausted", **p["counts"][n]} for n in LAYERS}}
        self.latest.write_bytes(encoded(p))
        self.manifest.write_bytes(encoded(m))
        return {"manifest_sha256": sha(self.manifest.read_bytes()),
                "latest_sha256": sha(self.latest.read_bytes()), "archive_sha256": sha(f.read_bytes())}

    def baseline(self, pins):
        return read_legacy_baseline(self.data, SCOPE_HASH, pins, NOW, 7200)

    def test_committed_ignores_mirrors_and_newer_orphan(self):
        self.commit()
        self.latest.write_bytes(b"bad")
        self.manifest.write_bytes(b"bad")
        record_attempt(self.state, A2, "started")
        def stop():
            raise RuntimeError("interruption")
        with self.assertRaises(RuntimeError):
            publish_complete(self.state, self.archive, A2, payload(C2), before_commit=stop)
        self.assertEqual(len(list(self.archive.glob("*.gz"))), 2)
        r = self.current()
        self.assertEqual(r["payload"], payload())
        self.assertEqual(r["last_attempt"]["status"], "started")
        self.assertFalse(r["publication_authorized"])
        publish_complete(self.state, self.archive, A2, payload(C2))
        self.assertEqual(self.current()["payload"], payload(C2))

    def test_failed_or_partial_attempt_never_freshens_old_data(self):
        self.commit()
        record_attempt(self.state, A2, "started")
        record_attempt(self.state, A2, "failed")
        r = self.current(60)
        self.assertEqual(r["freshness"], "stale")
        self.assertEqual(r["last_attempt"]["status"], "failed")
        self.assertEqual(r["payload"], payload())

    def test_no_baseline_does_not_scan_archive(self):
        record_attempt(self.state, A, "started")
        create_archive(self.archive / "samrad_20261230T100001Z.json.gz", payload())
        r = self.current()
        self.assertEqual(r["status"], "no_baseline")
        self.assertIsNone(r["payload"])

    def test_missing_state_does_not_fall_back_to_legacy(self):
        self.legacy()
        with self.assertRaises(ValueError):
            self.current()

    def test_corrupt_state_does_not_fall_back_or_migrate(self):
        pins = self.legacy()
        self.state.write_text("{}")
        with self.assertRaises(ValueError):
            self.current()
        with self.assertRaises(ValueError):
            self.baseline(pins)

    def test_legacy_read_only_no_invented_attempt(self):
        pins = self.legacy()
        before = {p: p.read_bytes() for p in self.data.rglob("*") if p.is_file()}
        r = self.baseline(pins)
        self.assertEqual(r["status"], "legacy_baseline_candidate")
        self.assertIsNone(r["last_attempt"])
        self.assertEqual(r["payload"], payload())
        self.assertFalse(r["publication_authorized"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.data.rglob("*") if p.is_file()})

    def test_legacy_pair_disagreement_even_with_matching_pins(self):
        pins = self.legacy()
        self.latest.write_bytes(encoded(payload(C2)))
        pins["latest_sha256"] = sha(self.latest.read_bytes())
        with self.assertRaisesRegex(ValueError, "disagree"):
            self.baseline(pins)

    def test_legacy_wrong_pin(self):
        pins = self.legacy()
        pins["manifest_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.baseline(pins)

    def test_archive_corruption(self):
        state = self.commit()
        f = self.archive / state["last_complete_archive"]["name"]
        f.write_bytes(b"bad")
        with self.assertRaises(ValueError):
            self.current()

    def test_receipt_mutations(self):
        state = self.commit()
        for field, value in (("schema_version", True), ("last_attempt", None),
                             ("last_attempt", {"attempted_at": A2, "status": "success"}),
                             ("last_complete_archive", {"name": "../x", "bytes": 1, "sha256": "0"*64}),
                             ("last_success", {"attempted_at": A, "checked_at": C, "scope_hash": "0"*64})):
            with self.subTest(field=field, value=value):
                self.state.write_bytes(encoded({**state, field: value}))
                with self.assertRaises(ValueError):
                    self.current()

    def test_future_and_age_limit(self):
        self.commit()
        with self.assertRaises(ValueError):
            read_current(self.data, SCOPE_HASH, A, 60)
        with self.assertRaises(ValueError):
            self.current(True)
        self.assertEqual(self.current(3601)["freshness"], "within_age_limit")
        self.assertEqual(self.current(3600)["freshness"], "stale")

    def test_native_counter_mismatch_rejected_before_archive(self):
        p = payload()
        p["layers"]["lines"]["records_in_scope"] = 1
        record_attempt(self.state, A, "started")
        before = self.state.read_bytes()
        with self.assertRaisesRegex(ValueError, "counts mismatch"):
            publish_complete(self.state, self.archive, A, p)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertFalse(self.archive.exists())


if __name__ == "__main__":
    unittest.main()
