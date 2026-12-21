"""No network or real connection factory; all responses are artificial."""
import dataclasses
import json
import unittest
from unittest.mock import patch

from metadata_transport_candidate import (Request, collect, exchange_with_factory,
                                          request_parts, NS, MAX_BYTES)
from review_runtime_metadata import Hold, review_prefix, TAG, RELEASE, INDEX_TYPES
from test_review_runtime_metadata import fixtures, change_json


def reply(row):
    return {k: row[k] for k in ("status", "media_type", "content_digest", "body")}


class Response:
    def __init__(self, row):
        self.status = row["status"]
        self.body = row["body"]
        self.headers = [("Content-Type", row["media_type"]), ("Content-Length", str(len(self.body)))]
        if row["content_digest"]:
            self.headers.append(("Docker-Content-Digest", row["content_digest"]))
        self.reads = []

    def getheaders(self):
        return self.headers

    def read(self, n):
        self.reads.append(n)
        return self.body


class Connection:
    def __init__(self, response):
        self.response = response
        self.requests = []
        self.closed = False

    def request(self, method, path, headers):
        self.requests.append((method, path, headers))

    def getresponse(self):
        return self.response

    def close(self):
        self.closed = True


class TransportTests(unittest.TestCase):
    def rehearsal(self, rows, ticks=None):
        calls = []
        responses = iter(rows)
        def exchange(request):
            calls.append(request)
            return reply(next(responses))
        if ticks is None:
            ticks = range(0, 7*NS, NS)
        clock = iter(ticks)
        return collect(exchange, lambda: next(clock)), calls

    def test_exact_three_requests_and_no_authority(self):
        rows = fixtures()
        with patch("socket.socket", side_effect=AssertionError), patch("socket.getaddrinfo", side_effect=AssertionError):
            result, calls = self.rehearsal(rows)
        self.assertEqual([x.url for x in calls], [x["url"] for x in rows])
        self.assertEqual([x.remaining_bytes for x in calls],
                         [MAX_BYTES, MAX_BYTES-len(rows[0]["body"]),
                          MAX_BYTES-len(rows[0]["body"])-len(rows[1]["body"])])
        self.assertEqual(calls[1].expected_bytes, len(rows[1]["body"]))
        self.assertEqual(result["metadata_status"], "consistent")
        self.assertEqual(result["status"], "hold")
        for key in ("transport_verified", "hard_deadline_verified", "network_bytes_verified",
                    "acquisition_authorized", "execution_authorized"):
            self.assertIs(result[key], False)

    def test_prefix_rejects_bad_index_before_child(self):
        for mutate in (lambda obj: obj.update(schemaVersion=1),
                       lambda obj: obj["manifests"].clear(),
                       lambda obj: obj["manifests"][0].update(size=MAX_BYTES)):
            rows = fixtures()
            change_json(rows, 0, mutate)
            result, calls = self.rehearsal(rows)
            self.assertEqual(len(calls), 1)
            self.assertEqual(result["metadata_status"], "unverified")
            self.assertNotIn("next_url", result)
        self.assertNotIn("next_url", review_prefix(fixtures()+fixtures()))

    def test_bad_child_stops_before_pypi(self):
        rows = fixtures()
        rows[1]["body"] += b" "
        result, calls = self.rehearsal(rows)
        self.assertEqual([x.url for x in calls], [rows[0]["url"], rows[1]["url"]])
        self.assertEqual(result["reason"], "registry_digest")

    def test_bad_status_at_all_positions(self):
        for i in range(3):
            rows = fixtures()
            rows[i]["status"] = 401
            result, calls = self.rehearsal(rows)
            self.assertEqual(len(calls), i+1)
            self.assertEqual(result["reason"], "http_status")

    def test_measured_timeout_and_backward_clock(self):
        for ticks, count, reason in (([0, 0, 30*NS+1], 1, "time_bounds"),
                                      ([0, 0, -1], 1, "clock_invalid"),
                                      ([0, 121*NS], 0, "request_budget"),
                                      ([0, 119*NS, 120*NS+1], 1, "time_bounds")):
            result, calls = self.rehearsal(fixtures(), ticks)
            self.assertEqual(len(calls), count)
            self.assertEqual(result["reason"], reason)

    def test_exception_sanitized_no_retry(self):
        calls = []
        def exchange(req):
            calls.append(req)
            raise Hold("PRIVATE_FIXTURE")
        result = collect(exchange, iter([0, 1]).__next__)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["reason"], "exchange_failed")
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))

    def test_exact_get_and_cleanup(self):
        row = fixtures()[0]
        request = Request(TAG, INDEX_TYPES, None, MAX_BYTES, 30*NS)
        response = Response(row)
        conn = Connection(response)
        factory_calls = []
        def factory(host, port, seconds):
            factory_calls.append((host, port, seconds))
            return conn
        self.assertEqual(exchange_with_factory(request, factory), reply(row))
        self.assertEqual(factory_calls, [("mcr.microsoft.com", 443, 30.0)])
        self.assertEqual(conn.requests, [("GET", "/v2/playwright/python/manifests/v1.66.0-noble",
            {"Accept": ", ".join(INDEX_TYPES), "Accept-Encoding": "identity", "Connection": "close"})])
        self.assertTrue(conn.closed)
        self.assertEqual(response.reads, [len(row["body"])])

    def test_forbidden_urls_and_request_budget(self):
        req = Request(TAG, INDEX_TYPES, None, MAX_BYTES, 30*NS)
        for kwargs in ({"url": TAG+"?x=1"}, {"url": "https://evil.invalid"},
                       {"url": TAG.replace("https://", "https://user@")},
                       {"url": RELEASE}, {"remaining_bytes": 0}, {"timeout_ns": 30*NS+1}):
            with self.assertRaises(Hold):
                request_parts(dataclasses.replace(req, **kwargs))

    def test_header_failures_before_body(self):
        row = fixtures()[0]
        req = Request(TAG, INDEX_TYPES, None, MAX_BYTES, 30*NS)
        for change in (lambda resp: resp.headers.append(("Content-Length", "1")),
                       lambda resp: resp.headers.append(("Transfer-Encoding", "chunked")),
                       lambda resp: resp.headers.append(("Content-Encoding", "gzip")),
                       lambda resp: resp.headers.append(("Location", "https://evil.invalid")),
                       lambda resp: resp.headers.append(("WWW-Authenticate", "Bearer")),
                       lambda resp: resp.headers.__setitem__(1, ("Content-Length", str(MAX_BYTES+1))),
                       lambda resp: resp.headers.__setitem__(1, ("Content-Length", "0")),
                       lambda resp: resp.headers.pop(1),
                       lambda resp: setattr(resp, "status", 302)):
            response = Response(row)
            change(response)
            conn = Connection(response)
            with self.assertRaises(Hold):
                exchange_with_factory(req, lambda *_: conn)
            self.assertTrue(conn.closed)
            self.assertEqual(response.reads, [])

    def test_short_body_and_child_framing(self):
        rows = fixtures()
        row = rows[1]
        req = Request(row["url"], (row["media_type"],), len(row["body"]), MAX_BYTES, 30*NS)
        response = Response(row)
        response.headers[1] = ("Content-Length", str(len(row["body"])-1))
        conn = Connection(response)
        with self.assertRaisesRegex(Hold, "child_binding"):
            exchange_with_factory(req, lambda *_: conn)
        self.assertEqual(response.reads, [])
        response = Response(row)
        response.body = response.body[:-1]
        conn = Connection(response)
        with self.assertRaisesRegex(Hold, "body_length"):
            exchange_with_factory(req, lambda *_: conn)
        self.assertTrue(conn.closed)

    def test_close_when_request_throws(self):
        conn = Connection(Response(fixtures()[0]))
        req = Request(TAG, INDEX_TYPES, None, MAX_BYTES, 30*NS)
        with patch.object(conn, "request", side_effect=OSError):
            with self.assertRaises(OSError):
                exchange_with_factory(req, lambda *_: conn)
        self.assertTrue(conn.closed)


if __name__ == "__main__":
    unittest.main()
