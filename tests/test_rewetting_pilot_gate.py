"""Offline plan gate: no DNS/socket, source data, remote Git or publication."""
import hashlib
import json
import socket
import unittest
from dataclasses import replace
from unittest.mock import patch

from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_live_exchange_candidate as live
from scripts import rewetting_bounded_transport as policy
from test_rewetting_collection_candidate import metadata, inventory, batch, feature

REV = "a"*40
UNSET = object()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fixtures(ids=(1, 2), after=None):
    return tuple(map(gate.json_fixture, (metadata(), inventory(list(ids)),
             batch([feature(x, "synthetic-secret-"+str(x)) for x in ids]),
             inventory(list(ids) if after is None else after))))


def change(raw, **changes):
    obj = json.loads(raw)
    obj.update(changes)
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()


class PilotGateTests(unittest.TestCase):
    def setUp(self):
        self.plan = gate.canonical_plan(REV)
        for obj, name in ((socket, "getaddrinfo"), (socket, "socket"), (live, "_exchange"),
                          (live.LiveExchange, "__call__")):
            guard = patch.object(obj, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def run_plan(self, data=None, raw=None, sha=UNSET, revision=REV):
        raw = self.plan if raw is None else raw
        return gate.rehearse(raw, expected_revision=revision,
                             expected_sha256=digest(raw) if sha is UNSET else sha,
                             fixtures=fixtures() if data is None else data)

    def test_exact_plan_stable_and_bound(self):
        self.assertEqual(self.plan, gate.canonical_plan(REV))
        self.assertNotEqual(digest(self.plan), digest(gate.canonical_plan("b"*40)))
        plan = json.loads(self.plan)
        self.assertEqual(plan["max_attempts"], 4)
        self.assertEqual(plan["max_ids"], 500)
        self.assertEqual(plan["max_body_bytes"]["total"], 11*policy.MiB)
        self.assertFalse(plan["owner_approval_verified"])
        self.assertFalse(plan["runner_egress_verified"])
        self.assertFalse(plan["live_enabled"])

    def test_bad_revision_and_digest(self):
        for rev in ("0"*40, "a"*39, "A"*40, "main", None, True):
            with self.subTest(rev=rev), self.assertRaises(gate.PilotRejected):
                gate.canonical_plan(rev)
        for sha in ("0"*64, "invalid", None, True):
            with self.subTest(sha=sha), self.assertRaises(gate.PilotRejected):
                self.run_plan(sha=sha)
        with self.assertRaises(gate.PilotRejected):
            self.run_plan(revision="b"*40)

    def test_plan_cannot_widen_even_with_recomputed_hash(self):
        for change_fields in ({"max_attempts":5}, {"max_ids":501}, {"retries":1},
                              {"live_enabled":True}, {"publication_enabled":True},
                              {"owner_approval_verified":True}, {"runner_egress_verified":True},
                              {"query_url":"https://example.invalid"}, {"proxy":True},
                              {"ipv6":True}, {"max_request_seconds":6},
                              {"candidate_runner":"unreviewed"}, {"layer_id":False},
                              {"sequence":[]}, {"unknown":True}):
            with self.subTest(change=change_fields), self.assertRaises(gate.PilotRejected):
                self.run_plan(raw=change(self.plan, **change_fields))

    def test_noncanonical_and_duplicate_json_rejected(self):
        for raw in (self.plan+b"\n", b'{"revision":"'+REV.encode()+b'",'+self.plan[1:],
                    b" "*4097, b"", bytearray(self.plan)):
            with self.subTest(type=type(raw).__name__), self.assertRaises(gate.PilotRejected):
                self.run_plan(raw=raw)

    def test_four_fixture_calls_success_no_payload(self):
        report = self.run_plan()
        self.assertEqual(report["status"], "synthetic_success")
        self.assertEqual(report["attempts"], 4)
        self.assertEqual(report["fixture_attempt_kinds"], list(gate.KINDS))
        self.assertEqual(report["synthetic_record_count"], 2)
        self.assertEqual(report["retries"], 0)
        self.assertEqual(report["source_completeness"], "unknown")
        self.assertEqual(report["source_freshness"], "unknown")
        self.assertFalse(report["live_source_contact"])
        self.assertFalse(report["publication_performed"])
        self.assertNotIn("synthetic-secret", json.dumps(report))

    def test_500_boundary(self):
        result = self.run_plan(fixtures(tuple(range(1,501))))
        self.assertEqual((result["status"], result["attempts"], result["synthetic_record_count"]),
                         ("synthetic_success",4,500))

    def test_501_stops_before_feature_post(self):
        result = self.run_plan(fixtures(tuple(range(1,502))))
        self.assertEqual((result["status"], result["attempts"], result["reason"]),
                         ("failed",2,"inventory_outside_limit"))
        self.assertEqual(result["fixture_attempt_kinds"], ["metadata","inventory"])
        self.assertIsNone(result["synthetic_record_count"])

    def test_empty_invalid_duplicate_ids_fail_closed(self):
        for ids in ([], [1,1], [True], [0], ["1"]):
            data = list(fixtures())
            data[1] = gate.json_fixture(inventory(ids))
            result = self.run_plan(tuple(data))
            self.assertEqual((result["status"],result["attempts"]),("failed",2))
            self.assertIsNone(result["synthetic_record_count"])

    def test_drift_no_publication_no_count(self):
        result = self.run_plan(fixtures(after=[1,3]))
        self.assertEqual((result["status"],result["attempts"]),("failed",4))
        self.assertIsNone(result["synthetic_record_count"])
        self.assertFalse(result["publication_performed"])

    def test_feature_mismatch_or_wrong_crs_stops_before_after(self):
        for bad in (batch([feature(1,"secret")]),
                    {**batch([feature(1,"secret"),feature(2,"other")]),
                     "spatialReference":{"wkid":4326}}):
            data = list(fixtures())
            data[2] = gate.json_fixture(bad)
            result = self.run_plan(tuple(data))
            self.assertEqual((result["status"],result["attempts"]),("failed",3))
            self.assertIsNone(result["synthetic_record_count"])

    def test_http_failure_no_retry(self):
        for status in (301,429,500):
            data = list(fixtures())
            data[0] = replace(data[0],status=status)
            result = self.run_plan(tuple(data))
            self.assertEqual((result["status"],result["attempts"],result["retries"]),("failed",1,0))

    def test_oversized_body_rejected(self):
        data = list(fixtures())
        data[0] = gate.Fixture(200,(("Content-Type","application/json"),
                       ("Content-Length",str(policy.MiB+1))),b"x"*(policy.MiB+1))
        result = self.run_plan(tuple(data))
        self.assertEqual((result["status"],result["attempts"]),("failed",1))
        self.assertIsNone(result["synthetic_record_count"])

    def test_duplicate_json_and_arcgis_error_no_leak(self):
        for body in (b'{"id":0,"id":1}', b'{"error":{"message":"secret"}}'):
            data = list(fixtures())
            data[0] = gate.Fixture(200,(("Content-Type","application/json"),
                                       ("Content-Length",str(len(body)))),body)
            result = self.run_plan(tuple(data))
            self.assertEqual((result["status"],result["attempts"]),("failed",1))
            self.assertNotIn("secret",json.dumps(result))

    def test_reject_arbitrary_fixture_or_callback(self):
        for data in (fixtures()[:3], fixtures()+(fixtures()[0],), list(fixtures()),
                     lambda: fixtures(), (object(),)*4):
            with self.subTest(type=type(data).__name__), self.assertRaises(gate.PilotRejected):
                self.run_plan(data)

    def test_header_budget_and_truncated_body_fail_closed(self):
        for f in (gate.Fixture(200,(("Content-Type","application/json"),
                         ("Content-Length","2"),("X-Large","x"*(16*1024))),b"{}"),
                  gate.Fixture(200,(("Content-Type","application/json"),
                         ("Content-Length","100")),b"{}")):
            data = list(fixtures())
            data[0] = f
            result = self.run_plan(tuple(data))
            self.assertEqual((result["status"],result["attempts"]),("failed",1))

    def test_wrong_layer_stops_before_inventory(self):
        data = list(fixtures())
        data[0] = gate.json_fixture({**metadata(),"id":1})
        result = self.run_plan(tuple(data))
        self.assertEqual((result["status"],result["attempts"]),("failed",1))

    def test_no_live_activation_even_after_success(self):
        self.run_plan()
        self.assertFalse(live.LIVE_ENABLED)
        self.assertFalse(json.loads(self.plan)["publication_enabled"])


if __name__ == "__main__":
    unittest.main()
