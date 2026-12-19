"""Network-free actual Azure SDK pipeline rehearsal on synthetic bytes.

The transport terminates every request locally. It deliberately does not emulate
Azure authentication, leases, immutability, replication, or all REST behavior.
"""
from __future__ import annotations

import io
import json
import unittest
from importlib.metadata import version
from urllib.parse import unquote, urlsplit
from unittest.mock import patch

import requests
from azure.core.exceptions import HttpResponseError, ServiceResponseError
from azure.core.pipeline.transport import HttpTransport, RequestsTransportResponse
from azure.storage.blob import ContainerClient

from scripts.lantmateriet_pinned_activation import (
    ActivationConflict, ActivationOutcomeUnknown, ActivationRejected, Predecessor,
    activate_pinned,
)
from scripts.lantmateriet_pinned_sdk_candidate import SdkTransportCandidate
from tests.test_lantmateriet_pinned_activation import FakeTransport, digest, seed

HOST = "skogssikt-fixture.invalid"
CONTAINER = "synthetic-only"
CODE = "9768"
POINTER = f"municipalities/{CODE}/active.json"
PACKAGE = f"deliveries/v1/packages/{CODE}.zip"
MANIFEST = "deliveries/v1/manifest.json"
STAMP = "Sat, 19 Dec 2026 12:00:00 GMT"


class BrokenBody(io.BytesIO):
    def read(self, *args, **kwargs):
        raise requests.exceptions.ChunkedEncodingError("IncompleteRead synthetic body")


class FixtureResponse(RequestsTransportResponse):
    """Supply the generated SDK's REST read() on the legacy response fake.

    Only used to consume synthetic error bodies; successful streamed GETs
    still exercise RequestsTransportResponse.stream_download.
    """

    def read(self):
        raw = self.body()
        self.internal_response.close()
        return raw


class Wire(HttpTransport):
    """Terminate the real SDK's HTTP pipeline; record all requests, not kwargs."""

    def __init__(self):
        self.items = {}
        self.calls = []
        self.sleeps = []
        self.revision = 0
        self.fault = None
        self.break_get = None
        self.before_get = None

    def open(self):
        pass

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def sleep(self, duration):
        self.sleeps.append(duration)

    def put(self, name, raw):
        self.revision += 1
        self.items[name] = (raw, f'"wire-{self.revision}"')
        return self.items[name][1]

    def response(self, request, status, *, raw=b"", headers=None, broken=False):
        result = requests.Response()
        result.status_code = status
        result.reason = str(status)
        result.url = request.url
        result.headers.update({"Date": STAMP, "x-ms-request-id": "synthetic-http",
                               "x-ms-version": "2023-11-03",
                               "Content-Length": str(len(raw))})
        result.headers.update(headers or {})
        result.raw = BrokenBody(raw) if broken else io.BytesIO(raw)
        return FixtureResponse(request, result, block_size=4096)

    def error(self, request, status, code):
        raw = (f'<?xml version="1.0" encoding="utf-8"?><Error><Code>{code}</Code>'
               '<Message>synthetic</Message></Error>').encode()
        # HEAD does not provide an XML body, only the error-code header.
        return self.response(request, status, raw=b"" if request.method == "HEAD" else raw,
                             headers={"x-ms-error-code": code, "Content-Type": "application/xml"})

    @property
    def writes(self):
        return [call for call in self.calls if call[0] == "PUT"]

    def send(self, request, **kwargs):
        url = urlsplit(request.url)
        headers = {str(k).lower(): str(v) for k, v in request.headers.items()}
        method = request.method
        name = unquote(url.path).removeprefix(f"/{CONTAINER}/")
        self.calls.append((method, name, headers, url.hostname, url.query))
        if (len(self.calls) > 40 or url.scheme != "https" or url.netloc != HOST
                or not url.path.startswith(f"/{CONTAINER}/") or url.query
                or method not in ("HEAD", "GET", "PUT")):
            raise AssertionError("unexpected wire request; network remains disabled")
        if "authorization" in headers or "x-ms-copy-source" in headers:
            raise AssertionError("unexpected credentials or copy")
        current = self.items.get(name)
        if method == "HEAD":
            if current is None:
                return self.error(request, 404, "BlobNotFound")
            raw, etag = current
            return self.response(request, 200, headers={
                "Content-Length": str(len(raw)), "ETag": etag,
                "Last-Modified": STAMP, "x-ms-blob-type": "BlockBlob",
                "Content-Type": "application/octet-stream"})
        if method == "GET":
            if self.before_get:
                self.before_get(name)
                current = self.items.get(name)
            if current is None:
                return self.error(request, 404, "BlobNotFound")
            raw, etag = current
            if headers.get("if-match") != etag:
                return self.error(request, 412, "ConditionNotMet")
            if headers.get("x-ms-range", headers.get("range")) != f"bytes=0-{len(raw)-1}":
                raise AssertionError("unexpected range")
            return self.response(request, 206, raw=raw, broken=(name == self.break_get),
                                 headers={"ETag": etag, "Last-Modified": STAMP,
                                          "Content-Range": f"bytes 0-{len(raw)-1}/{len(raw)}",
                                          "x-ms-blob-type": "BlockBlob",
                                          "Content-Type": "application/octet-stream"})
        if name != POINTER:
            raise AssertionError("write outside pointer")
        body = request.body
        raw = body.read() if hasattr(body, "read") else bytes(body)
        if (not raw or int(headers.get("content-length", "-1")) != len(raw)
                or headers.get("x-ms-blob-type") != "BlockBlob"):
            raise AssertionError("unexpected PUT body or type")
        if self.fault == "redirect":
            return self.response(request, 307, headers={"Location": "https://redirect.invalid/never"})
        if self.fault == "503":
            return self.error(request, 503, "ServerBusy")
        if self.fault == "unrelated_409":
            return self.error(request, 409, "LeaseAlreadyPresent")
        if self.fault == "race":
            self.put(name, b"winner")
            current = self.items[name]
        if headers.get("if-none-match") == "*" and "if-match" not in headers:
            if current is not None:
                return self.error(request, 409, "BlobAlreadyExists")
        elif headers.get("if-match") and "if-none-match" not in headers:
            if current is None or headers["if-match"] != current[1]:
                return self.error(request, 412, "ConditionNotMet")
        else:
            raise AssertionError("unconditional or ambiguous PUT")
        etag = self.put(name, raw)
        if self.fault == "lost_ack":
            raise ServiceResponseError("synthetic response lost after commit")
        return self.response(request, 201, headers={"ETag": etag, "Last-Modified": STAMP})


def fixture(wire, delivery="v1", predecessor=None):
    f = FakeTransport()
    pins = seed(f, delivery, predecessor)
    for name, snapshot in f.store.items():
        wire.put(name, snapshot.raw)
    return pins


class RealSdkWireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        print(f"offline wire SDK versions: azure-core={version('azure-core')} "
              f"azure-storage-blob={version('azure-storage-blob')}")

    def setUp(self):
        # Defense in depth: no live transport, DNS, socket connect or requests send.
        for target in ("socket.getaddrinfo", "socket.socket.connect", "socket.socket.connect_ex",
                       "requests.sessions.Session.send"):
            guard = patch(target, side_effect=AssertionError("real network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.wire = Wire()
        self.pins = fixture(self.wire)
        self.client = ContainerClient(f"https://{HOST}", CONTAINER,
                                      credential=None, transport=self.wire)
        self.addCleanup(self.client.close)
        self.adapter = SdkTransportCandidate(self.client)

    def activate(self, pins=None):
        return activate_pinned(self.adapter, pins or self.pins)

    def previous(self):
        raw, etag = self.wire.items[POINTER]
        return Predecessor(json.loads(raw)["delivery_id"], digest(raw), etag)

    def test_create_update_exact_wire_conditions(self):
        first = self.activate()
        self.assertEqual(self.wire.writes[0][2]["if-none-match"], "*")
        self.assertNotIn("if-match", self.wire.writes[0][2])
        old = self.previous()
        pins = fixture(self.wire, "v2", old)
        second = self.activate(pins)
        self.assertEqual(self.wire.writes[1][2]["if-match"], old.etag)
        self.assertNotIn("if-none-match", self.wire.writes[1][2])
        self.assertEqual(second["committed_etag"], self.wire.items[POINTER][1])
        self.assertNotEqual(first["committed_etag"], second["committed_etag"])
        self.assertEqual(len(self.wire.writes), 2)
        self.assertEqual({call[3] for call in self.wire.calls}, {HOST})
        # At minimum, the package and manifest both underwent conditional GET.
        for name in (PACKAGE, MANIFEST):
            get = [c for c in self.wire.calls if c[:2] == ("GET", name)]
            self.assertEqual(len(get), 1)
            self.assertEqual(get[0][2]["if-match"], self.wire.items[name][1])

    def test_create_conflict_exactly_one_put(self):
        self.wire.fault = "race"
        with self.assertRaises(ActivationConflict):
            self.activate()
        self.assertEqual(len(self.wire.writes), 1)
        self.assertEqual(self.wire.items[POINTER][0], b"winner")

    def test_update_conflict_exactly_one_additional_put(self):
        self.activate()
        pins = fixture(self.wire, "v2", self.previous())
        self.wire.fault = "race"
        with self.assertRaises(ActivationConflict):
            self.activate(pins)
        self.assertEqual(len(self.wire.writes), 2)
        self.assertEqual(self.wire.items[POINTER][0], b"winner")

    def test_503_response_never_retries_put(self):
        self.wire.fault = "503"
        with self.assertRaises(ActivationOutcomeUnknown):
            self.activate()
        self.assertEqual(len(self.wire.writes), 1)
        self.assertNotIn(POINTER, self.wire.items)
        self.assertEqual(self.wire.sleeps, [])

    def test_unrelated_409_is_unknown_not_conflict(self):
        self.wire.fault = "unrelated_409"
        with self.assertRaises(ActivationOutcomeUnknown):
            self.activate()
        self.assertEqual(len(self.wire.writes), 1)

    def test_lost_ack_never_retries_put(self):
        self.wire.fault = "lost_ack"
        with self.assertRaises(ActivationOutcomeUnknown):
            self.activate()
        self.assertEqual(len(self.wire.writes), 1)
        self.assertIn(POINTER, self.wire.items)
        self.assertEqual(self.wire.sleeps, [])

    def test_redirect_never_sends_second_request(self):
        self.wire.fault = "redirect"
        with self.assertRaises(ActivationOutcomeUnknown):
            self.activate()
        self.assertEqual(len(self.wire.writes), 1)
        self.assertEqual({call[3] for call in self.wire.calls}, {HOST})

    def test_revision_changed_before_get_prevents_activation(self):
        old_etag = self.wire.items[MANIFEST][1]
        self.wire.before_get = lambda name: self.wire.put(name, self.wire.items[name][0])
        with self.assertRaises(HttpResponseError) as raised:
            self.activate()
        self.assertEqual(raised.exception.status_code, 412)
        gets = [c for c in self.wire.calls if c[:2] == ("GET", MANIFEST)]
        self.assertEqual(len(gets), 1)
        self.assertEqual(gets[0][2]["if-match"], old_etag)
        self.assertNotEqual(self.wire.items[MANIFEST][1], old_etag)
        self.assertEqual(self.wire.writes, [])

    def test_cap_oversize_stops_before_get(self):
        with self.assertRaises(ActivationRejected):
            self.adapter.read_snapshot(MANIFEST, 1)
        self.assertEqual([c[0] for c in self.wire.calls], ["HEAD"])

    def test_stream_read_error_documents_sdk_internal_get_retries(self):
        # Azure StorageStreamDownloader has its own retry loop independent
        # of retry_total=0. Observe the actual HTTP calls without waiting.
        self.wire.break_get = MANIFEST
        with patch("azure.storage.blob._download.time.sleep"):
            with self.assertRaises(HttpResponseError):
                self.activate()
        gets = [c for c in self.wire.calls if c[:2] == ("GET", MANIFEST)]
        # 12.31.1 permits three total attempts when body streaming fails.
        # Fail if the behavior changes rather than silently broaden assumptions.
        self.assertEqual(len(gets), 3)
        self.assertEqual({c[2]["if-match"] for c in gets}, {self.wire.items[MANIFEST][1]})
        self.assertEqual({c[3] for c in gets}, {HOST})
        self.assertEqual(self.wire.writes, [])


if __name__ == "__main__":
    unittest.main()
