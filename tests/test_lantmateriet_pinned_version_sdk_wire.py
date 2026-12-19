"""Real Azure SDK with exact-version local HTTP fixture; no network."""
import io
import unittest
from importlib.metadata import version
from urllib.parse import urlsplit, parse_qsl
from unittest.mock import patch

from azure.storage.blob import ContainerClient

from scripts.lantmateriet_pinned_read_budget import MAX_CHUNK, ReadBudgetExceeded
from scripts.lantmateriet_pinned_version_sdk import VersionReadGate, verify_version_sdk
from tests.test_lantmateriet_pinned_version_sdk import (
    SCOPE, VERSION, OTHER, PACKAGE, MANIFEST, pin, headers,
)
from tests.test_lantmateriet_pinned_sdk_wire import Wire, STAMP


class VersionWire(Wire):
    """Actual request checked before reading synthetic historical bytes."""
    def __init__(self, gate, data):
        super().__init__()
        self.gate = gate
        self.versions = {VERSION:data, OTHER:b"x"*len(data)}
        self.attempted = []
        self.forwarded = []
        self.fault = None

    def send(self, request, **kwargs):
        self.attempted.append((request.method,request.url))
        pairs = [(str(k),str(v)) for k,v in request.headers.items()]
        self.gate.before_dispatch(request.method,request.url,pairs)
        h = {k.lower():v for k,v in pairs}
        actual = dict(parse_qsl(urlsplit(request.url).query))["versionid"]
        self.forwarded.append((request.method,actual,h.get("if-match"),
                               h.get("x-ms-range",h.get("range"))))
        p = self.gate.pin
        data = self.versions.get(actual)
        status = 200 if request.method=="HEAD" else 206
        if data is None or self.fault == "missing":
            status = 404
        elif self.fault == "conflict":
            status = 412
        elif self.fault == "redirect":
            status = 307
        elif self.fault == "busy":
            status = 503
        if status not in (200,206):
            # Reject non-success response envelope even if it supplies plausible
            # headers. This fixture never forwards an error body to the SDK.
            self.gate.accept_response(status,headers(p,method=request.method),io.BytesIO(b""))
            raise AssertionError("unreachable")
        if request.method=="HEAD":
            start,length,raw = 0,p.size,b""
        else:
            start,end = map(int,(h.get("x-ms-range",h.get("range"))).removeprefix("bytes=").split("-"))
            length=end-start+1
            raw=data[start:end+1]
        hs=headers(p,method=request.method,start=start,length=length)
        hs.extend([("Last-Modified",STAMP),("x-ms-blob-type","BlockBlob"),
                   ("Content-Type","application/octet-stream")])
        if self.fault in ("wrong-head","wrong-get") and self.fault.endswith(request.method.lower()):
            hs=[(k,OTHER if k=="x-ms-version-id" else v) for k,v in hs]
        if self.fault=="missing-version" and request.method=="GET":
            hs=[(k,v) for k,v in hs if k!="x-ms-version-id"]
        if self.fault=="duplicate-version" and request.method=="GET":
            hs.append(("X-MS-Version-ID",VERSION))
        accepted=self.gate.accept_response(status,hs,io.BytesIO(raw))
        # Optional injected post-guard stream fault exercises SDK's internal
        # retry loop; the second dispatch must be denied by the read budget.
        return self.response(request,status,raw=accepted,headers=dict(hs),
                             broken=(self.fault=="broken-sdk-body" and request.method=="GET"))


class ActualVersionWireTests(unittest.TestCase):
    def setUp(self):
        for target in ("socket.getaddrinfo","socket.socket.connect","socket.socket.connect_ex",
                       "requests.sessions.Session.send"):
            guard=patch(target,side_effect=AssertionError("real network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def create(self,data=b"abcd",name=PACKAGE):
        gate=VersionReadGate(pin(data,name))
        wire=VersionWire(gate,data)
        client=ContainerClient(f"https://{SCOPE.account}.blob.core.windows.net",SCOPE.container,
                               credential=None,transport=wire)
        self.addCleanup(client.close)
        return gate,wire,client

    def test_package_multiple_ranges_exact_version_and_etag(self):
        data=b"a"*MAX_CHUNK+b"b"*MAX_CHUNK+b"tail"
        g,w,c=self.create(data)
        receipt=verify_version_sdk(c,g)
        self.assertEqual(receipt.pin,g.pin)
        self.assertEqual(receipt.digest.bytes_verified,len(data))
        self.assertEqual(receipt.digest.forwarded_requests,4)
        self.assertEqual([x[1] for x in w.forwarded],[VERSION]*4)
        self.assertEqual([x[2] for x in w.forwarded[1:]],[g.pin.etag]*3)
        self.assertFalse(receipt.digest.live_readiness_verified)
        print(f"versioned offline SDK: azure-core={version('azure-core')} "
              f"azure-storage-blob={version('azure-storage-blob')} bytes={len(data)} calls={len(w.forwarded)}")

    def test_manifest_has_version_bound_head_and_get(self):
        g,w,c=self.create(b'{"synthetic":true}',MANIFEST)
        receipt=verify_version_sdk(c,g)
        self.assertEqual(receipt.pin.name,MANIFEST)
        self.assertEqual([x[:2] for x in w.forwarded],[("HEAD",VERSION),("GET",VERSION)])

    def test_missing_version_never_falls_back_to_other(self):
        g,w,c=self.create()
        del w.versions[VERSION]
        with self.assertRaises(ReadBudgetExceeded):
            verify_version_sdk(c,g)
        self.assertEqual(len(w.forwarded),1)
        self.assertEqual(w.forwarded[0][1],VERSION)

    def test_wrong_missing_or_duplicate_response_version_denied(self):
        for fault in ("wrong-head","wrong-get","missing-version","duplicate-version"):
            with self.subTest(fault=fault):
                g,w,c=self.create()
                w.fault=fault
                with self.assertRaises(ReadBudgetExceeded):
                    verify_version_sdk(c,g)
                self.assertEqual(len(w.forwarded),1 if fault=="wrong-head" else 2)
                self.assertEqual(g.guard.observed_body_bytes,0)

    def test_non_success_status_no_fallback_or_retry(self):
        for fault in ("missing","conflict","redirect","busy"):
            with self.subTest(fault=fault):
                g,w,c=self.create()
                w.fault=fault
                with self.assertRaises(ReadBudgetExceeded):
                    verify_version_sdk(c,g)
                self.assertEqual(len(w.forwarded),1)
                self.assertEqual(w.forwarded[0][1],VERSION)

    def test_post_guard_sdk_body_failure_blocks_internal_retry(self):
        g,w,c=self.create()
        w.fault="broken-sdk-body"
        with patch("azure.storage.blob._download.time.sleep"):
            with self.assertRaises(ReadBudgetExceeded):
                verify_version_sdk(c,g)
        self.assertEqual(len(w.forwarded),2)
        self.assertEqual(len(w.attempted),3)
        self.assertEqual(g.budget.reserved_range_bytes,g.pin.size)


if __name__=="__main__":
    unittest.main()
