"""Real TCP/TLS only on loopback; ephemeral OpenSSL fixture trust, no authority."""
import json
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from dataclasses import replace

from scripts import rewetting_bounded_transport as policy
from scripts import rewetting_https_loopback as exchange
from scripts import rewetting_publication_contract as contract


def wire(body=b'{"ok":true}', headers=None, status=b"200 OK"):
    if headers is None:
        headers = b"Content-Type: application/json\r\nContent-Length: " + str(len(body)).encode() + b"\r\n"
    return b"HTTP/1.1 " + status + b"\r\n" + headers + b"\r\n" + body


class Fixture:
    def __init__(self, cert, key, response, *, stall=False, trickle=False, stall_body=False):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.bind(("127.0.0.1", 0))
        self.socket.listen(1)
        self.socket.settimeout(4)
        self.port = self.socket.getsockname()[1]
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(cert, key)
        self.response = response
        self.stall, self.trickle, self.stall_body = stall, trickle, stall_body
        self.stop = threading.Event()
        self.accepted = threading.Event()
        self.request = b""
        self.thread = threading.Thread(target=self.serve, daemon=True)

    def serve(self):
        try:
            raw, _ = self.socket.accept()
            with raw:
                self.accepted.set()
                if self.stall:
                    self.stop.wait(4)
                    return
                raw.settimeout(3)
                with self.context.wrap_socket(raw, server_side=True) as tls:
                    buf = b""
                    while b"\r\n\r\n" not in buf:
                        part = tls.recv(4096)
                        if not part:
                            return
                        buf += part
                    head, body = buf.split(b"\r\n\r\n", 1)
                    length = 0
                    for line in head.split(b"\r\n"):
                        if line.lower().startswith(b"content-length:"):
                            length = int(line.split(b":", 1)[1])
                    while len(body) < length:
                        part = tls.recv(4096)
                        if not part:
                            return
                        body += part
                    self.request = head + b"\r\n\r\n" + body
                    if self.stall_body:
                        tls.sendall(self.response.split(b"\r\n\r\n", 1)[0] + b"\r\n\r\n{")
                        self.stop.wait(4)
                    elif self.trickle:
                        for byte in self.response:
                            if self.stop.is_set():
                                break
                            tls.sendall(bytes([byte]))
                            if self.stop.wait(0.06):
                                break
                    else:
                        tls.sendall(self.response)
        except (OSError, ssl.SSLError):
            pass

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.socket.close()
        self.thread.join(5)


class LoopbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.good = cls.certificate("good", exchange.HOST)
        cls.wrong = cls.certificate("wrong", "wrong.example.invalid")

    @classmethod
    def certificate(cls, prefix, host):
        root = Path(cls.temp.name)
        cert, key = root / (prefix + ".pem"), root / (prefix + ".key")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-keyout", str(key), "-out", str(cert), "-days", "1",
                        "-subj", "/CN=" + host, "-addext", "subjectAltName=DNS:" + host,
                        "-addext", "basicConstraints=critical,CA:TRUE"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=15)
        return cert, key

    def run_wire(self, response, *, limits=policy.Limits(), cert=None, trust=None,
                 url=contract.LAYER_URL, params=None):
        with Fixture(*(cert or self.good), response) as fixture:
            backend = exchange.LoopbackExchange(fixture.port, trust or self.good[0])
            bounded = policy.BoundedTransport(backend, limits=limits)
            result = bounded(url, params or {"f": "pjson"})
            return result, fixture.request, backend, bounded

    def test_real_tls_hostname_and_exact_get(self):
        value, raw, backend, bounded = self.run_wire(wire())
        self.assertEqual(value, {"ok": True})
        self.assertIn(b"GET /arcgis/", raw)
        self.assertIn(("Host: " + exchange.HOST).encode(), raw)
        self.assertEqual(bounded.attempts, 1)
        self.assertEqual(backend.last_returncode, 0)

    def test_exact_form_post(self):
        _, raw, _, _ = self.run_wire(wire(), url=contract.QUERY_URL,
                    params={**policy.FEATURE_PARAMS, "objectIds": "1,2"})
        self.assertIn(b"POST /arcgis/", raw)
        self.assertIn(b"objectIds=1%2C2", raw)

    def test_untrusted_certificate_and_wrong_hostname(self):
        for case, (cert, trust) in zip(('untrusted_certificate', 'wrong_hostname'),
                    ((self.good, self.wrong[0]), (self.wrong, self.wrong[0])), strict=True):
            with self.subTest(case=case):
                with self.assertRaises(policy.TransportError):
                    self.run_wire(wire(), cert=cert, trust=trust)

    def test_header_budget_before_materialization(self):
        response = wire(headers=b"Content-Type: application/json\r\nX-Large: " + b"a"*500 + b"\r\nContent-Length: 11\r\n")
        with self.assertRaises(policy.TransportError):
            self.run_wire(response, limits=policy.Limits(header_bytes=128))

    def test_declared_body_and_remaining_observation_budget_before_read(self):
        for limits in (policy.Limits(metadata_bytes=4), policy.Limits(total_bytes=4)):
            with self.subTest(limits=limits), self.assertRaises(policy.TransportError):
                self.run_wire(wire(), limits=limits)

    def test_chunked_body_real_framing(self):
        response = wire(b'5\r\n{"ok"\r\n6\r\n:true}\r\n0\r\n\r\n',
                        b"Content-Type: application/json\r\nTransfer-Encoding: chunked\r\n")
        value, _, _, _ = self.run_wire(response)
        self.assertEqual(value, {"ok": True})

    def test_chunked_invalid_truncated_oversize_or_trailer(self):
        for body in (b"g\r\n", b"5\r\nx", b"10000\r\n",
                     b"1;x=y\r\na\r\n0\r\n\r\n", b"1\r\na\r\n0\r\nX: y\r\n\r\n"):
            with self.subTest(body=body), self.assertRaises(policy.TransportError):
                self.run_wire(wire(body, b"Content-Type: application/json\r\nTransfer-Encoding: chunked\r\n"),
                              limits=policy.Limits(metadata_bytes=32))

    def test_ambiguous_framing_and_truncated_body(self):
        for headers in (b"Content-Type: application/json\r\nContent-Length: 100\r\n",
                        b"Content-Type: application/json\r\nContent-Length: 11\r\nTransfer-Encoding: chunked\r\n",
                        b"Content-Type: application/json\r\nContent-Length: 11\r\ncontent-length: 11\r\n",
                        b"Content-Type: application/json\r\nContent-Encoding: gzip\r\nContent-Length: 11\r\n"):
            with self.subTest(headers=headers), self.assertRaises(policy.TransportError):
                self.run_wire(wire(headers=headers))

    def test_no_redirect_follow_or_retry(self):
        with Fixture(*self.good, wire(b"", b"Location: https://example.invalid/\r\nContent-Length: 0\r\n",
                                     b"302 Found")) as fixture:
            backend = exchange.LoopbackExchange(fixture.port, self.good[0])
            bounded = policy.BoundedTransport(backend, limits=policy.Limits(retries=1))
            with self.assertRaises(policy.TransportError):
                bounded(contract.LAYER_URL, {"f": "pjson"})
            self.assertEqual((bounded.attempts, bounded.retries), (1, 0))

    def test_parent_kills_reaps_stalled_tls_worker(self):
        with Fixture(*self.good, b"", stall=True) as fixture:
            backend = exchange.LoopbackExchange(fixture.port, self.good[0])
            bounded = policy.BoundedTransport(backend, limits=policy.Limits(idle_seconds=1.2))
            start = time.monotonic()
            with self.assertRaises(policy.TransportError):
                bounded(contract.LAYER_URL, {"f": "pjson"})
            self.assertLess(time.monotonic() - start, 3.5)
            self.assertTrue(fixture.accepted.is_set())
            self.assertTrue(backend.last_worker_killed)
            self.assertIsNotNone(backend.last_returncode)

    def test_trickle_header_cannot_extend_deadline(self):
        with Fixture(*self.good, wire(), trickle=True) as fixture:
            backend = exchange.LoopbackExchange(fixture.port, self.good[0])
            bounded = policy.BoundedTransport(backend, limits=policy.Limits(idle_seconds=1.2))
            start = time.monotonic()
            with self.assertRaises(policy.TransportError):
                bounded(contract.LAYER_URL, {"f": "pjson"})
            self.assertLess(time.monotonic() - start, 3.5)
            self.assertTrue(fixture.accepted.is_set())
            self.assertIsNotNone(backend.last_returncode)
            self.assertTrue(bounded.failed)

    def test_blocked_partial_body_cannot_extend_deadline(self):
        with Fixture(*self.good, wire(), stall_body=True) as fixture:
            backend = exchange.LoopbackExchange(fixture.port, self.good[0])
            bounded = policy.BoundedTransport(backend, limits=policy.Limits(idle_seconds=1.2))
            start = time.monotonic()
            with self.assertRaises(policy.TransportError):
                bounded(contract.LAYER_URL, {"f": "pjson"})
            self.assertLess(time.monotonic() - start, 3.5)
            self.assertTrue(fixture.request)
            self.assertTrue(backend.last_worker_killed)
            self.assertIsNotNone(backend.last_returncode)

    def test_real_tls_four_call_acquisition_and_local_cas(self):
        from scripts import rewetting_collection_candidate as candidate
        from scripts import rewetting_synthetic_publication as pub
        fields = [{"name": n, "type": "esriFieldTypeOID" if n == "OBJECTID" else "esriFieldTypeString"}
                  for n in sorted(candidate.legacy.REQUIRED_FIELDS)]
        layer = {"id": 0, "name": candidate.LAYER_NAME, "type": "Feature Layer",
                 "geometryType": "esriGeometryPolygon", "fields": fields}
        inventory = {"objectIdFieldName": "OBJECTID", "objectIds": [1]}
        batch = {"spatialReference": {"wkid": 3006}, "features": [
            {"attributes": {"OBJECTID": 1, "Uuid": "synthetic-1"}, "geometry": {"rings": []}}]}
        values = iter((layer, inventory, batch, inventory))
        methods = []

        def local_exchange(request, timeout):
            methods.append(request.method)
            with Fixture(*self.good, wire(json.dumps(next(values)).encode())) as fixture:
                return exchange.LoopbackExchange(fixture.port, self.good[0])(request, timeout)

        bounded = policy.BoundedTransport(local_exchange)
        with pub.SyntheticRepository() as repo:
            base = repo.head()
            staged, evidence = candidate.stage_mocked_observation(repo, bounded, observed_at="2026-12-17T10:00:00Z")
            self.assertEqual(repo.head(), base)
            repo.publish(staged)
            self.assertEqual(bounded.attempts, 4)
            self.assertEqual(evidence.request_count, 4)
            self.assertEqual(methods, ["GET", "GET", "POST", "GET"])

    def test_invalid_forged_request_rejected_before_start(self):
        req = policy.build_request(contract.LAYER_URL, {"f": "pjson"})
        with Fixture(*self.good, wire()) as fixture:
            backend = exchange.LoopbackExchange(fixture.port, self.good[0])
            with self.assertRaises(policy.TransportError):
                backend(replace(req, url="https://example.invalid", response_limit=100,
                                header_limit=100), 1)
            self.assertFalse(fixture.accepted.is_set())


if __name__ == "__main__":
    unittest.main()
