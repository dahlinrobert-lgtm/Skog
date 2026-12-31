import unittest
from scripts.sgu_mineral_rights_bulk_metadata_contract import URL, rehearse_head


def fixture(**updates):
    return dict(url=URL, method="HEAD", status=200, redirected=False,
                complete=True, body_read=0,
                headers=[("Content-Length", "123456"), ("Content-Type", "application/zip")]) | updates


class BulkMetadataContractTest(unittest.TestCase):
    def assert_hold(self, **updates):
        result = rehearse_head(fixture(**updates))
        self.assertEqual(result["result"], "HOLD")
        self.assertIsNone(result["reported_bytes"])
        self.assertIsNone(result["etag_kind"])
        self.assertFalse(result["download_authorized"])
        self.assertFalse(result["source_activation"])

    def test_candidate_metadata_without_validators(self):
        result = rehearse_head(fixture())
        self.assertEqual(result["result"], "SYNTHETIC_PASS")
        self.assertEqual(result["reported_bytes"], 123456)
        self.assertEqual(result["etag_kind"], "absent")
        self.assertFalse(result["last_modified_present"])
        self.assertFalse(result["download_authorized"])
        self.assertFalse(result["source_activation"])

    def test_validators_are_only_classified(self):
        for tag, kind in [('"fixture"', "strong"), ('W/"fixture"', "weak")]:
            result = rehearse_head(fixture(headers=fixture()["headers"] +
                [("ETag", tag), ("Last-Modified", "Thu, 31 Dec 2026 10:00:00 GMT")]))
            self.assertEqual(result["etag_kind"], kind)
            self.assertTrue(result["last_modified_present"])
            self.assertNotIn(tag, repr(result))

    def test_scope_method_and_receipt(self):
        for mutation in [dict(url=URL+"?x=1"), dict(method="GET"), dict(status=302),
                         dict(status=206), dict(status=405), dict(status=304),
                         dict(status="200"), dict(redirected=True), dict(complete=False),
                         dict(body_read=1), dict(body_read=False)]:
            with self.subTest(mutation=mutation):
                self.assert_hold(**mutation)

    def test_length_required_exact_and_positive(self):
        for size in ["", "0", "-1", "3, 3", "+5", "1.5", str(2**63), "1"*50]:
            self.assert_hold(headers=[("Content-Length", size),
                                      ("Content-Type", "application/zip")])
        self.assert_hold(headers=[("Content-Type", "application/zip")])

    def test_type_and_representation(self):
        for mime in ["text/html", "application/json", ""]:
            self.assert_hold(headers=[("Content-Length", "5"), ("Content-Type", mime)])
        for name, value in [("Content-Encoding", "gzip"), ("Content-Range", "bytes 0-5/6"),
                            ("Location", "https://example.invalid"), ("Transfer-Encoding", "chunked")]:
            self.assert_hold(headers=fixture()["headers"] + [(name, value)])
        result = rehearse_head(fixture(headers=[("Content-Length", "1"),
                                      ("Content-Type", "application/octet-stream")]))
        self.assertEqual(result["result"], "SYNTHETIC_PASS")

    def test_duplicate_invalid_and_bounded_headers(self):
        for extra in [[("content-length", "123456")], [("ETag", "bad")],
                      [("X-Test", "a\nInjected")], [("bad key", "x")],
                      [("X-Test", "x"*16384)], [("X-Test", "1")]*64]:
            self.assert_hold(headers=fixture()["headers"] + extra)

    def test_no_unknown_receipt_field(self):
        self.assert_hold(count=5)
