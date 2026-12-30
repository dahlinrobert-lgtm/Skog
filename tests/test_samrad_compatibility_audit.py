"""Synthetic only; never send live API calls."""
import base64
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts.samrad_archive_receipt import canonical, sha, SOURCE, COUNTS, LAYERS
from scripts.samrad_compatibility_audit import aggregate_audit, git_blob_id, github_reader, main, archive_rejection_groups

SCOPE = {"synthetic": True}
SCOPE_HASH = sha(canonical(SCOPE))


def fixture(day, invalid=False):
    shared = {"schema_version": 1, "source_id": SOURCE, "status": "success",
              "checked_at": f"2000-01-{day:02d}T00:00:00Z", "scope": SCOPE,
              "scope_hash": SCOPE_HASH}
    counts = dict.fromkeys(COUNTS, 0)
    payload = {**shared, "counts": {n: dict(counts) for n in LAYERS},
               "layers": {n: {"status": "success", "features": [], "records_fetched": 0,
                              **{k: v for k, v in counts.items() if k != "records_fetched_in_envelope"}}
                          for n in LAYERS}}
    if invalid:
        payload["layers"]["lines"]["records_in_scope"] = 1
    raw = gzip.compress(canonical(payload), mtime=0)
    path = f"data/samrad_snapshots/samrad_200001{day:02d}T000000Z.json.gz"
    manifest = {**shared, "completeness_status": "complete_for_configured_scope",
                "source_total_reconciled": False,
                "snapshot": {"path": path, "bytes": len(raw), "sha256": sha(raw)},
                "layers": {n: {"status": "complete_for_configured_scope",
                               "pagination_status": "exhausted", **counts} for n in LAYERS}}
    latest = (json.dumps(json.loads(canonical(payload)), ensure_ascii=False, indent=2) + "\n").encode()
    return path, raw, canonical(manifest), latest


class AuditTests(unittest.TestCase):
    def make(self, invalid=False, bad_latest=False):
        first, tip = fixture(1, invalid), fixture(2)
        contents = {first[0]: first[1], tip[0]: tip[1],
                    "data/samrad_latest_manifest.json": tip[2],
                    "data/samrad_latest.json": first[3] if bad_latest else tip[3]}
        def entry(path):
            raw = contents[path]
            return {"path": path, "blob": git_blob_id(raw), "bytes": len(raw)}
        pins = {"schema_version": 1, "repository": "dahlinrobert-lgtm/Skog",
                "main": "a"*40, "protected_seed": "b"*40, "scope_hash": SCOPE_HASH,
                "archives": [entry(first[0]), entry(tip[0])],
                "legacy": [entry("data/samrad_latest.json"), entry("data/samrad_latest_manifest.json")],
                "seed_tip_sha256": sha(tip[1])}
        return pins, Mock(side_effect=lambda entry: contents[entry["path"]])

    def test_exact_aggregate_pass_no_identifiers(self):
        pins, read = self.make()
        result = aggregate_audit(pins, read)
        self.assertEqual(result["status"], "PASS_COMPATIBILITY_ONLY")
        self.assertEqual((result["archive_compatible"], result["legacy_pair"]), (2, "MATCH"))
        self.assertEqual(read.call_count, 4)
        self.assertFalse(result["publication_authorized"])
        self.assertNotIn("samrad_", json.dumps(result))
        self.assertNotIn("synthetic", json.dumps(result))
        self.assertEqual(result["archive_rejection_group_counts"], {})

    def test_incompatible_member_not_silently_excluded(self):
        pins, read = self.make(invalid=True)
        result = aggregate_audit(pins, read)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual((result["archive_compatible"], result["archive_incompatible"]), (1, 1))
        self.assertEqual(result["legacy_pair"], "MATCH")

    def with_first_payload(self, change=None, raw_json=None):
        pins, read = self.make()
        first = pins["archives"][0]
        payload = json.loads(gzip.decompress(read(first)))
        if change:
            change(payload)
        raw = gzip.compress(canonical(payload) if raw_json is None else raw_json, mtime=0)
        first.update(blob=git_blob_id(raw), bytes=len(raw))
        return pins, Mock(side_effect=lambda entry: raw if entry is first else read(entry))

    def test_rejection_groups_preserve_hold_and_exact_reads(self):
        cases = [
            ("json_decode", None, b'{"sentinel_private":'),
            ("utc_or_filename", lambda p: p.update(checked_at="2000-01-01T00:00:00+00:00"), None),
            ("utc_or_filename", lambda p: p.update(checked_at="2000-01-03T00:00:00Z"), None),
            ("completeness_counter", lambda p: p["counts"]["points"].pop("pages"), None),
            ("completeness_shape", lambda p: p["layers"].pop("points"), None),
            ("completeness_geometry", lambda p: p["counts"]["areas"].update(records_geometry_error=1), None),
            ("completeness_source_status", lambda p: p.update(status="partial"), None),
            ("receipt_source_schema_status", lambda p: p.update(schema_version=2), None),
            ("receipt_scope_identity", lambda p: p.update(scope={"sentinel_private": True}), None),
            ("receipt_layer_counts", lambda p: p["layers"]["lines"].update(records_in_scope=1), None),
        ]
        for group, change, raw_json in cases:
            with self.subTest(group=group):
                pins, read = self.with_first_payload(change, raw_json)
                result = aggregate_audit(pins, read)
                self.assertEqual(result["status"], "HOLD")
                self.assertEqual(result["reason_counts"], {"strict_payload_or_time": 1})
                self.assertEqual(result["archive_rejection_group_counts"], {group: 1})
                self.assertEqual((result["archive_compatible"], result["archive_incompatible"]), (1, 1))
                self.assertEqual(result["legacy_pair"], "MATCH")
                self.assertEqual(read.call_count, 4)
                self.assertFalse(result["publication_authorized"])
                self.assertNotIn("sentinel_private", json.dumps(result))
                self.assertNotIn("samrad_", json.dumps(result))

    def test_multiple_failures_group_per_archive_not_per_layer(self):
        def change(payload):
            for name in LAYERS:
                payload["counts"][name].pop("pages")
            payload["status"] = "partial"
        pins, read = self.with_first_payload(change)
        result = aggregate_audit(pins, read)
        self.assertEqual(result["archive_incompatible"], 1)
        self.assertEqual(result["archive_rejection_group_counts"],
                         {"completeness_counter": 1, "completeness_source_status": 1})

    def test_unknown_diagnostic_is_fixed_not_exception_text(self):
        payload = json.loads(gzip.decompress(fixture(1)[1]))
        self.assertEqual(archive_rejection_groups("strict_payload", payload,
                                                 ValueError("private-sentinel")), {"unknown"})
        with patch("scripts.samrad_compatibility_audit.assess", side_effect=ValueError("private-sentinel")):
            self.assertEqual(archive_rejection_groups("strict_payload", payload,
                                                     ValueError("private-sentinel")), {"unknown"})
        with patch("scripts.samrad_compatibility_audit.assess", return_value=("private-sentinel",)):
            self.assertEqual(archive_rejection_groups("strict_payload", payload, ValueError()), {"unknown"})

    def test_legacy_pair_mismatch(self):
        pins, read = self.make(bad_latest=True)
        result = aggregate_audit(pins, read)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["legacy_pair"], "HOLD")

    def test_bad_blob_stops_before_further_read(self):
        pins, read = self.make()
        pins["archives"][0]["blob"] = "0"*40
        result = aggregate_audit(pins, read)
        self.assertEqual(result["reason_counts"], {"git_blob_identity": 1})
        self.assertEqual(read.call_count, 1)

    def test_invalid_pins_zero_reads(self):
        pins, read = self.make()
        pins["archives"][0]["bytes"] = True
        self.assertEqual(aggregate_audit(pins, read)["status"], "HOLD")
        read.assert_not_called()

    def test_expanded_bound(self):
        pins, read = self.make()
        with patch("scripts.samrad_compatibility_audit.MAX_EXPANDED", 1):
            result = aggregate_audit(pins, read)
        self.assertEqual(result["reason_counts"], {"expanded_bound": 1})
        self.assertEqual(read.call_count, 1)

    def test_github_read_exact_path_verified_envelope(self):
        raw = b"synthetic"
        entry = {"path": "unused", "blob": git_blob_id(raw), "bytes": len(raw)}
        fake = Mock(status=200)
        fake.read.return_value = json.dumps({"sha": entry["blob"], "encoding": "base64",
                                              "size": len(raw),
                                              "content": base64.b64encode(raw).decode()}).encode()
        with patch("scripts.samrad_compatibility_audit.http.client.HTTPSConnection") as factory:
            conn = factory.return_value
            conn.getresponse.return_value = fake
            self.assertEqual(github_reader("synthetic-token")(entry), raw)
            self.assertEqual(conn.request.call_args.args,
                             ("GET", "/repos/dahlinrobert-lgtm/Skog/git/blobs/" + entry["blob"]))
            conn.close.assert_called_once()

    def test_github_redirect_denial_no_read_no_retry(self):
        for status in (301, 401, 403, 429, 503):
            with self.subTest(status=status), patch("scripts.samrad_compatibility_audit.http.client.HTTPSConnection") as factory:
                conn = factory.return_value
                response = Mock(status=status)
                conn.getresponse.return_value = response
                with self.assertRaises(ValueError):
                    github_reader("token")({"blob": "a"*40, "bytes": 1})
                response.read.assert_not_called()
                conn.request.assert_called_once()
                conn.close.assert_called_once()

    def test_github_reader_rejects_non_blob_path_before_connection(self):
        with patch("scripts.samrad_compatibility_audit.http.client.HTTPSConnection") as factory:
            with self.assertRaises(ValueError):
                github_reader("token")({"blob": "../contents", "bytes": 1})
            factory.assert_not_called()

    def test_approval_wrong_digest_prevents_reader_construction(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "pins.json"
            p.write_text("{}")
            with patch("sys.argv", ["audit", "--pins", str(p), "--confirm-pins-sha256", "0"*64]), \
                 patch("scripts.samrad_compatibility_audit.github_reader") as reader, patch("builtins.print"):
                self.assertEqual(main(), 1)
                reader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
