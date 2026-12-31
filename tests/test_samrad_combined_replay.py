"""Forty-five synthetic profiles, exact metadata and all scoped replay gates."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import gzip
import json
import unittest
from unittest.mock import Mock, patch

from scripts.samrad_archive_receipt import canonical, sha, COUNTS, LAYERS
from scripts.samrad_compatibility_audit import git_blob_id
from scripts.samrad_legacy_presence import REVIEWED_WRITER_BLOB, UNOBSERVED
from scripts.samrad_profile_cohort import NATIVE_WRITER_CONTEXT
from scripts.samrad_snapshot_reader import timestamp_name
from scripts.samrad_archive_custody import PREFIX
from scripts.samrad_history_audit import BUNDLE_PATH
from scripts.samrad_combined_replay import rehearsal
from test_samrad_compatibility_audit import fixture, SCOPE_HASH
from test_samrad_history_parity import feature, builder_identity_fixture
from test_samrad_history_links import fixture_builder, planned


def make_fixture(build, change_retained=None, bad_profile=False, padding_bytes=0, tip_padding_bytes=0):
    contents, archives, native = {}, [], []
    def add(path, raw):
        contents[path] = raw
        return {"path": path, "blob": git_blob_id(raw), "bytes": len(raw)}

    for i in range(45):
        p = json.loads(gzip.decompress(fixture(1)[1]))
        p["checked_at"] = (datetime(2000, 1, 1, tzinfo=timezone.utc) + timedelta(days=i)).isoformat().replace("+00:00", "Z")
        if padding_bytes or (i == 44 and tip_padding_bytes):
            p["synthetic_padding"] = "x" * (tip_padding_bytes if i == 44 and tip_padding_bytes else padding_bytes)
        path = PREFIX + timestamp_name(p["checked_at"])
        legacy = i < 24
        case = feature(99 if legacy else 9, Beteckn="Legacy-only" if legacy else "Case A",
                       Kommun="TEST", Inkomdatum="2000-01-01T00:00:00Z",
                       Status="old" if legacy else "version-" + str(i % 2))
        case["geometry"]["coordinates"] = [15.0, 63.0]
        p["layers"]["points"].update(features=[case], pages=1, records_fetched=1, records_in_scope=1)
        p["counts"]["points"].update(pages=1, records_fetched_in_envelope=1, records_in_scope=1)
        if legacy:
            for name in LAYERS:
                p["layers"][name]["layer"] = name
                for counter in UNOBSERVED:
                    p["layers"][name].pop(counter)
                    p["counts"][name].pop(counter)
            if bad_profile and i == 0:
                p["counts"]["points"]["pages"] = True
        else:
            native.append((path, p))
        raw = gzip.compress(canonical(p), mtime=0)
        archives.append(add(path, raw))

    tip, p = archives[-1], native[-1][1]
    manifest = {k: p[k] for k in ("schema_version", "source_id", "status", "checked_at", "scope", "scope_hash")}
    manifest.update(completeness_status="complete_for_configured_scope", source_total_reconciled=False,
        snapshot={"path": tip["path"], "bytes": tip["bytes"], "sha256": sha(contents[tip["path"]])},
        layers={name: {"status": "complete_for_configured_scope", "pagination_status": "exhausted",
                        **p["counts"][name]} for name in LAYERS})
    legacy_pair = [add("data/samrad_latest.json",
                       (json.dumps(json.loads(canonical(p)), ensure_ascii=False, indent=2) + "\n").encode()),
                   add("data/samrad_latest_manifest.json", canonical(manifest))]
    pins = {"schema_version": 1, "repository": "dahlinrobert-lgtm/Skog",
            "main": "a"*40, "protected_seed": "b"*40, "scope_hash": SCOPE_HASH,
            "archives": archives, "legacy": legacy_pair, "seed_tip_sha256": sha(contents[tip["path"]])}
    pr = canonical(pins)
    cohort = {"schema_version": 1, "repository": pins["repository"], "pins_sha256": sha(pr),
              "evidence_kind": "git_tree_writer_context_only", "runner_attested": False,
              "publication_authorized": False, "entries": []}
    for i, entry in enumerate(archives):
        writer = REVIEWED_WRITER_BLOB if i < 24 else NATIVE_WRITER_CONTEXT
        cohort["entries"].append({"entry": entry, "introducing_commit": "a"*40, "parent_commit": "b"*40,
            "introducing_tree": "c"*40, "archive_tree": "d"*40, "writer_blob": writer,
            "parent_writer_blob": writer, "profile": "legacy_presence_candidate" if i < 24 else "native_strict_candidate",
            "context": "archive_commit", "runner_attested": False, "related_run_ids": []})
    cr = canonical(cohort)
    latest = planned()
    latest["checked_at"] = "2000-02-20T00:00:00Z"
    latest["cutting_notifications"]["features"][0]["geometry"]["coordinates"] = [15.0, 63.0]
    history = {"cases": {}}
    retained = build(deepcopy(latest), deepcopy(history), samrad=None, samrad_snapshots=deepcopy(native))
    if change_retained:
        change_retained(retained)
    body = canonical(retained)
    pin = {"schema_version": 1, "repository": pins["repository"], "reviewed_commit": "a"*40,
           "pins_sha256": sha(pr), "cohort_sha256": sha(cr), "bundle": add(BUNDLE_PATH, body)}
    br = canonical(pin)
    context = {"synthetic": True, "prior_digests": [sha(pr), sha(cr), sha(br)],
               "retained_sha256": sha(body), "planned": [
                   add("data/latest.json", canonical(latest)), add("data/notification_history.json", canonical(history))]}
    xr = canonical(context)
    raw = (pr, cr, br, xr)
    return raw, tuple(sha(x) for x in raw), contents, native, retained


def run_fixture(fixture_data, builder, schema_check, helpers, reader=None):
    raw, digests, contents, _, _ = fixture_data
    return rehearsal(*raw, digests=digests, fixture_reader=reader or (lambda e: contents[e["path"]]),
                     builder=builder, schema_check=schema_check,
                     canonical_hash=helpers["canonical_hash"], usable_case_number=helpers["usable_case_number"])


class CombinedReplayTests(unittest.TestCase):
    def setUp(self):
        self.build = fixture_builder()
        self.helpers = builder_identity_fixture()
        self.schema = Mock(return_value=True)  # explicit stub; real schema in GIS suite

    def execute(self, data=None, builder=None):
        data = data or make_fixture(self.build)
        self.reader = Mock(side_effect=lambda e: data[2][e["path"]])
        self.builder = Mock(wraps=builder or self.build)
        return run_fixture(data, self.builder, self.schema, self.helpers, self.reader)

    def test_exact_fifty_reads_native_only_and_all_gates(self):
        data = make_fixture(self.build)
        report = self.execute(data)
        self.assertEqual(report["status"], "PASS_SYNTHETIC_COMPOSITION_ONLY", report)
        self.assertEqual(report["profile"]["strict"]["status"], "HOLD")
        self.assertEqual((report["attempted_reads"], report["native_replayed"], report["legacy_witnesses"]), (50,21,24))
        self.assertEqual(self.builder.call_args.kwargs["samrad_snapshots"], data[3])
        self.assertIsNone(self.builder.call_args.kwargs["samrad"])
        self.assertEqual(report["identity"]["counts"]["events"]["legacy_only_not_in_retained"], 1)
        self.assertEqual([x.args[0]["path"] for x in self.reader.call_args_list][-3:],
                         [BUNDLE_PATH, "data/latest.json", "data/notification_history.json"])
        self.assertEqual(self.schema.call_count, 2)
        self.assertFalse(report["publication_authorized"])
        self.assertNotIn("Legacy-only", json.dumps(report))

    def test_bad_profile_prevents_retained_and_planned(self):
        report = self.execute(make_fixture(self.build, bad_profile=True))
        self.assertEqual(report["reason"], "profile_hold")
        self.assertLess(report["attempted_reads"], 48)
        self.builder.assert_not_called()

    def test_identity_hold_prevents_planned(self):
        data = make_fixture(self.build, lambda b: b["evidence"].clear())
        report = self.execute(data)
        self.assertEqual(report["reason"], "retained_or_identity_hold")
        self.assertEqual(report["attempted_reads"], 48)
        self.builder.assert_not_called()

    def test_semantic_hold_prevents_link_gate(self):
        data = make_fixture(self.build, lambda b: b["events"][-1].update(summary="private-sentinel"))
        with patch("scripts.samrad_combined_replay.compare_spatial_links") as compare:
            report = self.execute(data)
            compare.assert_not_called()
        self.assertEqual(report["reason"], "semantic_hold")
        self.assertNotIn("private-sentinel", json.dumps(report))

    def test_explained_legacy_only_retained_rows_still_semantic_hold(self):
        from test_samrad_history_parity import payload
        legacy = feature(99, Beteckn="Legacy-only", Kommun="TEST",
                         Inkomdatum="2000-01-01T00:00:00Z", Status="old")
        legacy["geometry"]["coordinates"] = [15.0, 63.0]
        runs, obs, events, evidence, _ = self.helpers["build_samrad_history"](
            [("synthetic-explained-extra", payload(1, [legacy]))])
        def extra(bundle):
            for key, rows in zip(("source_runs", "observations", "events", "evidence"),
                                 (runs, obs, events, evidence), strict=True):
                bundle[key].extend(rows)
        report = self.execute(make_fixture(self.build, extra))
        self.assertEqual(report["identity"]["status"], "PASS_IDENTITY_SUPPORT_ONLY")
        self.assertEqual(report["identity"]["counts"]["events"]["retained_legacy_only_supported"], 1)
        self.assertEqual(report["reason"], "semantic_hold")
        self.assertEqual(report["semantic"]["counts"]["events"]["retained_extra"], 1)
        self.assertIsNone(report["links"])

    def test_link_difference_holds(self):
        data = make_fixture(self.build, lambda b: b["relationships"][0].update(match_method="different"))
        report = self.execute(data)
        self.assertEqual(report["reason"], "links_hold")
        self.assertEqual(report["semantic"]["status"], "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY")

    def test_schema_refusal_before_planned_and_after_build(self):
        for verdicts, expected in (([False], 48), ([True, False], 50), ([1], 48)):
            self.schema = Mock(side_effect=verdicts)
            report = self.execute()
            self.assertEqual(report["status"], "HOLD")
            self.assertEqual(report["attempted_reads"], expected)

    def test_retained_sha_mismatch_stops_at_48(self):
        data = make_fixture(self.build)
        raw = list(data[0])
        context = json.loads(raw[-1])
        context["retained_sha256"] = "0"*64
        raw[-1] = canonical(context)
        report = self.execute((tuple(raw), tuple(sha(x) for x in raw), *data[2:]))
        self.assertEqual(report["reason"], "retained_or_identity_hold")
        self.assertEqual(report["attempted_reads"], 48)
        self.builder.assert_not_called()

    def test_builder_exception_or_fallback_never_passes(self):
        def boom(*args, **kwargs):
            raise RuntimeError("private-sentinel")
        report = self.execute(builder=boom)
        self.assertEqual(report["reason"], "builder_or_schema_hold")
        self.assertIsNone(report["semantic"])
        self.assertNotIn("private-sentinel", json.dumps(report))
        def fallback(latest, history, **kwargs):
            return self.build(latest, history, samrad=None, samrad_snapshots=[])
        report = self.execute(builder=fallback)
        self.assertEqual(report["reason"], "semantic_hold")

    def test_metadata_mutation_zero_reads(self):
        data = make_fixture(self.build)
        for i in range(4):
            raw = list(data[0]); raw[i] += b" "
            report = self.execute((tuple(raw), *data[1:]))
            self.assertEqual(report["attempted_reads"], 0)
            self.reader.assert_not_called()

    def test_byte_identity_and_parsed_budget_fail_closed(self):
        data = make_fixture(self.build)
        for index in (0, 47, 48, 49):
            reader = Mock(side_effect=lambda e: b"bad" if e["path"] == list(data[2])[index] else data[2][e["path"]])
            report = run_fixture(data, self.build, self.schema, self.helpers, reader)
            self.assertEqual(report["status"], "HOLD")
            self.assertEqual(report["attempted_reads"], index + 1)
        with patch("scripts.samrad_combined_replay.MAX_NODES", 1):
            report = self.execute(data)
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["attempted_reads"], 1)


if __name__ == "__main__":
    unittest.main()
