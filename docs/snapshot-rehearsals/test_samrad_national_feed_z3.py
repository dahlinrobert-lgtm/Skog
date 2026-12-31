import contextlib
import io
import os
import unittest
from unittest.mock import Mock, patch

import samrad_national_feed_z3 as p
from test_samrad_national_zip_z2 import Response, feed


class Probe(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            guard = patch(target, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def simulate(self, response):
        fetch = Mock(return_value=response)
        result = p.observe(fetch)
        fetch.assert_called_once_with(p.z.FEED)
        self.assertEqual(result["zip_requests"], 0)
        self.assertFalse(result["production_authorized"])
        return result

    def test_metadata_only_with_or_without_size(self):
        for size in (None, 42):
            with self.subTest(size=size):
                result = self.simulate(Response(feed(n=size), p.z.FEED, "application/atom+xml"))
                self.assertEqual(result["status"], "PASS_FEED_METADATA_ONLY")
                self.assertEqual(result["declared_zip_bytes"], size)
                self.assertEqual(result["delivery_url"], p.z.ALLOWED_LINK)
                self.assertFalse(result["national_completeness_proven"])

    def test_http_denials_no_body_read(self):
        for status in (301, 401, 403, 429, 503):
            with self.subTest(status=status):
                r = Response(feed(), p.z.FEED, "application/xml", status)
                self.assertEqual(self.simulate(r)["reason"], f"http_{status}")
                self.assertEqual(r.reads, [])

    def test_wrong_href_or_unbounded_body_hold(self):
        for data in (feed("https://elsewhere.invalid/file.zip"), b"x"*(p.z.FEED_LIMIT+1)):
            with self.subTest(size=len(data)):
                self.assertEqual(self.simulate(Response(data,p.z.FEED,"application/xml"))["status"],"HOLD")

    def test_transport_exception_is_sanitized(self):
        fetch = Mock(side_effect=OSError("sensitive exception"))
        result = p.observe(fetch)
        fetch.assert_called_once_with(p.z.FEED)
        self.assertEqual(result["reason"], "transport_hold")
        self.assertNotIn("sensitive", str(result))

    def test_cli_no_confirmation_no_worker(self):
        with patch.object(p,"run_once") as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main([]), 2)
            run.assert_not_called()

    def test_environment_hold(self):
        with patch.dict(os.environ, {"HTTPS_PROXY":"test-value"}, clear=True):
            with patch.object(p.multiprocessing,"get_context") as ctx:
                self.assertEqual(p.run_once()["reason"], "environment_hold")
                ctx.assert_not_called()

    def test_adapter_exact_one_get_and_closes(self):
        response = Mock(status=200)
        response.getheaders.return_value = [("Content-Type","application/xml")]
        conn = Mock()
        conn.getresponse.return_value = response
        with patch.dict(os.environ, {}, clear=True), patch.object(p.ssl,"create_default_context") as tls, patch.object(p.http.client,"HTTPSConnection",return_value=conn) as https:
            with p.exact_feed_get(p.z.FEED) as r:
                self.assertEqual(r.url,p.z.FEED)
            https.assert_called_once_with("geodpags.skogsstyrelsen.se",443,timeout=8,context=tls.return_value)
            self.assertEqual(conn.request.call_args.args,("GET","/geodataport/feeds/Samrad.xml"))
            self.assertEqual(conn.request.call_count,1)
            response.close.assert_called_once()
            conn.close.assert_called_once()

    def test_adapter_rejects_other_url_before_tls(self):
        with patch.object(p.ssl,"create_default_context") as tls:
            with self.assertRaises(p.z.Hold):
                with p.exact_feed_get(p.z.ALLOWED_LINK):
                    pass
            tls.assert_not_called()

    def test_parent_deadline_terminates_without_retry(self):
        ctx = Mock()
        reader, writer = Mock(), Mock()
        ctx.Pipe.return_value = reader, writer
        reader.poll.return_value = False
        proc = ctx.Process.return_value
        proc.pid = 1
        proc.is_alive.return_value = True
        with patch.dict(os.environ,{},clear=True), patch.object(p.multiprocessing,"get_context",return_value=ctx):
            result = p.run_once()
        self.assertEqual(result["reason"],"deadline_hold")
        proc.start.assert_called_once()
        proc.kill.assert_called_once()
        proc.join.assert_called_once_with(2)
        reader.close.assert_called_once()

if __name__ == "__main__":
    unittest.main()
