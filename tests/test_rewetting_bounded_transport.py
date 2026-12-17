"""Offline exchange fixtures, no sockets or authority calls."""
import json
import unittest
from unittest.mock import patch

from scripts import rewetting_bounded_transport as transport
from scripts import rewetting_collection_candidate as candidate
from scripts import rewetting_publication_contract as contract
from scripts import rewetting_synthetic_publication as pub


class Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


class Response:
    def __init__(self, body=b'{"ok":true}', *, status=200, headers=None, clock=None, delay=0, failure=None):
        self.status = status
        self.headers = headers if headers is not None else [
            ("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(body)))]
        self.body = body
        self.clock, self.delay, self.failure = clock, delay, failure
        self.closed = False
        self.requests = []

    def read(self, size, timeout):
        self.requests.append((size, timeout))
        if self.clock:
            self.clock.now += self.delay
        if self.failure:
            raise self.failure
        result, self.body = self.body[:size], self.body[size:]
        return result

    def close(self):
        self.closed = True


class Exchange:
    def __init__(self, items, *, clock=None, delay=0):
        self.items = iter(items)
        self.calls = []
        self.clock, self.delay = clock, delay

    def __call__(self, request, timeout):
        self.calls.append((request, timeout))
        if self.clock:
            self.clock.now += self.delay
        item = next(self.items)
        if isinstance(item, Exception):
            raise item
        return item


class BoundedTransportTests(unittest.TestCase):
    def setUp(self):
        for name in ("request_json", "request_post_json", "fetch_features", "query_endpoint"):
            p = patch.object(candidate.legacy, name, side_effect=AssertionError("Authority call forbidden"))
            p.start()
            self.addCleanup(p.stop)

    def invoke(self, bounded):
        return bounded(contract.LAYER_URL, {"f": "pjson"})

    def test_exact_request_methods_and_body_encoding(self):
        from urllib.parse import parse_qs, urlsplit
        meta = transport.build_request(contract.LAYER_URL, {"f": "pjson"})
        ids = transport.build_request(contract.QUERY_URL, transport.ID_PARAMS)
        features = transport.build_request(contract.QUERY_URL, {**transport.FEATURE_PARAMS, "objectIds": "1,2"})
        self.assertEqual((meta.method, ids.method, features.method), ("GET", "GET", "POST"))
        self.assertEqual(parse_qs(urlsplit(ids.url).query)["where"], ["1=1"])
        self.assertEqual(parse_qs(features.body.decode())["objectIds"], ["1,2"])
        self.assertEqual(dict(features.headers)["Accept-Encoding"], "identity")
        self.assertNotIn("Authorization", dict(features.headers))
        self.assertEqual(dict(features.headers)["Content-Length"], str(len(features.body)))

    def test_request_allowlist_rejects_before_exchange(self):
        for url, params in (
            (contract.LEGACY_QUERY_URL, transport.ID_PARAMS),
            ("http://example.invalid", {"f": "pjson"}),
            (contract.LAYER_URL + "?foo=bar", {"f": "pjson"}),
            (contract.QUERY_URL, {**transport.ID_PARAMS, "where": "OBJECTID=1"}),
            (contract.QUERY_URL, {**transport.ID_PARAMS, "geometry": "x"}),
            (contract.QUERY_URL, {**transport.FEATURE_PARAMS, "objectIds": "1,1"}),
            (contract.QUERY_URL, {**transport.FEATURE_PARAMS, "objectIds": "0"}),
            (contract.QUERY_URL, {**transport.FEATURE_PARAMS, "objectIds": "1,"}),
            (contract.QUERY_URL, {**transport.FEATURE_PARAMS, "objectIds": "9"*20}),
            (contract.QUERY_URL, {**transport.FEATURE_PARAMS, "objectIds": ",".join(map(str, range(1,502)))}),
        ):
            with self.subTest(url=url, params=str(params)[:100]):
                exchange = Exchange([])
                bounded = transport.BoundedTransport(exchange)
                with self.assertRaises(transport.TransportError):
                    bounded(url, params)
                self.assertEqual(exchange.calls, [])

    def test_limits_cannot_be_raised_or_bool(self):
        for kwargs in ({"attempts": 24}, {"attempts": True}, {"retries": 2},
                       {"feature_bytes": 9*transport.MiB}, {"total_seconds": float("inf")},
                       {"idle_seconds": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                transport.Limits(**kwargs)

    def test_success_and_response_cleanup(self):
        response = Response()
        exchange = Exchange([response])
        bounded = transport.BoundedTransport(exchange)
        self.assertEqual(self.invoke(bounded), {"ok": True})
        self.assertEqual(bounded.attempts, 1)
        self.assertEqual(bounded.body_bytes, len(b'{"ok":true}'))
        self.assertTrue(response.closed)

    def test_zero_default_retry_and_poison(self):
        exchange = Exchange([transport.PreResponseFailure(), Response()])
        bounded = transport.BoundedTransport(exchange)
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertEqual(len(exchange.calls), 1)
        self.assertEqual(bounded.retries, 0)

    def test_explicit_single_retry_shared_across_observation(self):
        exchange = Exchange([transport.PreResponseFailure(), Response(), transport.PreResponseFailure()])
        bounded = transport.BoundedTransport(exchange, limits=transport.Limits(retries=1))
        self.assertEqual(self.invoke(bounded), {"ok": True})
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertEqual((bounded.attempts, bounded.retries), (3, 1))

    def test_attempt_cap_includes_retry(self):
        exchange = Exchange([transport.PreResponseFailure(), Response()])
        bounded = transport.BoundedTransport(exchange, limits=transport.Limits(attempts=1, retries=1))
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertEqual(len(exchange.calls), 1)
        self.assertEqual(bounded.retries, 0)

    def test_status_never_retried_or_redirected(self):
        for status in (301, 302, 307, 400, 429, 500, 503):
            with self.subTest(status=status):
                response = Response(status=status)
                exchange = Exchange([response, Response()])
                bounded = transport.BoundedTransport(exchange, limits=transport.Limits(retries=1))
                with self.assertRaises(transport.TransportError):
                    self.invoke(bounded)
                self.assertTrue(response.closed)
                self.assertEqual(len(exchange.calls), 1)
                self.assertFalse(response.requests)

    def test_reject_content_type_encoding_and_ambiguous_framing(self):
        for headers in (
            [("Content-Type","text/html"),("Content-Length","10")],
            [("Content-Type","application/json"),("Content-Length","10"),("Content-Encoding","gzip")],
            [("Content-Type","application/json"),("Content-Length","10"),("Transfer-Encoding","chunked")],
            [("Content-Type","application/json"),("Content-Length","10"),("content-length","10")],
            [("Content-Type","application/json"),("Content-Length","-1")],
            [("Content-Type","application/json")],
            [("Content-Type","application/json"),("Transfer-Encoding","gzip")],
            [("Content-Type","application/json"),("Content-Length","10"),("X-Foo","x"*17000)],
        ):
            with self.subTest(headers=str(headers)[:100]):
                response = Response(headers=headers)
                with self.assertRaises(transport.TransportError):
                    self.invoke(transport.BoundedTransport(Exchange([response])))
                self.assertTrue(response.closed)
                self.assertFalse(response.requests)

    def test_declared_oversize_stops_before_body_read(self):
        response = Response(headers=[("Content-Type","application/json"),("Content-Length","20")])
        bounded = transport.BoundedTransport(Exchange([response]), limits=transport.Limits(metadata_bytes=12))
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertFalse(response.requests)
        self.assertTrue(response.closed)

    def test_chunked_size_limit_reads_only_one_rejection_sentinel(self):
        response = Response(b"x"*100, headers=[("Content-Type","application/json"),("Transfer-Encoding","chunked")])
        bounded = transport.BoundedTransport(Exchange([response]), limits=transport.Limits(metadata_bytes=12))
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertEqual(bounded.body_bytes, 13)
        self.assertEqual(response.requests[0][0], 13)
        self.assertTrue(response.closed)

    def test_valid_chunked_and_cumulative_budget(self):
        raw = b'{"ok":true}'
        response = Response(raw, headers=[("Content-Type","application/json"),("Transfer-Encoding","chunked")])
        exchange = Exchange([response, Response(raw)])
        bounded = transport.BoundedTransport(exchange, limits=transport.Limits(total_bytes=len(raw)))
        self.assertEqual(self.invoke(bounded), {"ok": True})
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertEqual(len(exchange.calls), 1)

    def test_truncation_or_overdeclared_body_rejected(self):
        for length in (1, 100):
            response = Response(headers=[("Content-Type","application/json"),("Content-Length",str(length))])
            with self.assertRaises(transport.TransportError):
                self.invoke(transport.BoundedTransport(Exchange([response])))
            self.assertTrue(response.closed)

    def test_strict_json_rejects_duplicate_nan_inf_bad_utf8_array_and_error(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}', b'{"a":"\xff"}',
                    b'[]', b'{"error":{"code":500}}', b'{"a":1} trailing'):
            with self.subTest(raw=raw):
                response = Response(raw)
                with self.assertRaises(transport.TransportError):
                    self.invoke(transport.BoundedTransport(Exchange([response])))
                self.assertTrue(response.closed)

    def test_after_headers_fault_not_retried(self):
        response = Response(failure=TimeoutError("private synthetic message"))
        exchange = Exchange([response, Response()])
        bounded = transport.BoundedTransport(exchange, limits=transport.Limits(retries=1))
        with self.assertRaisesRegex(transport.TransportError, "processing failed"):
            self.invoke(bounded)
        self.assertTrue(response.closed)
        self.assertEqual(len(exchange.calls), 1)

    def test_deadline_before_after_exchange_and_during_read(self):
        clock = Clock()
        exchange = Exchange([], clock=clock)
        bounded = transport.BoundedTransport(exchange, limits=transport.Limits(total_seconds=2), clock=clock)
        clock.now = 2
        with self.assertRaises(transport.TransportError):
            self.invoke(bounded)
        self.assertEqual(exchange.calls, [])
        for exchange_delay, read_delay in ((3, 0), (0, 3)):
            clock = Clock()
            r = Response(clock=clock, delay=read_delay)
            exchange = Exchange([r], clock=clock, delay=exchange_delay)
            bounded = transport.BoundedTransport(exchange, limits=transport.Limits(request_seconds=2), clock=clock)
            with self.assertRaises(transport.TransportError):
                self.invoke(bounded)
            self.assertTrue(r.closed)
            self.assertLessEqual(exchange.calls[0][1], 2)

    def test_idle_phase_overrun_rejected_even_before_overall_deadline(self):
        for exchange_delay, read_delay in ((2, 0), (0, 2)):
            clock = Clock()
            r = Response(clock=clock, delay=read_delay)
            exchange = Exchange([r], clock=clock, delay=exchange_delay)
            bounded = transport.BoundedTransport(exchange, limits=transport.Limits(idle_seconds=1), clock=clock)
            with self.assertRaises(transport.TransportError):
                self.invoke(bounded)
            self.assertTrue(r.closed)

    def test_real_candidate_with_mocked_http_bytes_and_git_staging(self):
        fields = [{"name": n, "type": "esriFieldTypeOID" if n == "OBJECTID" else "esriFieldTypeString"}
                  for n in sorted(candidate.legacy.REQUIRED_FIELDS)]
        layer = {"id": 0, "name": candidate.LAYER_NAME, "type": "Feature Layer",
                 "geometryType": "esriGeometryPolygon", "fields": fields}
        inventory = {"objectIdFieldName": "OBJECTID", "objectIds": [1]}
        batch = {"spatialReference": {"wkid": 3006}, "features": [
            {"attributes": {"OBJECTID": 1, "Uuid": "synthetic-1"}, "geometry": {"rings": []}}]}
        responses = [Response(json.dumps(x).encode()) for x in (layer, inventory, batch, inventory)]
        exchange = Exchange(responses)
        bounded = transport.BoundedTransport(exchange)
        with pub.SyntheticRepository() as repo:
            base = repo.head()
            staged, evidence = candidate.stage_mocked_observation(repo, bounded, observed_at="2026-12-17T10:00:00Z")
            self.assertEqual(repo.head(), base)
            repo.publish(staged)
            self.assertEqual(evidence.request_count, 4)
            self.assertEqual(bounded.attempts, 4)
            self.assertEqual([x[0].method for x in exchange.calls], ["GET", "GET", "POST", "GET"])
            self.assertTrue(all(x.closed for x in responses))

    def test_failed_transport_never_changes_previous_git_ref(self):
        exchange = Exchange([Response(status=503)])
        bounded = transport.BoundedTransport(exchange)
        with pub.SyntheticRepository() as repo:
            base = repo.head()
            with self.assertRaises(transport.TransportError):
                candidate.stage_mocked_observation(repo, bounded, observed_at="2026-12-17T10:00:00Z")
            self.assertEqual(repo.head(), base)


if __name__ == "__main__":
    unittest.main()
