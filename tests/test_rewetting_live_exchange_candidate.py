"""No production traffic: resolver/socket mocks, local trust and process fixtures."""
import os
import tempfile
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time
import unittest
from dataclasses import replace
from unittest.mock import MagicMock, patch

from scripts import rewetting_bounded_transport as policy
from scripts import rewetting_live_exchange_candidate as live
from scripts import rewetting_https_loopback as wire
from scripts import rewetting_publication_contract as contract


def answer(ip, port=443):
    return (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, port))


def request():
    return replace(policy.build_request(contract.LAYER_URL, {"f": "pjson"}),
                   response_limit=1024, header_limit=1024)


class LiveCandidateTests(unittest.TestCase):
    def resolve(self, records):
        with patch.object(socket, "getaddrinfo", return_value=records) as dns:
            result = live._resolve(time.monotonic() + 2)
            dns.assert_called_once_with(wire.HOST, 443, socket.AF_INET, socket.SOCK_STREAM,
                                       socket.IPPROTO_TCP)
            return result

    def test_disabled_no_worker_no_dns(self):
        with patch.object(live, "_run_worker") as worker, patch.object(socket, "getaddrinfo") as dns:
            with self.assertRaises(policy.TransportError):
                live.LiveExchange()(request(), 1)
            worker.assert_not_called()
            self.assertEqual(live._worker(), 2)
            dns.assert_not_called()

    def test_cli_worker_disabled(self):
        result = subprocess.run([sys.executable, "-m", "scripts.rewetting_live_exchange_candidate",
                                 "--worker"], input=b"{}", capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout), (2, b""))

    def test_exact_resolution_and_first_address_no_fallback(self):
        self.assertEqual(self.resolve([answer("8.8.8.8"), answer("8.8.8.8"),
                                       answer("1.1.1.1")]), ("8.8.8.8", 443))

    def test_nonpublic_and_special_answers(self):
        for addr in ("0.1.2.3", "10.0.0.1", "100.64.0.1", "127.0.0.1",
                     "169.254.169.254", "172.16.0.1", "192.0.0.9", "192.168.1.1",
                     "192.0.2.1", "192.88.99.1", "198.18.0.1", "198.51.100.1",
                     "203.0.113.1", "224.0.0.1", "240.0.0.1", "255.255.255.255",
                     "::ffff:8.8.8.8", "8.008.8.8", "localhost"):
            with self.subTest(addr=addr), self.assertRaises(policy.TransportError):
                self.resolve([answer(addr)])

    def test_mixed_answers_fail_before_connect(self):
        with patch.object(socket, "getaddrinfo", return_value=[answer("8.8.8.8"),
                         answer("127.0.0.1")]), patch.object(socket, "socket") as sock:
            with self.assertRaises(policy.TransportError):
                live._exchange(request(), 1)
            sock.assert_not_called()

    def test_empty_oversized_and_invalid_results(self):
        for records in ([], [answer("8.8.8.8")]*33, [answer("8.8.8.8", 80)],
                        [(socket.AF_INET6, socket.SOCK_STREAM, socket.IPPROTO_TCP,
                          "", ("::1", 443, 0, 0))], [("bad",)], None):
            with self.subTest(records=records), self.assertRaises(policy.TransportError):
                self.resolve(records)

    def test_deadline_before_resolver(self):
        with patch.object(socket, "getaddrinfo") as dns:
            with self.assertRaises(policy.TransportError):
                live._resolve(time.monotonic() - 1)
            dns.assert_not_called()

    def test_deadline_after_resolver(self):
        with patch.object(live.time, "monotonic", side_effect=[0, 2]), \
             patch.object(socket, "getaddrinfo", return_value=[answer("8.8.8.8")]):
            with self.assertRaises(policy.TransportError):
                live._resolve(1)

    def test_process_cancels_blocking_resolver(self):
        # The real resolver policy runs in a child, with an intentionally stuck
        # DNS fixture; no real DNS requests. Track actual worker termination.
        original = subprocess.Popen
        spawned = []
        def spawn(*args, **kwargs):
            proc = original(*args, **kwargs)
            spawned.append(proc)
            return proc
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "resolver_started"
            code = ("import time,socket,pathlib,sys; from scripts import rewetting_live_exchange_candidate as l;"
                    "socket.getaddrinfo=lambda *a: (pathlib.Path(sys.argv[1]).touch(),time.sleep(60));"
                    "l._resolve(time.monotonic()+5)")
            with patch.object(live.subprocess, "Popen", side_effect=spawn):
                start = time.monotonic()
                with self.assertRaisesRegex(policy.TransportError, "worker deadline"):
                    live._run_worker([sys.executable, "-c", code, str(marker)], b"", 1.5)
                self.assertLess(time.monotonic()-start, 5)
            self.assertTrue(marker.exists(), "resolver fixture never entered")
        self.assertEqual(len(spawned), 1)
        self.assertIsNotNone(spawned[0].poll())

    def test_child_environment_drops_proxy_and_trust_overrides(self):
        with patch.dict(os.environ, {"HTTPS_PROXY":"invalid", "SSL_CERT_FILE":"invalid",
                                     "SSL_CERT_DIR":"invalid", "PYTHONPATH":"invalid"}):
            env = live._environment()
        for key in ("HTTPS_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR", "PYTHONPATH"):
            self.assertNotIn(key, env)

    def test_platform_context_no_custom_ca_and_required_trust(self):
        with patch.object(ssl, "create_default_context", wraps=ssl.create_default_context) as create:
            ctx = live._context()
        create.assert_called_once_with(purpose=ssl.Purpose.SERVER_AUTH)
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertGreaterEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_2)

    def test_insecure_context_rejected(self):
        ctx = MagicMock(check_hostname=False, verify_mode=ssl.CERT_NONE)
        with patch.object(ssl, "create_default_context", return_value=ctx):
            with self.assertRaises(policy.TransportError):
                live._context()

    def socket_fixture(self):
        raw, tls, context = MagicMock(), MagicMock(), MagicMock()
        raw.__enter__.return_value = raw
        tls.__enter__.return_value = tls
        context.wrap_socket.return_value = tls
        raw.getpeername.return_value = tls.getpeername.return_value = ("8.8.8.8", 443)
        tls.selected_alpn_protocol.return_value = "http/1.1"
        return raw, tls, context

    def test_numeric_socket_exact_host_and_no_reresolve(self):
        raw, tls, ctx = self.socket_fixture()
        with patch.object(socket, "getaddrinfo", return_value=[answer("8.8.8.8"),
                          answer("1.1.1.1")]) as dns, patch.object(socket, "socket", return_value=raw), \
             patch.object(live, "_context", return_value=ctx), \
             patch.object(wire, "_read_response", return_value=(200, [], b"{}")):
            self.assertEqual(live._exchange(request(), 1), (200, [], b"{}"))
        dns.assert_called_once()
        raw.connect.assert_called_once_with(("8.8.8.8", 443))
        ctx.wrap_socket.assert_called_once_with(raw, server_hostname=wire.HOST)
        self.assertIn(("Host: "+wire.HOST+"\r\n").encode(), tls.sendall.call_args.args[0])

    def test_peer_mismatch_no_tls(self):
        raw, tls, ctx = self.socket_fixture()
        raw.getpeername.return_value = ("1.1.1.1", 443)
        with patch.object(live, "_resolve", return_value=("8.8.8.8", 443)), \
             patch.object(socket, "socket", return_value=raw), patch.object(live, "_context", return_value=ctx):
            with self.assertRaises(policy.TransportError):
                live._exchange(request(), 1)
        ctx.wrap_socket.assert_not_called()
        tls.sendall.assert_not_called()

    def test_bad_tls_no_request_or_fallback(self):
        raw, tls, ctx = self.socket_fixture()
        ctx.wrap_socket.side_effect = ssl.SSLCertVerificationError("fixture")
        with patch.object(live, "_resolve", return_value=("8.8.8.8", 443)), \
             patch.object(socket, "socket", return_value=raw) as factory, patch.object(live, "_context", return_value=ctx):
            with self.assertRaises(ssl.SSLCertVerificationError):
                live._exchange(request(), 1)
        factory.assert_called_once()
        tls.sendall.assert_not_called()

    def test_alpn_and_tls_peer_mismatch_no_request(self):
        for peer, alpn in [(("1.1.1.1",443), "http/1.1"), (("8.8.8.8",443), "h2")]:
            raw, tls, ctx = self.socket_fixture()
            tls.getpeername.return_value = peer
            tls.selected_alpn_protocol.return_value = alpn
            with patch.object(live, "_resolve", return_value=("8.8.8.8",443)), \
                 patch.object(socket, "socket", return_value=raw), patch.object(live, "_context", return_value=ctx):
                with self.assertRaises(policy.TransportError):
                    live._exchange(request(), 1)
            tls.sendall.assert_not_called()

    def test_forged_destination_rejected_before_dns(self):
        with patch.object(socket, "getaddrinfo") as dns:
            with self.assertRaises(policy.TransportError):
                live._exchange(replace(request(), url="https://example.invalid/"), 1)
            dns.assert_not_called()


if __name__ == "__main__":
    unittest.main()
