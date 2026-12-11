from __future__ import annotations

import unittest
from unittest.mock import patch

import requests

from scripts.probe_skogsstyrelsen_network_reachability import (
    classify_exception,
    http_probe,
    system_dns_lookup,
)


class ExceptionClassificationTests(unittest.TestCase):
    def test_connect_timeout_is_distinct(self):
        self.assertEqual(
            classify_exception(requests.exceptions.ConnectTimeout("timed out")),
            "connect_timeout",
        )

    def test_read_timeout_is_distinct(self):
        self.assertEqual(
            classify_exception(requests.exceptions.ReadTimeout("timed out")),
            "read_timeout",
        )

    def test_tls_error_is_distinct(self):
        self.assertEqual(
            classify_exception(requests.exceptions.SSLError("bad certificate")),
            "tls_certificate_or_handshake_error",
        )

    def test_dns_resolution_error_is_distinct(self):
        exc = requests.exceptions.ConnectionError("Temporary failure in name resolution")
        self.assertEqual(classify_exception(exc), "dns_resolution_error")

    def test_connection_refused_is_distinct(self):
        exc = requests.exceptions.ConnectionError("Connection refused")
        self.assertEqual(classify_exception(exc), "connection_refused")


class SanitizedHttpProbeTests(unittest.TestCase):
    def test_http_failure_does_not_expose_exception_text(self):
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.requests.get",
            side_effect=requests.exceptions.ConnectTimeout("private raw detail"),
        ):
            result = http_probe("https://example.invalid")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_category"], "connect_timeout")
        self.assertNotIn("private raw detail", str(result))

    def test_dns_failure_does_not_expose_exception_text(self):
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.socket.getaddrinfo",
            side_effect=OSError("Temporary failure in name resolution"),
        ):
            result = system_dns_lookup()
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_category"], "dns_resolution_error")
        self.assertNotIn("Temporary failure", str(result))

    def test_unknown_os_error_does_not_expose_exception_text(self):
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.socket.getaddrinfo",
            side_effect=OSError("private resolver detail"),
        ):
            result = system_dns_lookup()
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_category"], "unexpected_error")
        self.assertNotIn("private resolver detail", str(result))


if __name__ == "__main__":
    unittest.main()
