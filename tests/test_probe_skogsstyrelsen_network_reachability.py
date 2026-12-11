from __future__ import annotations

import io
import unittest
from unittest.mock import Mock, patch

import requests
import ssl

from scripts.probe_skogsstyrelsen_network_reachability import (
    classify_exception,
    http_probe,
    transport_probe,
    public_egress_lookup,
    public_egress_probe,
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


class TransportProbeTests(unittest.TestCase):
    def test_tcp_timeout_is_reported_separately_from_tls(self):
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.socket.create_connection",
            side_effect=TimeoutError("tcp timed out"),
        ):
            result = transport_probe(["192.0.2.10"])
        self.assertEqual(result["tcp_status"], "failed")
        self.assertEqual(result["tls_status"], "failed")
        self.assertEqual(result["attempts"][0]["tcp_error_category"], "connect_or_handshake_timeout")
        self.assertEqual(result["attempts"][0]["tls_status"], "not_attempted")

    def test_tls_failure_is_reported_after_successful_tcp(self):
        raw = Mock()
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.socket.create_connection",
            return_value=raw,
        ), patch(
            "scripts.probe_skogsstyrelsen_network_reachability.ssl.create_default_context",
        ) as context_factory:
            context_factory.return_value.wrap_socket.side_effect = ssl.SSLError("handshake failed")
            result = transport_probe(["192.0.2.10"])
        self.assertEqual(result["tcp_status"], "success")
        self.assertEqual(result["tls_status"], "failed")
        self.assertEqual(result["attempts"][0]["tls_error_category"], "tls_certificate_or_handshake_error")
        raw.close.assert_called_once()


class PublicEgressProbeTests(unittest.TestCase):
    def test_ipify_response_is_reduced_to_validated_ip(self):
        response = Mock(ok=True, status_code=200)
        response.raw = io.BytesIO(b'{"ip":"203.0.113.10"}')
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.requests.get",
            return_value=response,
        ):
            result = public_egress_lookup("ipify", "https://example.invalid")
        self.assertEqual(result, {
            "status": "success",
            "ip_address": "203.0.113.10",
            "ip_version": 4,
        })

    def test_invalid_reflector_body_is_not_exposed(self):
        response = Mock(ok=True, status_code=200)
        response.raw = io.BytesIO(b"private response detail")
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.requests.get",
            return_value=response,
        ):
            result = public_egress_lookup("amazon_checkip", "https://example.invalid")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error_category"], "unexpected_error")
        self.assertNotIn("private response detail", str(result))

    def test_provider_mismatch_is_inconclusive(self):
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.public_egress_lookup",
            side_effect=[
                {"status": "success", "ip_address": "203.0.113.10", "ip_version": 4},
                {"status": "success", "ip_address": "203.0.113.11", "ip_version": 4},
            ],
        ):
            result = public_egress_probe()
        self.assertEqual(result["status"], "provider_mismatch")
        self.assertEqual(result["observed_ip_count"], 2)

    def test_one_provider_success_is_partial(self):
        with patch(
            "scripts.probe_skogsstyrelsen_network_reachability.public_egress_lookup",
            side_effect=[
                {"status": "success", "ip_address": "203.0.113.10", "ip_version": 4},
                {"status": "failed", "error_category": "connect_timeout"},
            ],
        ):
            result = public_egress_probe()
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["addresses"], ["203.0.113.10"])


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
