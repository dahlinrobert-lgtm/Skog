"""Offline fabricated API replies and mocked HTTP; never sends credentials."""
import io
import json
import unittest
from unittest.mock import patch, MagicMock

from scripts import topografi50_geotorget_metadata_probe as probe


ORDER = "synthetic-order"
USER = "synthetic-user"
PASSWORD = "synthetic-password"


def order():
    return {"objektidentitet": ORDER, "produktnamn": probe.PRODUCT,
            "produktTyp": "NEDLADDNING", "status": "AVSLUTAD", "abonnemang": False,
            "kundnummer": "private-customer", "leveransepost": "private-email",
            "produktinformation": {"srs": "3006", "uttagsparametrar": {"indelning": "Sverige",
                                                                   "private": "private-param"}}}


def delivery():
    return {"objektidentitet": "private-delivery", "status": "LYCKAD",
            "metadata": {"size": 5000}}


def files():
    return [{"path": "https://untrusted.invalid/private-token", "title": "mark_sverige.zip",
             "type": "application/octet-stream", "length": 2400},
            {"path": "/private-token", "title": "metadata", "type": "application/json"}]


def run(replies=None, **kw):
    with patch.object(probe, "_get_json", side_effect=replies or [order(), delivery(), files()]) as get:
        report = probe.diagnose(ORDER, USER, PASSWORD, confirmed=True, **kw)
        return report, get.call_args_list


class DiagnosticTests(unittest.TestCase):
    def test_exact_three_metadata_operations_no_link_following(self):
        report, calls = run()
        self.assertEqual([x.args[:2] for x in calls], [(ORDER, s) for s in probe.SUFFIXES])
        self.assertEqual(report["national_mark_bytes_declared"], 2400)
        self.assertEqual(report["delivery_size_bytes_declared"], 5000)
        self.assertEqual(report["division_signal"], "national_label")
        self.assertFalse(report["subscription"])
        self.assertTrue(report["declared_epsg3006"])
        self.assertEqual(report["root_directories_not_followed"], 1)
        self.assertFalse(report["listing_flat"])
        self.assertFalse(report["same_delivery_pinned"])
        self.assertFalse(report["county_pilot_verified"])
        self.assertFalse(report["archive_contents_verified"])
        self.assertFalse(report["download_authorized"])
        self.assertEqual(report["asset_requests"], 0)
        rendered = json.dumps(report)
        for marker in (ORDER, USER, PASSWORD, "private-", "https://", "mark_sverige.zip"):
            self.assertNotIn(marker, rendered)

    def test_confirmation_id_and_credentials_before_http(self):
        with patch.object(probe, "_get_json") as get:
            for args, confirm, reason in [
                ((ORDER, USER, PASSWORD), False, "confirmation_required"),
                ((ORDER, USER, PASSWORD), 1, "confirmation_required"),
                (("../evil?x", USER, PASSWORD), True, "invalid_order_id"),
                (("abc\n", USER, PASSWORD), True, "invalid_order_id"),
                ((ORDER, "", PASSWORD), True, "invalid_credentials"),
                ((ORDER, "a:b", PASSWORD), True, "invalid_credentials"),
                ((ORDER, USER, "x\r\n"), True, "invalid_credentials"),
            ]:
                with self.subTest(reason=reason), self.assertRaisesRegex(probe.ProbeError, "^"+reason+"$"):
                    probe.diagnose(*args, confirmed=confirm)
            get.assert_not_called()

    def test_wrong_product_identity_or_type_stops_before_delivery(self):
        for key, value in [("objektidentitet", "different"), ("produktnamn", "other"),
                           ("produktTyp", "BEHORIGHET")]:
            o = order()
            o[key] = value
            with patch.object(probe, "_get_json", return_value=o) as get:
                with self.assertRaisesRegex(probe.ProbeError, "^order_identity_or_product_mismatch$"):
                    probe.diagnose(ORDER, USER, PASSWORD, confirmed=True)
                self.assertEqual(get.call_count, 1)

    def test_not_ready_stops_before_listing(self):
        for status in ("PÅGÅENDE", "MISSLYCKAD", "MAKULERAD"):
            d = delivery()
            d["status"] = status
            with patch.object(probe, "_get_json", side_effect=[order(), d]) as get:
                with self.assertRaisesRegex(probe.ProbeError, "^delivery_not_ready$"):
                    probe.diagnose(ORDER, USER, PASSWORD, confirmed=True)
                self.assertEqual(get.call_count, 2)

    def test_unknown_division_and_unreviewed_candidate(self):
        o = order()
        o["produktinformation"]["uttagsparametrar"] = {"unreviewed": "Norrbottens län"}
        o["produktinformation"]["srs"] = 3006.0
        o["abonnemang"] = "true"
        report, _ = run([o, delivery(), [
            {"title": "mark_synthetic.zip", "type": "application/octet-stream", "length": 12}]])
        self.assertEqual(report["division_signal"], "unreviewed")
        self.assertFalse(report["declared_epsg3006"])
        self.assertIsNone(report["subscription"])
        self.assertIsNone(report["national_mark_bytes_declared"])
        self.assertEqual(report["single_other_mark_candidate_bytes_declared"], 12)
        self.assertFalse(report["county_pilot_verified"])

    def test_multiple_candidates_not_selected(self):
        report, _ = run([order(), delivery(), [
            {"title": "mark_a.zip", "type": "application/octet-stream", "length": 12},
            {"title": "mark_b.zip", "type": "application/octet-stream", "length": 13}]])
        self.assertIsNone(report["single_other_mark_candidate_bytes_declared"])
        self.assertEqual(report["other_mark_filename_candidates"], 2)

    def test_invalid_listing_types_sizes_and_duplicates(self):
        for invalid in ([], {}, [None], [{"title": "x", "type": "text/html"}],
                        [{"title": "x", "type": "application/octet-stream", "length": True}],
                        [{"title": "x", "type": "application/octet-stream", "length": -1}],
                        [{"title": "x", "type": "application/octet-stream", "length": 1.0}],
                        files() + files()):
            with self.subTest(invalid=invalid), self.assertRaises(probe.ProbeError):
                run([order(), delivery(), invalid])

    def test_exact_size_not_derived_from_display_size(self):
        d = delivery()
        d["metadata"] = {"humanReadableSize": "5 GB"}
        report, _ = run([order(), d, files()])
        self.assertIsNone(report["delivery_size_bytes_declared"])

    def test_main_redacts_unexpected_exception(self):
        with patch.object(probe.sys, "argv", ["probe", "--confirm-metadata-only"]), \
                patch.object(probe, "diagnose", side_effect=ValueError("private URL")), \
                patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(probe.main(), 2)
            self.assertEqual(json.loads(out.getvalue())["reason"], "unexpected_failure")
            self.assertNotIn("private", out.getvalue())


class HTTPTests(unittest.TestCase):
    def response(self, status=200, body=b"{}", headers=None):
        response = MagicMock()
        response.status = status
        values = {"Content-Type": "application/json", **(headers or {})}
        response.getheader.side_effect = lambda name, default=None: values.get(name, default)
        stream = io.BytesIO(body)
        response.read1.side_effect = stream.read
        return response

    def request(self, response, suffix=""):
        conn = MagicMock()
        conn.getresponse.return_value = response
        with patch.object(probe.http.client, "HTTPSConnection", return_value=conn) as create:
            result = probe._get_json(ORDER, suffix, "Basic synthetic")
            return result, conn, create

    def test_fixed_https_host_get_and_path(self):
        result, conn, create = self.request(self.response(), "/leverans/latest/files")
        self.assertEqual(result, {})
        self.assertEqual(create.call_args.args, (probe.HOST, 443))
        self.assertEqual(conn.request.call_args.args,
                         ("GET", probe.BASE + ORDER + "/leverans/latest/files"))
        self.assertEqual(conn.request.call_args.kwargs["headers"]["Authorization"], "Basic synthetic")
        conn.close.assert_called_once()

    def test_no_other_suffix(self):
        with patch.object(probe.http.client, "HTTPSConnection") as create:
            for suffix in ("/leverans", "/leverans/latest/files/root?q=private", "?x=y", "//evil"):
                with self.assertRaisesRegex(probe.ProbeError, "^endpoint_denied$"):
                    probe._get_json(ORDER, suffix, "Basic synthetic")
            create.assert_not_called()

    def test_redirect_denied_without_body_read(self):
        response = self.response(302, headers={"Location": "https://evil.invalid"})
        with self.assertRaisesRegex(probe.ProbeError, "^redirect_denied$"):
            self.request(response)
        response.read1.assert_not_called()

    def test_binary_and_encoded_payload_denied_before_body(self):
        for headers, reason in [({"Content-Type": "application/octet-stream"}, "content_type_denied"),
                                ({"Content-Encoding": "gzip"}, "content_encoding_denied")]:
            response = self.response(headers=headers)
            with self.assertRaisesRegex(probe.ProbeError, "^"+reason+"$"):
                self.request(response)
            response.read1.assert_not_called()

    def test_http_statuses_redacted(self):
        for status in (401, 403, 404, 429):
            response = self.response(status)
            with self.assertRaisesRegex(probe.ProbeError, "^http_"+str(status)+"$"):
                self.request(response)
            response.read1.assert_not_called()

    def test_oversize_with_and_without_content_length(self):
        response = self.response(headers={"Content-Length": str(probe.MAX_JSON+1)})
        with self.assertRaisesRegex(probe.ProbeError, "^metadata_size_exceeded$"):
            self.request(response)
        response.read1.assert_not_called()
        with self.assertRaisesRegex(probe.ProbeError, "^metadata_size_exceeded$"):
            self.request(self.response(body=b"x"*(probe.MAX_JSON+1)))

    def test_truncated_or_malformed_json(self):
        with self.assertRaisesRegex(probe.ProbeError, "^metadata_length_mismatch$"):
            self.request(self.response(body=b"{}", headers={"Content-Length": "3"}))
        for raw in (b'{', b'{"a":1,"a":2}', b'{"a":NaN}'):
            with self.assertRaisesRegex(probe.ProbeError, "^invalid_json$"):
                self.request(self.response(body=raw))

    def test_retryable_transport_types_are_classified_without_details(self):
        for exc, kind in ((TimeoutError("secret URL"), "socket_timeout"),
                          (ConnectionResetError("secret URL"), "connection_failure"),
                          (probe.http.client.RemoteDisconnected("secret URL"), "connection_failure"),
                          (probe.socket.gaierror(probe.socket.EAI_AGAIN, "secret URL"), "temporary_dns")):
            with patch.object(probe.http.client, "HTTPSConnection", side_effect=exc):
                with self.assertRaisesRegex(probe.RetryableTransportError, "^transport_failed$") as caught:
                    probe._get_json(ORDER, "", "Basic synthetic")
                self.assertEqual(caught.exception.kind, kind)
                self.assertNotIn("secret", str(caught.exception))

    def test_tls_and_other_transport_errors_are_not_retryable(self):
        for exc in (probe.ssl.SSLCertVerificationError("secret URL"),
                    probe.socket.gaierror(probe.socket.EAI_NONAME, "secret URL"),
                    probe.http.client.BadStatusLine("secret URL"), OSError("secret URL")):
            with patch.object(probe.http.client, "HTTPSConnection", side_effect=exc):
                with self.assertRaisesRegex(probe.ProbeError, "^transport_failed$") as caught:
                    probe._get_json(ORDER, "", "Basic synthetic")
                self.assertNotIsInstance(caught.exception, probe.RetryableTransportError)

    def test_transport_failure_sanitized(self):
        with patch.object(probe.http.client, "HTTPSConnection", side_effect=OSError("private URL")):
            with self.assertRaisesRegex(probe.ProbeError, "^transport_failed$"):
                probe._get_json(ORDER, "", "Basic synthetic")


if __name__ == "__main__":
    unittest.main()
