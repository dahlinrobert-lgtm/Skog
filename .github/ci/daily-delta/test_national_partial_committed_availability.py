"""Read-only projection over actual local synthetic committed receipt lineage."""
import copy
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from national_partial_observation_fixture import SCOPE
from national_partial_custody_fixture import (
    RIGHTS, PRODUCT, LAYER, baseline_pin, digest, canonical, make_packet,
    initialize as legacy_initialize, append as legacy_append,
)
from national_partial_storage_fixture import Receipt, PREFIX, checkpoint, Hold
import national_partial_restart_fixture as restart
from national_partial_freshness_fixture import project, project_committed
from test_national_partial_restart_fixture import CHILD


class CommittedAvailabilityTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection"):
            p = patch(name, side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.objects = Path(self.temp.name)/"fixture-objects.sqlite"
        self.anchor = Path(self.temp.name)/"fixture-anchor.sqlite"
        self.baseline = {"scope": SCOPE, "observed_at": "2026-01-01T12:00:00Z",
                         "ids": ["FX0001", "FX0002", "FX0004"]}
        self.pin = baseline_pin(self.baseline)
        self.open()
        self.addCleanup(self.close)
        self.head = restart.initialize(*self.conns,self.pin)
        self.args = dict(scope=SCOPE, product=PRODUCT, layer=LAYER, rights=RIGHTS,
                         as_of="2026-01-10T12:00:00Z", recent_window_hours=48,
                         requested_ids=["FX0001","FX0002","FX0003","FX0004","FX0005","FX0006"])

    def open(self):
        self.conns = (sqlite3.connect(self.objects), sqlite3.connect(self.objects),
                      sqlite3.connect(self.anchor))

    def close(self):
        for c in self.conns:
            c.close()

    def reopen(self):
        self.close()
        self.open()

    def packet(self, n, at, ids, records, *, final="observed", baseline="default"):
        b = self.baseline if baseline == "default" else baseline
        return make_packet(run_id=f"FXRUN{n:04d}", rights=RIGHTS,
                           product=PRODUCT, layer=LAYER,
                           decision_inputs=dict(scope=SCOPE,observed_at=at,
                               initial_ids=ids,observed_ids=[r["id"] for r in records],
                               integrity_verified=True,final_status=final,
                               final_ids=ids if final=="observed" else None,baseline=b),
                           records=records)

    def first(self):
        return self.packet(1,"2026-01-03T12:00:00Z",["FX0001","FX0002","FX0003"],
                           [{"id":"FX0001","value":"fixture-a"},{"id":"FX0003","value":"fixture-b"}])

    def second(self):
        return self.packet(2,"2026-01-09T12:00:00Z",["FX0001","FX0003","FX0005"],
                           [{"id":"FX0001","value":"fixture-c"},{"id":"FX0005","value":"fixture-b"}],
                           final="failed")

    def commit(self, raw):
        self.head=restart.append(*self.conns,pin=self.pin,expected_head=self.head,
                                 raw=raw,expected_packet_sha=digest(raw))

    def view(self, **kw):
        args=dict(self.args, baseline=self.baseline, pin=self.pin, expected_head=self.head)
        args.update(kw)
        before=copy.deepcopy(args)
        result=project_committed(*self.conns, **args)
        self.assertEqual(args,before)
        for key in ("whole_day_verified","absence_is_removal","change_event_allowed",
                    "customer_publication_allowed","alerts_allowed","production_authority"):
            self.assertIs(result[key],False)
        self.assertEqual(result["attempt_status"],"unknown_no_attempt_ledger")
        self.assertIsNone(result["geographic_coverage"])
        self.assertIsNone(result["source_event_at"])
        for row in result["rows"]:
            self.assertIs(row["current_presence_verified"],False)
            self.assertIsNone(row["source_event_at"])
        return result

    @staticmethod
    def rows(result):
        return {r["fixture_id"]:r for r in result["rows"]}

    def crash(self, raw, stage):
        self.close()
        env=dict(os.environ,PYTHONPATH=str(Path(restart.__file__).resolve().parent))
        result=subprocess.run([sys.executable,"-B","-c",CHILD,
                              str(self.objects),str(self.anchor),self.pin,
                              self.head,raw.hex(),stage],env=env,capture_output=True,timeout=10)
        self.open()
        self.assertEqual(result.returncode,73,result.stderr.decode(errors="replace"))

    def test_exact_parity_two_verified_routes_at_many_cutoffs(self):
        legacy=sqlite3.connect(":memory:")
        self.addCleanup(legacy.close)
        legacy_head=legacy_initialize(legacy,self.pin)
        for raw in (self.first(), self.second()):
            self.commit(raw)
            legacy_head=legacy_append(legacy,pin=self.pin,expected_head=legacy_head,
                                      raw=raw,expected_packet_sha=digest(raw))
        self.reopen()
        for cutoff in ("2025-12-31T12:00:00Z","2026-01-01T12:00:00Z",
                       "2026-01-03T12:00:00Z","2026-01-05T12:00:00Z",
                       "2026-01-05T12:00:01Z","2026-01-10T12:00:00Z"):
            with self.subTest(cutoff=cutoff):
                args=dict(self.args,baseline=self.baseline,pin=self.pin,
                          expected_head=legacy_head,as_of=cutoff)
                self.assertEqual(self.view(as_of=cutoff), project(legacy,**args))

    def test_committed_ages_and_versions(self):
        self.commit(self.first())
        self.commit(self.second())
        v=self.view()
        rows=self.rows(v)
        self.assertEqual(v["last_complete_fixture"]["age_seconds"],9*86400)
        self.assertEqual(v["last_retained_partial"]["observed_count"],2)
        self.assertEqual(v["last_retained_partial"]["unresolved_count"],1)
        self.assertEqual(rows["FX0001"]["evidence_age_seconds"],86400)
        self.assertEqual(rows["FX0001"]["distinct_observed_payload_count"],2)
        self.assertEqual(rows["FX0001"]["latest_positive_sha256"],
                         digest(canonical({"id":"FX0001","value":"fixture-c"})))
        self.assertEqual(rows["FX0003"]["evidence_age_seconds"],7*86400)
        self.assertEqual(rows["FX0003"]["availability"],"positive_older")
        self.assertFalse(rows["FX0003"]["observed_in_latest_retained_partial"])
        self.assertEqual(rows["FX0002"]["availability"],"baseline_only")
        self.assertEqual(rows["FX0006"]["availability"],"unknown")

    def test_newer_committed_capture_does_not_change_past(self):
        self.commit(self.first())
        before=self.view(as_of="2026-01-05T12:00:00Z")
        self.commit(self.second())
        self.assertEqual(before,self.view(as_of="2026-01-05T12:00:00Z"))

    def test_crash_after_object_never_refreshes_age_or_history(self):
        self.commit(self.first())
        before=self.view()
        past=self.view(as_of="2026-01-05T12:00:00Z")
        self.crash(self.second(),"after_object_commit")
        self.assertEqual(before,self.view())
        self.assertEqual(past,self.view(as_of="2026-01-05T12:00:00Z"))
        self.assertEqual(self.rows(self.view())["FX0005"]["availability"],"unknown")
        q=restart.audit(*self.conns,pin=self.pin,expected_head=self.head)
        self.assertEqual(q["quarantined_keys"],(PREFIX+"FXRUN0002.json",))

    def test_crash_before_anchor_commit_first_capture_not_visible(self):
        before=self.view()
        self.crash(self.first(),"before_anchor_commit")
        self.assertEqual(before,self.view())
        self.assertIsNone(self.view()["last_retained_partial"])

    def test_lost_anchor_response_requires_independent_successor(self):
        raw=self.first()
        self.crash(raw,"after_anchor_commit")
        with self.assertRaises(Hold):
            self.view()
        self.head=checkpoint(self.pin,(Receipt(PREFIX+"FXRUN0001.json","FXV0001",
                                              len(raw),digest(raw)),))
        self.assertEqual(self.view()["last_retained_partial"]["observed_at"],
                         "2026-01-03T12:00:00Z")

    def test_corrupt_quarantine_payload_same_shape_never_leaks(self):
        self.commit(self.first())
        before=self.view()
        raw=self.second()
        def interrupt(stage):
            if stage=="after_object_commit":
                raise RuntimeError("interrupt")
        with patch.object(restart,"_stage",side_effect=interrupt):
            with self.assertRaises(RuntimeError):
                self.commit(raw)
        w=self.conns[0]
        w.execute("UPDATE packets SET raw=? WHERE ordinal=2",(b"x"+raw[1:],))
        w.commit()
        self.assertEqual(before,self.view())

    def test_malformed_quarantine_shape_holds_instead_of_guessing(self):
        self.commit(self.first())
        self.crash(self.second(),"after_object_commit")
        w=self.conns[0]
        w.execute("UPDATE packets SET raw=? WHERE ordinal=2",(b"{}",))
        w.commit()
        with self.assertRaises(ValueError):
            self.view()

    def test_corrupt_future_committed_packet_blocks_past(self):
        self.commit(self.first())
        self.commit(self.second())
        w=self.conns[0]
        raw=self.second()
        w.execute("UPDATE packets SET raw=? WHERE ordinal=2",(b"x"+raw[1:],))
        w.commit()
        with self.assertRaises(ValueError):
            self.view(as_of="2026-01-04T12:00:00Z")

    def test_missing_committed_packet_blocks_past(self):
        self.commit(self.first())
        self.commit(self.second())
        w=self.conns[0]
        w.execute("DELETE FROM packets WHERE ordinal=2")
        w.commit()
        with self.assertRaises(ValueError):
            self.view(as_of="2026-01-04T12:00:00Z")

    def test_stale_head_and_wrong_baseline_rejected(self):
        old=self.head
        self.commit(self.first())
        with self.assertRaises(Hold):
            self.view(expected_head=old)
        with self.assertRaises(ValueError):
            self.view(baseline={**self.baseline,"ids":["FX0001"]})

    def test_anchor_rollback_with_current_external_head_blocks(self):
        old=self.anchor.read_bytes()
        self.commit(self.first())
        self.close()
        self.anchor.write_bytes(old)
        self.open()
        with self.assertRaises(Hold):
            self.view()

    def test_no_baseline_first_partial(self):
        self.close()
        self.objects.unlink()
        self.anchor.unlink()
        self.baseline=None
        self.pin=baseline_pin(None)
        self.open()
        self.head=restart.initialize(*self.conns,self.pin)
        self.commit(self.first())
        v=self.view()
        self.assertIsNone(v["last_complete_fixture"])
        self.assertIsNone(self.rows(v)["FX0001"]["listed_at_complete_fixture"])
        self.assertEqual(self.rows(v)["FX0002"]["availability"],"unknown")

    def test_replay_does_not_increment_capture_count(self):
        raw=self.first()
        self.commit(raw)
        before=self.view()
        self.commit(raw)
        self.assertEqual(before,self.view())
        self.assertEqual(self.rows(self.view())["FX0001"]["positive_capture_count"],1)

    def test_same_payload_reobserved_updates_capture_age(self):
        self.commit(self.first())
        self.commit(self.packet(2,"2026-01-09T12:00:00Z",["FX0001","FX0003"],
                               [{"id":"FX0001","value":"fixture-a"}]))
        row=self.rows(self.view())["FX0001"]
        self.assertEqual(row["positive_capture_count"],2)
        self.assertEqual(row["distinct_observed_payload_count"],1)
        self.assertEqual(row["evidence_age_seconds"],86400)

    def test_projection_never_returns_custody_or_quarantine_metadata(self):
        self.commit(self.first())
        self.crash(self.second(),"after_object_commit")
        v=self.view()
        for unexpected in ("head","entries","packets","quarantined_keys","receipt","version"):
            self.assertNotIn(unexpected,v)
        self.assertNotIn("FXRUN0002",str(v))
        self.assertNotIn("fixture-c",str(v))

    def test_invalid_queries_rejected_before_audit(self):
        for kw in (dict(scope="real"),dict(product="real"),dict(rights="customer"),
                   dict(layer="real"),dict(as_of="2026-02-31T00:00:00Z"),
                   dict(recent_window_hours=True),dict(requested_ids=["FX0001","FX0001"])):
            with self.subTest(kw=kw),patch("national_partial_freshness_fixture.audit_committed") as audit:
                with self.assertRaises(ValueError):
                    self.view(**kw)
                audit.assert_not_called()

    def test_byte_read_only_committed_and_quarantine(self):
        self.commit(self.first())
        self.crash(self.second(),"after_object_commit")
        before=(self.objects.read_bytes(),self.anchor.read_bytes())
        self.view()
        self.view(as_of="2026-01-04T12:00:00Z")
        self.assertEqual(before,(self.objects.read_bytes(),self.anchor.read_bytes()))
        self.assertTrue(all(not c.in_transaction for c in self.conns))
