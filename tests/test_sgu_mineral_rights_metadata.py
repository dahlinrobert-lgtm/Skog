import io
import json
import unittest
from unittest.mock import Mock

from scripts import sgu_mineral_rights_metadata as m


def fixture(index):
    if index == 0:
        return {"links": [{"href": "https://not-followed.invalid/items", "rel": "data"}]}
    if index == 1:
        return {"collections": [{"id": name} for name in m.COLLECTIONS]}
    if index == 2:
        return {"conformsTo": [m.CORE]}
    return {"type": "object", "properties": {
        "permitid": {"type": "string"},
        **{key: {"type": "string", "format": "date"} for key in m.DATES[index - 3]},
        "owners": {"type": "string", "description": "DO_NOT_LOG"},
    }}


class FakeResponse:
    def __init__(self, body, status=200, headers=None):
        self.body = io.BytesIO(body)
        self.status = status
        self.headers = {"Content-Type": "application/json"} if headers is None else headers
        self.read_bytes = 0

    def getheader(self, name, default=None):
        return self.headers.get(name, default)

    def read1(self, size):
        chunk = self.body.read(size)
        self.read_bytes += len(chunk)
        return chunk


class MetadataTest(unittest.TestCase):
    def one(self, index, response, clock=lambda: 0):
        conn = Mock()
        conn.getresponse.return_value = response
        conn.sock = None
        factory = Mock(return_value=conn)
        result = m.fetch(index, 240, connection_factory=factory, clock=clock)
        self.assertEqual(factory.call_args.args, (m.HOST, 443))
        self.assertEqual(conn.request.call_count, 1)
        self.assertEqual(conn.request.call_args.args, ("GET", m.PATHS[index]))
        conn.close.assert_called_once()
        return result

    def test_exact_paths(self):
        self.assertEqual(len(set(m.PATHS)), 7)
        self.assertTrue(all(path.startswith(m.ROOT) for path in m.PATHS))
        self.assertFalse(any("/items" in path or "?" in path for path in m.PATHS))

    def test_all_shapes_and_sanitization(self):
        for index in range(7):
            with self.subTest(index=index):
                r = self.one(index, FakeResponse(json.dumps(fixture(index)).encode()))
                self.assertEqual(r["result"], "PASS")
                self.assertNotIn("DO_NOT_LOG", str(r))
                self.assertNotIn("not-followed", str(r))

    def test_redirect_and_http_failure_no_body(self):
        for status in (301, 302, 307, 401, 403, 429, 500):
            res = FakeResponse(b"private", status=status)
            self.assertEqual(self.one(0, res)["result"], "HOLD")
            self.assertEqual(res.read_bytes, 0)

    def test_unexpected_content_type_and_encoding(self):
        for headers in ({"Content-Type": "text/html"},
                        {"Content-Type": "application/json", "Content-Encoding": "gzip"}):
            res = FakeResponse(b"private", headers=headers)
            self.assertEqual(self.one(0, res)["result"], "HOLD")
            self.assertEqual(res.read_bytes, 0)

    def test_cap_known_and_unknown(self):
        for headers in ({"Content-Type": "application/json", "Content-Length": str(m.CAP)},
                        {"Content-Type": "application/json"}):
            res = FakeResponse(b"x" * (m.CAP + 1), headers=headers)
            self.assertEqual(self.one(0, res)["reason"], "body_cap")
            self.assertLessEqual(res.read_bytes, m.CAP)

    def test_invalid_length(self):
        for length in ("-1", "abc", "100"):
            res = FakeResponse(b"{}", headers={"Content-Type": "application/json", "Content-Length": length})
            self.assertEqual(self.one(0, res)["result"], "HOLD")

    def test_malformed_and_duplicate_json(self):
        for body in (b"{", b'{"a":1,"a":2}', b'{"a":NaN}', b"\xff", b"[]"):
            self.assertEqual(self.one(0, FakeResponse(body))["result"], "HOLD")

    def test_wrong_schema_and_feature_payload(self):
        for index, value in ((0, {"type": "FeatureCollection", "features": []}),
                             (1, {"collections": []}), (2, {"conformsTo": []}),
                             (3, {"type": "object", "properties": {}})):
            self.assertEqual(self.one(index, FakeResponse(json.dumps(value).encode()))["result"], "HOLD")

    def test_bad_date_encoding(self):
        data = fixture(4)
        data["properties"]["validto"]["format"] = "unknown"
        self.assertEqual(self.one(4, FakeResponse(json.dumps(data).encode()))["reason"], "required_date_format")

    def test_stop_first_failure_no_retry(self):
        runner = Mock(side_effect=[{"result": "PASS"}, {"result": "HOLD"}])
        result = m.probe(fetcher=runner, clock=lambda: 0)
        self.assertEqual(result["result"], "HOLD")
        self.assertEqual([x.args[0] for x in runner.call_args_list], [0, 1])

    def test_all_seven_only(self):
        runner = Mock(return_value={"result": "PASS"})
        result = m.probe(fetcher=runner, clock=lambda: 0)
        self.assertEqual(result["result"], "PASS")
        self.assertFalse(result["source_activation"])
        self.assertEqual(runner.call_count, 7)

    def test_deadline_before_request(self):
        factory = Mock()
        with self.assertRaises(m.Stop):
            m.fetch(0, 0, connection_factory=factory, clock=lambda: 0)
        factory.assert_not_called()

    def test_deadline_between_requests(self):
        runner = Mock(return_value={"result": "PASS"})
        times = iter((0, 1, 240))
        self.assertEqual(m.probe(fetcher=runner, clock=lambda: next(times))["result"], "HOLD")
        self.assertEqual(runner.call_count, 1)

    def test_connection_failure_is_sanitized(self):
        factory = Mock(side_effect=OSError("PRIVATE_ERROR"))
        r = m.fetch(0, 240, connection_factory=factory, clock=lambda: 0)
        self.assertEqual(r, {"result": "HOLD", "reason": "transport_or_json"})
        factory.assert_called_once()

    def test_invalid_index_no_network(self):
        factory = Mock()
        for index in (-1, 7, True, "0"):
            with self.assertRaises(m.Stop):
                m.fetch(index, 240, connection_factory=factory, clock=lambda: 0)
        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
