import json
import subprocess
import sys
import time
import unittest

from scripts import sentinel_reference_laser_http_status_rehearsal as m
from scripts import sentinel_reference_laser_http_status_contract as d


def direct(worker, index, seconds):
    return worker(index, time.monotonic() + seconds)


class RehearsalTests(unittest.TestCase):
    def assert_safe(self, result):
        self.assertEqual(result["network_requests"], 0)
        for flag in m.FLAGS:
            self.assertIs(result[flag], False)
        text = json.dumps(result)
        for private in ("PRIVATE_FIXTURE", "nonce", "Location", "credential"):
            self.assertNotIn(private, text)

    def test_spawn_two_200_schemas(self):
        result = m.rehearse()
        self.assertEqual(result["status"], "synthetic_transport_complete")
        self.assertEqual([x["service"] for x in result["services"]], ["tree_height", "scan_date"])
        self.assertEqual([x["http_status"] for x in result["diagnostics"]], [200, 200])
        self.assertEqual([x["reason"] for x in result["diagnostics"]], ["http_200_unvalidated"] * 2)
        self.assert_safe(result)

    def test_spawn_redirect_stops_first(self):
        result = m.rehearse(((302, "ok"), (200, "ok")))
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("http_status", 1))
        self.assertEqual(result["diagnostics"][0]["http_status"], 302)
        self.assertEqual(result["services"], [])
        self.assert_safe(result)

    def test_non_200_statuses_stop_before_second(self):
        for status in (100, 201, 206, 301, 307, 308, 401, 403, 404, 429, 500, 503, 599):
            with self.subTest(status=status):
                calls = []
                def supervisor(worker, index, seconds):
                    calls.append(index)
                    return direct(worker, index, seconds)
                result = m._compose(((status, "ok"), (200, "ok")), 5, supervisor)
                self.assertEqual((result["status"], result["reason"]), ("blocked", "http_status"))
                self.assertEqual(calls, [0])
                self.assertEqual(result["diagnostics"][0]["http_status"], status)
                self.assertEqual(result["services"], [])
                self.assert_safe(result)

    def test_second_non_200_preserves_first_only(self):
        result = m._compose(((200, "ok"), (429, "ok")), 5, direct)
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("http_status", 2))
        self.assertEqual([x["http_status"] for x in result["diagnostics"]], [200, 429])
        self.assertEqual([x["service"] for x in result["services"]], ["tree_height"])
        self.assert_safe(result)

    def test_200_with_failed_schema_stops(self):
        for mode, reason in (("short_body", "body_length"), ("arcgis_error", "arcgis_error")):
            result = m._compose(((200, mode), (200, "ok")), 5, direct)
            self.assertEqual((result["reason"], result["synthetic_workers_started"]), (reason, 1))
            self.assertEqual(result["diagnostics"][0]["reason"], "http_200_unvalidated")
            self.assertEqual(result["services"], [])
            self.assert_safe(result)

    def test_no_response_preserves_null(self):
        result = m._compose(((None, "ok"), (200, "ok")), 5, direct)
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("transport_error", 1))
        self.assertIsNone(result["diagnostics"][0]["http_status"])
        self.assertEqual(result["diagnostics"][0]["reason"], "http_status_unavailable")
        self.assert_safe(result)

    def test_mutated_or_inconsistent_receipts_fail_closed(self):
        plan = ((403, "ok"), (200, "ok"))
        for changes in ({"contract": "other"}, {"index": False}, {"nonce": "replay"},
                        {"diagnostic": d.classify_status(0, 404)},
                        {"diagnostic": d.classify_status(1, 403)},
                        {"diagnostic": {**d.classify_status(0, 403), "Location": "PRIVATE_FIXTURE"}},
                        {"diagnostic": {**d.classify_status(0, 403), "live_execution_authorized": True}},
                        {"receipt": {"status": "schema_observed"}},
                        {"extra": "PRIVATE_FIXTURE"}):
            with self.subTest(changes=changes):
                def bad(worker, index, seconds):
                    return {**direct(worker, index, seconds), **changes}
                result = m._compose(plan, 5, bad)
                self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("untrusted_receipt", 1))
                self.assertEqual(result["diagnostics"], [])
                self.assertEqual(result["services"], [])
                self.assert_safe(result)
        plan = ((200, "short_body"), (200, "ok"))
        def forged_schema(worker, index, seconds):
            from scripts import sentinel_reference_laser_https_transport as transport
            envelope = direct(worker, index, seconds)
            envelope["receipt"] = transport._result("schema_observed", service={
                "service": "tree_height", "status": "schema_observed", "band_count": 1,
                "signed_16_bit": True, "one_unit_pixel_size": True})
            return envelope
        result = m._compose(plan, 5, forged_schema)
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("untrusted_receipt", 1))
        self.assertEqual(result["services"], [])

    def test_cross_root_and_same_role_replay(self):
        old = []
        def replay(worker, index, seconds):
            if index == 0:
                old.append(direct(worker, index, seconds))
            return old[0]
        result = m._compose(m.DEFAULT, 5, replay)
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("untrusted_receipt", 2))
        self.assertEqual(len(result["services"]), 1)
        result = m._compose(m.DEFAULT, 5, lambda *args: old[0])
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("untrusted_receipt", 1))
        self.assert_safe(result)

    def test_invalid_plan_and_local_worker_failure(self):
        for plan in (None, [(200, "ok"), (200, "ok")], ((True, "ok"), (200, "ok")),
                     ((600, "ok"), (200, "ok")), ((302, "arcgis_error"), (200, "ok"))):
            def forbidden(*args):
                self.fail("must not dispatch")
            result = m._compose(plan, 5, forbidden)
            self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("outside_synthetic_plan", 0))
            self.assert_safe(result)
        from scripts import sentinel_reference_laser_https_transport as transport
        result = m._compose(m.DEFAULT, 5, lambda *args: transport._result("blocked", "deadline"))
        self.assertEqual((result["reason"], result["synthetic_workers_started"]), ("deadline", 1))
        self.assertEqual(result["diagnostics"], [])
        self.assert_safe(result)

    def test_cli_always_inert(self):
        for args in ([], ["--confirm-owner-one-shot-root-metadata-only", "PRIVATE_FIXTURE"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", m.__file__, *args],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["reason"], "offline_diagnostic_only")
            self.assertEqual(payload["synthetic_workers_started"], 0)
            self.assert_safe(payload)


if __name__ == "__main__":
    unittest.main()
