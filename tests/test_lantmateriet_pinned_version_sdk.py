"""Stdlib versioned request/response guard contracts (no SDK required)."""
import io
import unittest
from dataclasses import replace
from urllib.parse import quote

from scripts.lantmateriet_pinned_activation import MAX_MANIFEST
from scripts.lantmateriet_pinned_read_budget import ReadBudgetExceeded
from scripts.lantmateriet_pinned_version_custody import Scope, VersionPin
from scripts.lantmateriet_pinned_version_sdk import VersionReadGate
from tests.test_lantmateriet_pinned_activation import digest

SCOPE = Scope("syntheticaccount","fixture-versions")
VERSION = "2026-12-19T12:00:00.0000001Z"
OTHER = "2026-12-19T12:00:00.0000002Z"
ETAG = '"revision-fixture"'
PACKAGE = "deliveries/v1/packages/9768.zip"
MANIFEST = "deliveries/v1/manifest.json"


def pin(raw=b"abcd",name=PACKAGE):
    return VersionPin(SCOPE,name,VERSION,ETAG,digest(raw),len(raw))


def url(p):
    return f"https://{p.scope.account}.blob.core.windows.net/{p.scope.container}/{p.name}?versionid={quote(p.version_id,safe='')}"


def headers(p, *, method="HEAD", start=0, length=None):
    if length is None:
        length = p.size
    result=[("ETag",p.etag),("x-ms-version-id",p.version_id),
            ("Content-Length",str(p.size if method=="HEAD" else length))]
    if method=="GET":
        result.append(("Content-Range",f"bytes {start}-{start+length-1}/{p.size}"))
    return result


class VersionGuardTests(unittest.TestCase):
    def make(self,p=None):
        g=VersionReadGate(p or pin())
        g.budget.start()
        return g

    def head(self,g):
        g.before_dispatch("HEAD",url(g.pin),[])
        g.accept_response(200,headers(g.pin),io.BytesIO(b""))
        g.budget.finish_phase()

    def test_exact_package_and_manifest_read(self):
        for name in (PACKAGE,MANIFEST):
            with self.subTest(name=name):
                g=self.make(pin(name=name))
                self.head(g)
                g.budget.expect_range(0,4)
                g.before_dispatch("GET",url(g.pin),[("If-Match",ETAG),("x-ms-range","bytes=0-3")])
                self.assertEqual(g.accept_response(206,headers(g.pin,method="GET"),io.BytesIO(b"abcd")),b"abcd")
                g.budget.finish_phase()
                self.assertEqual(g.budget.forwarded_requests,2)
                self.assertEqual(g.guard.observed_body_bytes,4)

    def test_wrong_version_missing_duplicate_and_fallback_query(self):
        p=pin()
        u=url(p)
        for bad in (u.split("?")[0],u.replace(quote(VERSION,safe=""),quote(OTHER,safe="")),
                    u+"&versionid="+VERSION,u+"&snapshot="+VERSION,u+"&sig=fixture",
                    u.replace("versionid=","snapshot="),u.replace("versionid=","versionid=%25"),
                    u.replace("https://","http://"),u.replace(SCOPE.account,"otheraccount"),
                    u.replace(SCOPE.container,"different-container"),u.replace("9768.zip","9769.zip"),
                    u+"#",u.replace(".net/",".net:443/")):
            with self.subTest(bad=bad):
                g=self.make(p)
                with self.assertRaises(ReadBudgetExceeded):
                    g.before_dispatch("HEAD",bad,[])
                self.assertEqual(g.budget.forwarded_requests,0)

    def test_bad_request_conditions_and_ranges_never_forward(self):
        for h in ([("If-Match",ETAG),("Range","bytes=0-3"),("x-ms-range","bytes=0-3")],
                  [("If-Match",'"other"'),("Range","bytes=0-3")],
                  [("If-Match",ETAG),("Range","bytes=0-4")],
                  [("If-Match",ETAG),("Range","bytes=0-3"),("if-match",ETAG)],
                  [("If-Match",ETAG),("Range","bytes=0-3"),("Authorization","synthetic")]):
            g=self.make()
            self.head(g)
            g.budget.expect_range(0,4)
            with self.subTest(headers=h),self.assertRaises(ReadBudgetExceeded):
                g.before_dispatch("GET",url(g.pin),h)
            self.assertEqual(g.budget.forwarded_requests,1)

    def test_missing_wrong_duplicate_version_response_before_body(self):
        for method in ("HEAD","GET"):
            for bad in ("missing","wrong","duplicate"):
                g=self.make()
                if method=="GET":
                    self.head(g)
                    g.budget.expect_range(0,4)
                g.before_dispatch(method,url(g.pin),[] if method=="HEAD" else
                                  [("If-Match",ETAG),("Range","bytes=0-3")])
                hs=headers(g.pin,method=method)
                if bad=="missing":
                    hs=[(k,v) for k,v in hs if k!="x-ms-version-id"]
                elif bad=="wrong":
                    hs=[(k,OTHER if k=="x-ms-version-id" else v) for k,v in hs]
                else:
                    hs.append(("X-MS-Version-ID",VERSION))
                raw=io.BytesIO(b"abcd" if method=="GET" else b"")
                with self.subTest(method=method,bad=bad),self.assertRaises(ReadBudgetExceeded):
                    g.accept_response(206 if method=="GET" else 200,hs,raw)
                self.assertTrue(raw.closed)
                self.assertEqual(g.guard.observed_body_bytes,0)

    def test_second_get_attempt_blocked_before_dispatch(self):
        g=self.make()
        self.head(g)
        g.budget.expect_range(0,4)
        hs=[("If-Match",ETAG),("Range","bytes=0-3")]
        g.before_dispatch("GET",url(g.pin),hs)
        g.accept_response(206,headers(g.pin,method="GET"),io.BytesIO(b"abcd"))
        with self.assertRaises(ReadBudgetExceeded):
            g.before_dispatch("GET",url(g.pin),hs)
        self.assertEqual(g.budget.forwarded_requests,2)
        self.assertEqual(g.budget.reserved_range_bytes,4)

    def test_manifest_bound_and_no_mutable_pointer(self):
        for p in (replace(pin(name=MANIFEST),size=MAX_MANIFEST+1),
                  pin(name="municipalities/9768/active.json"),
                  replace(pin(),version_id="latest")):
            with self.subTest(p=p),self.assertRaises((ValueError,ReadBudgetExceeded)):
                VersionReadGate(p)


if __name__=="__main__":
    unittest.main()
