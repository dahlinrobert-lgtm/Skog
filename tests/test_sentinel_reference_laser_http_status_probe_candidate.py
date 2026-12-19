import functools
import json
import ssl
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_http_status_probe_candidate as m
from scripts import sentinel_reference_laser_https_transport as transport


class Response:
    def __init__(self, status, close_error=False):
        self.status = status
        self.closed = False
        self.close_error = close_error

    def getheaders(self):
        raise AssertionError("no header access")

    def getheader(self, *args):
        raise AssertionError("no header access")

    def read(self, *args):
        raise AssertionError("no body access")

    @property
    def reason(self):
        raise AssertionError("no reason phrase")

    def close(self):
        self.closed = True
        if self.close_error:
            raise OSError("PRIVATE_FIXTURE")


class Connection:
    def __init__(self, status, fail=None):
        self.sock = self
        self.auto_open = True
        self.events = []
        self.response = Response(status, fail == "response_close")
        self.fail = fail
        self.closed = False

    def _stage(self, stage):
        self.events.append(stage)
        if self.fail == stage:
            raise OSError("PRIVATE_FIXTURE")
        if self.fail == "timeout_" + stage:
            raise TimeoutError("PRIVATE_FIXTURE")

    def connect(self):
        self._stage("connect")

    def settimeout(self, value):
        self.events.append(("timeout", value))

    def request(self, method, path, headers):
        self.events.append((method, path, headers))
        self._stage("request")

    def getresponse(self):
        self._stage("getresponse")
        return self.response

    def close(self):
        self.closed = True
        self._stage("close")


def fake_worker(index, deadline, *, numeric):
    return m._capture(index, deadline, connection_factory=lambda *a, **k: Connection(numeric))


class ProbeCandidateTests(unittest.TestCase):
    def assert_safe(self, result):
        self.assertEqual(result["status"], "blocked")
        for flag in m.FLAGS:
            self.assertIs(result[flag], False)
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))

    def capture(self, numeric, fail=None, index=0, deadline=None):
        conn = Connection(numeric, fail)
        calls = []
        def factory(host, port, **kwargs):
            calls.append((host, port, kwargs))
            return conn
        result = m._capture(index, time.monotonic() + 5 if deadline is None else deadline,
                            connection_factory=factory)
        self.assert_safe(result)
        return result, conn, calls

    def test_exact_first_root_tls_single_get(self):
        result, conn, calls = self.capture(403)
        self.assertEqual(result["diagnostic"]["http_status"], 403)
        self.assertEqual(result["reason"], "http_status")
        self.assertEqual(result["request_attempts_upper_bound"], 1)
        self.assertEqual(len(calls), 1)
        host, port, kwargs = calls[0]
        self.assertEqual((host, port), ("geodata.skogsstyrelsen.se", 443))
        self.assertTrue(kwargs["context"].check_hostname)
        self.assertEqual(kwargs["context"].verify_mode, ssl.CERT_REQUIRED)
        self.assertEqual(kwargs["context"].minimum_version, ssl.TLSVersion.TLSv1_2)
        requests = [x for x in conn.events if isinstance(x, tuple) and x[0] == "GET"]
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0][1], "/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json")
        self.assertNotIn("Authorization", requests[0][2])
        self.assertFalse(conn.auto_open)
        self.assertTrue(conn.closed and conn.response.closed)

    def test_200_only_status_no_body_or_schema(self):
        result, conn, _ = self.capture(200)
        self.assertEqual(result["reason"], "http_200_unvalidated")
        self.assertEqual(result["diagnostic"]["http_status"], 200)
        self.assertTrue(conn.closed and conn.response.closed)

    def test_non_200_no_retry_or_redirect(self):
        for numeric in (100, 201, 206, 301, 302, 307, 308, 401, 404, 429, 500, 503, 599):
            result, conn, calls = self.capture(numeric)
            self.assertEqual(result["diagnostic"]["http_status"], numeric)
            self.assertEqual(len(calls), 1)
            self.assertEqual(conn.events.count("getresponse"), 1)
            self.assertTrue(conn.closed and conn.response.closed)

    def test_invalid_status_is_not_coerced(self):
        for value in (None, True, 99, 600, "403", 403.0):
            result, conn, _ = self.capture(value)
            self.assertEqual(result["reason"], "invalid_http_status")
            self.assertIsNone(result["diagnostic"])
            self.assertTrue(conn.closed and conn.response.closed)

    def test_second_root_and_wrong_indices_never_dispatch(self):
        for index in (1, -1, True, "0"):
            result, _, calls = self.capture(200, index=index)
            self.assertEqual(result["reason"], "request_outside_plan")
            self.assertEqual(result["request_attempts_upper_bound"], 0)
            self.assertEqual(calls, [])

    def test_deadlines_never_dispatch(self):
        for deadline in (time.monotonic() - 1, time.monotonic() + 60,
                         float("nan"), float("inf"), 10**400, True):
            result, _, calls = self.capture(200, deadline=deadline)
            self.assertEqual(result["reason"], "deadline")
            self.assertEqual(calls, [])

    def test_transport_error_no_status_and_attempt_bound(self):
        for stage, attempts in (("connect", 0), ("request", 1), ("getresponse", 1),
                                ("timeout_getresponse", 1)):
            result, conn, _ = self.capture(200, fail=stage)
            self.assertIsNone(result["diagnostic"])
            self.assertEqual(result["request_attempts_upper_bound"], attempts)
            self.assertEqual(result["reason"], "deadline_or_io_timeout" if stage.startswith("timeout") else "transport_error")
            self.assertTrue(conn.closed)

    def test_cleanup_failure_discards_status(self):
        for stage in ("response_close", "close"):
            result, conn, _ = self.capture(200, fail=stage)
            self.assertEqual(result["reason"], "cleanup_unverified")
            self.assertIsNone(result["diagnostic"])
            self.assertTrue(conn.closed and conn.response.closed)

    def test_late_status_discarded(self):
        with patch.object(m, "_remaining", side_effect=[5, 5, 5, 5, m.Stop("deadline")]):
            result, conn, _ = self.capture(403)
        self.assertEqual(result["reason"], "deadline")
        self.assertIsNone(result["diagnostic"])
        self.assertTrue(conn.closed and conn.response.closed)

    def test_arbitrary_exception_text_not_exported(self):
        def factory(*args, **kwargs):
            raise m.Stop("PRIVATE_FIXTURE")
        result = m._capture(0, time.monotonic() + 5, connection_factory=factory)
        self.assert_safe(result)
        self.assertEqual(result["reason"], "transport_error")

    def test_spawned_fake_worker_only(self):
        result = transport._supervise(functools.partial(fake_worker, numeric=429), 0, 5)
        self.assert_safe(result)
        self.assertEqual(result["diagnostic"]["http_status"], 429)

    def test_cli_always_inert(self):
        for args in ([], ["--confirm-owner-one-shot-root-metadata-only", "PRIVATE_FIXTURE"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", m.__file__, *args],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["reason"], "activation_not_implemented")
            self.assertEqual(payload["network_requests"], 0)
            self.assertEqual(payload["request_attempts_upper_bound"], 0)
            self.assert_safe(payload)


if __name__ == "__main__":
    unittest.main()
