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
from scripts.samrad_legacy_presence import qualify_legacy_presence, REVIEWED_WRITER_BLOB, UNOBSERVED
from scripts.samrad_snapshot_reader import validate_complete_payload
from scripts.samrad_profile_cohort import validate_cohort, NATIVE_WRITER_CONTEXT
from scripts.samrad_dual_profile_audit import aggregate_dual_profile, main as dual_main, PINS_SHA256, COHORT_SHA256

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

class LegacyPresenceTests(unittest.TestCase):
    def make(self, change=None):
        path, raw, _, _ = fixture(1)
        payload = json.loads(gzip.decompress(raw))
        for name in LAYERS:
            layer, counts = payload["layers"][name], payload["counts"][name]
            layer["layer"] = name
            for key in UNOBSERVED:
                del layer[key]
                del counts[key]
        payload["layers"]["points"].update(
            pages=1, records_fetched=3, records_in_scope=1,
            features=[{"id": 0, "properties": {}, "geometry": {"type": "Point", "coordinates": [0, 0]}}])
        payload["counts"]["points"].update(pages=1, records_fetched_in_envelope=3, records_in_scope=1)
        if change:
            change(payload)
        raw = gzip.compress(canonical(payload), mtime=0)
        return payload, raw, {"path": path, "blob": git_blob_id(raw), "bytes": len(raw)}

    def test_presence_only_preserves_unknown_and_original_strict_hold(self):
        payload, raw, entry = self.make()
        result = qualify_legacy_presence(raw, entry, SCOPE_HASH, reviewed_writer_blob=REVIEWED_WRITER_BLOB)
        self.assertEqual(result["status"], "legacy_presence_only_candidate")
        self.assertEqual(result["unobserved_counters"], UNOBSERVED)
        for key in ("complete", "source_total_reconciled", "absence_authorized",
                    "baseline_authorized", "publication_authorized", "event_authorized"):
            self.assertIs(result[key], False)
        self.assertNotIn("payload", result)
        self.assertNotIn("features", result)
        self.assertEqual(json.loads(gzip.decompress(raw)), payload)
        with self.assertRaises(ValueError):
            validate_complete_payload(payload, payload["checked_at"], SCOPE_HASH)

    def test_profile_requires_explicit_reviewed_writer_and_exact_pin(self):
        _, raw, entry = self.make()
        for wrong in ("0"*40, None):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                qualify_legacy_presence(raw, entry, SCOPE_HASH, reviewed_writer_blob=wrong)
        for wrong in ({**entry, "blob": "0"*40}, {**entry, "bytes": len(raw)+1},
                      {**entry, "path": "data/samrad_snapshots/samrad_20000102T000000Z.json.gz"}):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                qualify_legacy_presence(raw, wrong, SCOPE_HASH, reviewed_writer_blob=REVIEWED_WRITER_BLOB)
        with self.assertRaises(ValueError):
            qualify_legacy_presence(raw, entry, "0"*64, reviewed_writer_blob=REVIEWED_WRITER_BLOB)

    def test_reject_malformed_or_mixed_counter_profile(self):
        cases = [
            lambda p: p.update(schema_version=True),
            lambda p: p.update(status="partial"),
            lambda p: p["counts"]["points"].update(pages=True),
            lambda p: p["counts"]["points"].update(records_outside_scope=0),
            lambda p: p["layers"]["points"].update(records_missing_geometry=0),
            lambda p: p["counts"]["points"].pop("pages"),
            lambda p: p["counts"]["points"].update(records_fetched_in_envelope=2),
            lambda p: (p["layers"]["points"].update(pages=0), p["counts"]["points"].update(pages=0)),
            lambda p: (p["layers"]["points"].update(records_fetched=0), p["counts"]["points"].update(records_fetched_in_envelope=0)),
            lambda p: p["layers"]["points"]["features"][0].update(geometry={}),
            lambda p: p["layers"]["points"]["features"][0].update(id=None),
            lambda p: p["counts"].pop("areas"),
        ]
        for n, change in enumerate(cases):
            _, raw, entry = self.make(change)
            with self.subTest(case=n), self.assertRaises(ValueError):
                qualify_legacy_presence(raw, entry, SCOPE_HASH, reviewed_writer_blob=REVIEWED_WRITER_BLOB)

    def test_expanded_bytes_and_gzip_fail_closed(self):
        _, raw, entry = self.make()
        with patch("scripts.samrad_legacy_presence.MAX_EXPANDED", 1), self.assertRaises(ValueError):
            qualify_legacy_presence(raw, entry, SCOPE_HASH, reviewed_writer_blob=REVIEWED_WRITER_BLOB)
        bad = b"not-gzip"
        with self.assertRaises(ValueError):
            qualify_legacy_presence(bad, {**entry, "blob": git_blob_id(bad), "bytes": len(bad)},
                                    SCOPE_HASH, reviewed_writer_blob=REVIEWED_WRITER_BLOB)


class ProfileCohortTests(unittest.TestCase):
    def make(self):
        pins, _ = AuditTests().make()
        raw = canonical(pins)
        items = []
        for n, entry in enumerate(pins["archives"]):
            writer = REVIEWED_WRITER_BLOB if n == 0 else NATIVE_WRITER_CONTEXT
            items.append({"entry": dict(entry), "introducing_commit": "a"*40, "parent_commit": "b"*40,
                          "introducing_tree": "c"*40, "archive_tree": "d"*40, "writer_blob": writer,
                          "parent_writer_blob": writer, "profile": "legacy_presence_candidate" if n == 0
                          else "native_strict_candidate", "context": "archive_commit",
                          "runner_attested": False, "related_run_ids": []})
        cohort = {"schema_version": 1, "repository": pins["repository"], "pins_sha256": sha(raw),
                  "evidence_kind": "git_tree_writer_context_only", "runner_attested": False,
                  "publication_authorized": False, "entries": items}
        return raw, cohort

    def validate(self, pins, cohort):
        raw = canonical(cohort)
        return validate_cohort(pins, raw, approved_pins_sha256=sha(pins), approved_cohort_sha256=sha(raw))

    def test_exact_membership_routes_without_attestation(self):
        pins, cohort = self.make()
        result = self.validate(pins, cohort)
        self.assertEqual([x["profile"] for x in result.values()],
                         ["legacy_presence_candidate", "native_strict_candidate"])
        self.assertTrue(all(x["runner_attested"] is False for x in result.values()))

    def test_mutated_membership_and_authority_fail_even_with_recomputed_hash(self):
        changes = [
            lambda c: c.update(runner_attested=True),
            lambda c: c.update(publication_authorized=True),
            lambda c: c.update(pins_sha256="0"*64),
            lambda c: c["entries"].reverse(),
            lambda c: c["entries"].pop(),
            lambda c: c["entries"][0]["entry"].update(bytes=True),
            lambda c: c["entries"][0]["entry"].update(blob="0"*40),
            lambda c: c["entries"][0].update(parent_writer_blob="0"*40),
            lambda c: c["entries"][0].update(profile="native_strict_candidate"),
            lambda c: c["entries"][0].update(runner_attested=True),
            lambda c: c["entries"][0].update(context="restored_archive"),
            lambda c: c["entries"][0].update(related_run_ids=[1, 1]),
            lambda c: c["entries"][1].update(writer_blob=REVIEWED_WRITER_BLOB,
                    parent_writer_blob=REVIEWED_WRITER_BLOB, profile="legacy_presence_candidate"),
        ]
        for n, change in enumerate(changes):
            pins, cohort = self.make()
            change(cohort)
            with self.subTest(case=n), self.assertRaises(ValueError):
                self.validate(pins, cohort)

    def test_unapproved_cohort_digest_rejected(self):
        pins, cohort = self.make()
        with self.assertRaises(ValueError):
            validate_cohort(pins, canonical(cohort), approved_pins_sha256=sha(pins),
                            approved_cohort_sha256="0"*64)

    def test_retained_metadata_cohort_exact_pins_no_payload_reads(self):
        root = Path(__file__).resolve().parents[1] / "docs" / "snapshot-rehearsals"
        result = validate_cohort(
            (root / "samrad-s3d-pins-20261230.json").read_bytes(),
            (root / "samrad-s3d-profile-cohort-20261230.json").read_bytes(),
            approved_pins_sha256="921db82434d2426a08613f75b88d3685ef8ba16eb04423d9266af1ed288d7287",
            approved_cohort_sha256="c4a97301c31990f23601cc43b17848bc80fab48d1b995f19e1ebb6a0e9e76662")
        self.assertEqual(len(result), 45)
        self.assertEqual(sum(v["profile"] == "legacy_presence_candidate" for v in result.values()), 24)
        self.assertEqual(sum(v["profile"] == "native_strict_candidate" for v in result.values()), 21)
        self.assertTrue(all(v["runner_attested"] is False for v in result.values()))


class DualProfileTests(unittest.TestCase):
    def make(self, legacy=True, change=None, bad_latest=False, native_route=False):
        pins, read = AuditTests().make(bad_latest=bad_latest)
        _, cohort = ProfileCohortTests().make()
        first = pins["archives"][0]
        if legacy:
            _, raw, entry = LegacyPresenceTests().make(change)
            first.update(entry)
            original = read
            read = Mock(side_effect=lambda e: raw if e is first or e["path"] == first["path"] else original(e))
        cohort["entries"][0]["entry"] = dict(first)
        if native_route:
            cohort["entries"][0].update(writer_blob=NATIVE_WRITER_CONTEXT,
                                        parent_writer_blob=NATIVE_WRITER_CONTEXT,
                                        profile="native_strict_candidate")
        cohort["pins_sha256"] = sha(canonical(pins))
        return pins, cohort, read

    def audit(self, pins, cohort, read, **kwargs):
        p, c = canonical(pins), canonical(cohort)
        return aggregate_dual_profile(p, c, approved_pins_sha256=kwargs.get("pins_digest", sha(p)),
                                      approved_cohort_sha256=kwargs.get("cohort_digest", sha(c)),
                                      reader_factory=kwargs.get("factory", lambda: read))

    def test_mixed_profile_strict_report_identical_one_read_and_expansion(self):
        pins, cohort, read = self.make()
        strict = aggregate_audit(pins, read)
        read.reset_mock()
        with patch("scripts.samrad_compatibility_audit.gzip.GzipFile", wraps=gzip.GzipFile) as expand:
            result = self.audit(pins, cohort, read)
            self.assertEqual(expand.call_count, 2)
        self.assertEqual(result["strict"], strict)
        self.assertEqual(strict["status"], "HOLD")
        self.assertEqual(result["status"], "PASS_PROFILE_DIAGNOSTIC_ONLY")
        self.assertEqual((result["legacy_presence_only"], result["native_strict_compatible"]), (1, 1))
        self.assertEqual(result["profile_unclassified"], 0)
        self.assertEqual([x.args[0] for x in read.call_args_list], pins["archives"] + pins["legacy"])
        for flag in ("runner_attested", "source_total_reconciled", "absence_authorized",
                     "baseline_authorized", "event_authorized", "publication_authorized"):
            self.assertIs(result[flag], False)
        self.assertNotIn("samrad_", json.dumps(result))
        self.assertNotIn("synthetic", json.dumps(result))

    def test_wrong_profile_never_falls_back(self):
        for legacy, route in ((True, True), (False, False)):
            with self.subTest(legacy=legacy):
                pins, cohort, read = self.make(legacy=legacy, native_route=route)
                result = self.audit(pins, cohort, read)
                self.assertEqual(result["status"], "HOLD")
                self.assertEqual(result["legacy_presence_only"], 0)
                self.assertEqual(result["legacy_rejected"] + result["native_rejected"], 1)
                self.assertEqual(read.call_count, 4)

    def test_legacy_additional_defects_not_hidden_by_strict_counter_group(self):
        for change in (
                lambda p: p["layers"]["points"]["features"][0].update(geometry={}),
                lambda p: p["layers"]["points"]["features"][0].update(id=None),
                lambda p: p.update(scope={"private-sentinel": 1}),
                lambda p: p["counts"]["points"].update(pages=True)):
            pins, cohort, read = self.make(change=change)
            result = self.audit(pins, cohort, read)
            self.assertEqual(result["status"], "HOLD")
            self.assertEqual(result["legacy_rejected"], 1)
            self.assertNotIn("private-sentinel", json.dumps(result))

    def test_invalid_digest_or_membership_zero_reader_construction(self):
        for mode in ("pins", "cohort", "membership"):
            pins, cohort, read = self.make()
            factory = Mock(return_value=read)
            kw = {"factory": factory}
            if mode == "membership":
                cohort["entries"].pop()
            else:
                kw[mode + "_digest"] = "0"*64
            result = self.audit(pins, cohort, read, **kw)
            self.assertEqual(result["status"], "HOLD")
            self.assertIsNone(result["strict"])
            factory.assert_not_called()
            read.assert_not_called()

    def test_transport_identity_gzip_and_total_expansion_fail_closed(self):
        for mode in ("transport", "identity", "gzip", "expansion"):
            pins, cohort, read = self.make()
            if mode == "transport":
                read = Mock(side_effect=RuntimeError("private-sentinel"))
            elif mode == "identity":
                read = Mock(return_value=b"wrong")
            elif mode == "gzip":
                raw = b"not-gzip"
                pins["archives"][0].update(blob=git_blob_id(raw), bytes=len(raw))
                cohort["entries"][0]["entry"] = dict(pins["archives"][0])
                cohort["pins_sha256"] = sha(canonical(pins))
                read = Mock(return_value=raw)
            limit = 1 if mode == "expansion" else 256 * 1024 * 1024
            with patch("scripts.samrad_compatibility_audit.MAX_EXPANDED", limit):
                result = self.audit(pins, cohort, read)
            self.assertEqual(result["status"], "HOLD")
            self.assertEqual(result["profile_unclassified"], 2)
            self.assertEqual(read.call_count, 1)
            self.assertNotIn("private-sentinel", json.dumps(result))

    def test_tip_pair_mismatch_remains_hold(self):
        pins, cohort, read = self.make(bad_latest=True)
        result = self.audit(pins, cohort, read)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["strict"]["legacy_pair"], "HOLD")
        self.assertEqual(result["legacy_presence_only"], 1)

    def test_native_tip_identity_hold_before_pair(self):
        pins, cohort, read = self.make()
        pins["seed_tip_sha256"] = "0"*64
        cohort["pins_sha256"] = sha(canonical(pins))
        result = self.audit(pins, cohort, read)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["strict"]["reason_counts"]["seed_tip_digest"], 1)
        self.assertEqual(read.call_count, 2)

    def test_cli_wrong_digest_never_constructs_reader(self):
        with patch("sys.argv", ["audit", "--pins", "missing", "--cohort", "missing",
                                "--confirm-pins-sha256", PINS_SHA256,
                                "--confirm-cohort-sha256", "0"*64]), \
             patch("scripts.samrad_dual_profile_audit.github_reader") as factory, patch("builtins.print"):
            self.assertEqual(dual_main(), 1)
            factory.assert_not_called()


    def test_expansion_ceiling_is_shared_across_profiles(self):
        pins, cohort, read = self.make()
        size = sum(len(gzip.decompress(read(e))) for e in pins["archives"])
        read.reset_mock()
        with patch("scripts.samrad_compatibility_audit.MAX_EXPANDED", size - 1):
            result = self.audit(pins, cohort, read)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["strict"]["reason_counts"], {"strict_payload_or_time": 1, "expanded_bound": 1})
        self.assertEqual(result["legacy_presence_only"], 1)
        self.assertEqual(result["profile_unclassified"], 1)
        self.assertEqual(read.call_count, 2)

    def test_cli_exact_real_metadata_with_fake_reader_only(self):
        root = Path(__file__).resolve().parents[1] / "docs" / "snapshot-rehearsals"
        argv = ["audit", "--pins", str(root / "samrad-s3d-pins-20261230.json"),
                "--cohort", str(root / "samrad-s3d-profile-cohort-20261230.json"),
                "--confirm-pins-sha256", PINS_SHA256, "--confirm-cohort-sha256", COHORT_SHA256]
        read = Mock(side_effect=RuntimeError("private-sentinel"))
        with patch("sys.argv", argv), patch("scripts.samrad_dual_profile_audit.github_reader",
                                            return_value=read) as factory, patch("builtins.print") as output:
            self.assertEqual(dual_main(), 1)
            factory.assert_called_once()
            read.assert_called_once()
            report = json.loads(output.call_args.args[0])
            self.assertEqual(report["profile_expected"], 45)
            self.assertEqual(report["profile_unclassified"], 45)
            self.assertNotIn("private-sentinel", json.dumps(report))

    def test_full_size_45_member_synthetic_roster_uses_47_reads(self):
        pins, cohort, _ = self.make()
        old_template, _, _ = LegacyPresenceTests().make()
        native_template = json.loads(gzip.decompress(fixture(2)[1]))
        contents, archives, entries = {}, [], []
        for n in range(45):
            is_old = n < 24
            payload = json.loads(json.dumps(old_template if is_old else native_template))
            month, day = n // 15 + 1, n % 15 + 1
            payload["checked_at"] = f"2000-{month:02d}-{day:02d}T00:00:00Z"
            path = f"data/samrad_snapshots/samrad_2000{month:02d}{day:02d}T000000Z.json.gz"
            raw = gzip.compress(canonical(payload), mtime=0)
            contents[path] = raw
            entry = {"path": path, "blob": git_blob_id(raw), "bytes": len(raw)}
            archives.append(entry)
            template = cohort["entries"][0 if is_old else 1]
            entries.append({**template, "entry": entry})
        manifest = json.loads(fixture(2)[2])
        manifest.update(checked_at=payload["checked_at"],
                        snapshot={"path": path, "bytes": len(raw), "sha256": sha(raw)})
        contents["data/samrad_latest_manifest.json"] = canonical(manifest)
        contents["data/samrad_latest.json"] = (json.dumps(json.loads(canonical(payload)),
                                             ensure_ascii=False, indent=2) + "\n").encode()
        pins.update(archives=archives, seed_tip_sha256=sha(raw))
        for item in pins["legacy"]:
            body = contents[item["path"]]
            item.update(blob=git_blob_id(body), bytes=len(body))
        cohort.update(entries=entries, pins_sha256=sha(canonical(pins)))
        read = Mock(side_effect=lambda e: contents[e["path"]])
        result = self.audit(pins, cohort, read)
        self.assertEqual(result["status"], "PASS_PROFILE_DIAGNOSTIC_ONLY")
        self.assertEqual(result["strict"]["status"], "HOLD")
        self.assertEqual((result["legacy_presence_only"], result["native_strict_compatible"]), (24, 21))
        self.assertEqual(read.call_count, 47)
        self.assertEqual(len({x.args[0]["blob"] for x in read.call_args_list}), 47)
        self.assertEqual(result["strict"]["payload_bytes_read"], sum(map(len, contents.values())))


if __name__ == "__main__":
    unittest.main()
