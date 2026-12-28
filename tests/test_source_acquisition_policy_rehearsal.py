"""One policy across invented GitHub/STAC/blob/ArcGIS-shaped profiles."""
from dataclasses import replace
import hashlib
import unittest

from scripts import source_acquisition_policy_rehearsal as m


def fixture(provider="github"):
    # These are hypothetical normalized mappings, not actual API schemas.
    media = {"github": "application/zip", "stac": "application/zip",
             "azure": "application/octet-stream", "arcgis": "application/json"}[provider]
    data = b"synthetic immutable original" if provider != "arcgis" else b'{"fixture":true}'
    scope = m.Scope(provider, "synthetic-namespace", "scope-revision-1")
    rec = m.Record(scope, "object-17", "opaque-version-2", len(data),
                   hashlib.sha256(data).hexdigest(), 200)
    url = f"https://{provider}.invalid/fixture/object-17"
    redirect = "objects.invalid" if provider == "github" else None
    policy = m.Policy(scope, rec.object_id, url, redirect, media, 128, 1000)
    obs = m.Observation(scope, scope, (rec,), 1, rec, 100)
    headers = (("Content-Type", media), ("Content-Length", str(len(data))))
    if redirect:
        loc = "https://objects.invalid/fixture/17?synthetic=1"
        hops = (m.Hop(url, "GET", True, False, 302,
                      (("Location", loc), ("Content-Length", "0")), 100),
                m.Hop(loc, "GET", False, False, 200, headers, 50))
    else:
        hops = (m.Hop(url, "GET", True, False, 200, headers, 100),)
    t = m.Transfer(hops, (data[:4], data[4:]), True, 50, 101)
    return policy, obs, t


class CommonPolicyTests(unittest.TestCase):
    def assert_hold(self, result, classification="unverified"):
        self.assertEqual(result.classification, classification)
        self.assertEqual(result.decision, "HOLD")
        self.assertFalse(result.live_acquisition_allowed)
        self.assertFalse(result.publication_allowed)
        self.assertFalse(result.custody_verified)
        self.assertFalse(result.authenticated_provenance)
        if classification == "unverified":
            self.assertEqual(result.bytes_verified, 0)

    def test_four_profiles_share_pin_and_byte_contract(self):
        for provider in ("github", "stac", "azure", "arcgis"):
            with self.subTest(provider=provider):
                p, o, t = fixture(provider)
                self.assert_hold(m.review_pin(p, o), "synthetic_pin_consistent")
                r = m.review_transfer(p, o, t)
                self.assert_hold(r, "synthetic_bytes_consistent")
                self.assertEqual(r.bytes_verified, o.exact.size)

    def test_exact_id_missing_or_substituted(self):
        p, o, t = fixture()
        for exact in (None, replace(o.exact, object_id="object-18"),
                      replace(o.exact, version="new"), replace(o.exact, size=o.exact.size+1),
                      replace(o.exact, sha256="0"*64), replace(o.exact, expires_at=201)):
            with self.subTest(exact=exact):
                q = replace(o, exact=exact)
                self.assert_hold(m.review_pin(p, q))
                self.assert_hold(m.review_transfer(p, q, t))

    def test_source_revision_bracket(self):
        p, o, t = fixture()
        for scope in (replace(p.scope, namespace="foreign"),
                      replace(p.scope, revision="changed"),
                      replace(p.scope, provider="another")):
            for field in ("before", "after"):
                self.assert_hold(m.review_pin(p, replace(o, **{field: scope})))

    def test_selection_missing_ambiguous_partial(self):
        p, o, _ = fixture()
        for q in (replace(o, candidates=()), replace(o, reported_total=2),
                  replace(o, candidates=(o.exact, o.exact)), replace(o, reported_total=True)):
            self.assert_hold(m.review_pin(p, q))

    def test_unknown_version_checksum_expiry_is_not_pass(self):
        p, o, _ = fixture()
        for rec in (replace(o.exact, version=""), replace(o.exact, sha256=None),
                    replace(o.exact, expires_at=None), replace(o.exact, expires_at=100),
                    replace(o.exact, size=129), replace(o.exact, size=True)):
            self.assert_hold(m.review_pin(p, replace(o, candidates=(rec,), exact=rec)))

    def test_exact_numeric_type_confusion(self):
        p, o, _ = fixture()
        self.assert_hold(m.review_pin(p, replace(o, exact=replace(o.exact,
                                                                 size=float(o.exact.size)))))

    def test_wrong_pin_even_if_list_and_exact_agree(self):
        p, o, _ = fixture()
        rec = replace(o.exact, object_id="other")
        self.assert_hold(m.review_pin(p, replace(o, candidates=(rec,), exact=rec)))

    def test_policy_bounds_and_real_origins_denied(self):
        p, o, _ = fixture()
        for q in (replace(p, byte_limit=m.MAX_BYTES+1), replace(p, byte_limit=True),
                  replace(p, time_limit_ms=0), replace(p, source_url="https://example.com/object"),
                  replace(p, redirect_host="github.invalid"), replace(p, redirect_host="evil.invalid/x")):
            self.assert_hold(m.review_pin(q, o))

    def test_redirect_origin_and_url_attack_shapes(self):
        p, o, t = fixture()
        for loc in ("https://evil.invalid/x", "http://objects.invalid/x",
                    "https://objects.invalid@evil.invalid/x", "https://objects.invalid:443/x",
                    "https://objects.invalid/x#fragment", "https://objects.invalid/x\\other",
                    "https://objects.invalid/x\n", "//objects.invalid/x"):
            first = replace(t.hops[0], headers=(("Location", loc), ("Content-Length", "0")))
            self.assert_hold(m.review_transfer(p, o, replace(t, hops=(first,t.hops[1]))))

    def test_redirect_forwards_no_credentials(self):
        p, o, t = fixture()
        for last in (replace(t.hops[1], auth_present=True),
                     replace(t.hops[1], cookie_present=True),
                     replace(t.hops[1], request_url=t.hops[1].request_url+"&extra=1"),
                     replace(t.hops[1], method="POST")):
            self.assert_hold(m.review_transfer(p, o, replace(t, hops=(t.hops[0],last))))

    def test_no_extra_redirect_or_direct_profile_redirect(self):
        p, o, t = fixture()
        self.assert_hold(m.review_transfer(p,o,replace(t,hops=t.hops+(t.hops[1],))))
        p, o, t = fixture("stac")
        _, _, g = fixture()
        self.assert_hold(m.review_transfer(p,o,replace(t,hops=g.hops)))

    def test_expired_before_transfer_or_time_reversed(self):
        p, o, t = fixture()
        for tick in (99, 200, 201, True):
            self.assert_hold(m.review_transfer(p,o,replace(t,observed_at=tick)))

    def test_response_status_and_encoding(self):
        p, o, t = fixture("azure")
        h = t.hops[0]
        for last in (replace(h,status=410), replace(h,status=206), replace(h,status=302),
                     replace(h,headers=h.headers+(("Content-Encoding","gzip"),)),
                     replace(h,headers=h.headers+(("Transfer-Encoding","chunked"),)),
                     replace(h,headers=h.headers+(("Set-Cookie","invented"),))):
            self.assert_hold(m.review_transfer(p,o,replace(t,hops=(last,))))

    def test_headers_missing_duplicate_wrong_type_and_budget(self):
        p, o, t = fixture("stac")
        h = t.hops[0]
        for headers in ((), h.headers[:1], h.headers+(("content-length",str(o.exact.size)),),
                        (("Content-Type","application/json"),h.headers[1]),
                        h.headers+(("X-Pad","x"*4096),),
                        h.headers+(("X-Invalid","x\r\ny"),),
                        (h.headers[0],("Content-Length",str(o.exact.size+1))),
                        (h.headers[0],("Content-Length","0"+str(o.exact.size)))):
            self.assert_hold(m.review_transfer(p,o,replace(t,hops=(replace(h,headers=headers),))))

    def test_bounded_chunk_sizes_and_eof(self):
        p, o, t = fixture("stac")
        for t2 in (replace(t,eof=False), replace(t,chunks=t.chunks+(b"x",)),
                   replace(t,chunks=t.chunks[:-1]), replace(t,chunks=(b"",)+t.chunks),
                   replace(t,chunks=(bytearray(b"x"),)), replace(t,chunks=(b"x",)*4097)):
            self.assert_hold(m.review_transfer(p,o,t2))

    def test_digest_mismatch_same_length(self):
        p, o, t = fixture("azure")
        r = m.review_transfer(p,o,replace(t,chunks=(b"x"*o.exact.size,)))
        self.assert_hold(r)
        self.assertEqual(r.reason,"digest")

    def test_cumulative_deadline(self):
        p, o, t = fixture()
        self.assert_hold(m.review_transfer(p,o,replace(t,body_elapsed_ms=851)))
        self.assert_hold(m.review_transfer(p,o,replace(t,body_elapsed_ms=850)),
                         "synthetic_bytes_consistent")
        self.assert_hold(m.review_transfer(p,o,replace(t,body_elapsed_ms=-1)))

    def test_no_redirect_body_or_cookie(self):
        p, o, t = fixture()
        h = t.hops[0]
        for headers in ((h.headers[0],("Content-Length","1")),
                        h.headers+(("Set-Cookie","secret"),),
                        h.headers+(("Content-Encoding","gzip"),)):
            self.assert_hold(m.review_transfer(p,o,replace(t,hops=(replace(h,headers=headers),t.hops[1]))))

    def test_no_raw_identity_or_payload_in_result(self):
        p,o,t=fixture()
        r=m.review_transfer(p,o,t)
        self.assertNotIn(o.exact.sha256, repr(r))
        self.assertNotIn(o.exact.object_id, repr(r))
        self.assertNotIn(t.hops[1].request_url, repr(r))

    def test_body_failure_does_not_promote_pin(self):
        p,o,t=fixture()
        self.assert_hold(m.review_pin(p,o),"synthetic_pin_consistent")
        self.assert_hold(m.review_transfer(p,o,replace(t,eof=False)))

if __name__ == "__main__":
    unittest.main()
