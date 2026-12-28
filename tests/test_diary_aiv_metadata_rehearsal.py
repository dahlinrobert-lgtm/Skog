from dataclasses import replace
import hashlib
import json
import unittest

from scripts.diary_aiv_metadata_rehearsal import (
    BASE, PLAN, LAYER_EXPECTED, PER_RESPONSE, TOTAL_BYTES, TOTAL_MS,
    Chunk, Exchange, rehearse,
)


def raw(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()


def root():
    return {"currentVersion": 11.1, "spatialReference": {"wkid": 3006},
            "layers": [{"id": i, "name": n, "geometryType": g}
                       for i, n, g in LAYER_EXPECTED], "maxRecordCount": 2000}


def layer(i):
    id_, name, geometry = LAYER_EXPECTED[i]
    return {"id": id_, "name": name, "geometryType": geometry,
            "type": "Feature Layer", "spatialReference": {"wkid": 3006},
            "fields": [{"name": "InventedOID", "type": "esriFieldTypeOID"},
                       {"name": "InventedAction", "type": "esriFieldTypeString"}],
            "objectIdField": "InventedOID", "maxRecordCount": 2000, "hasAttachments": False}


def exchange(i, body):
    return Exchange(PLAN[i], PLAN[i].url, 200,
                    (("Content-Type", "application/json"),
                     ("Content-Length", str(len(body)))),
                    10, (Chunk(10, body[:20]), Chunk(10, body[20:])), 10)


def fixtures():
    return tuple(exchange(i, raw(v)) for i, v in enumerate([root(), *(layer(i) for i in range(3))]))


def changed(i, **kwargs):
    f = fixtures()
    return f[:i] + (replace(f[i], **kwargs),) + f[i+1:]


def body_at(i, body):
    f = fixtures()
    return f[:i] + (exchange(i, body),) + f[i+1:]


class AivMetadata(unittest.TestCase):
    def assert_hold(self, replies, reason=None):
        result = rehearse(replies)
        self.assertEqual((result.decision, result.receipts), ("HOLD", ()))
        if reason:
            self.assertEqual(result.reason, reason)
        self.assertFalse(any((result.live_acquisition_allowed, result.source_schema_verified,
                              result.custody_verified, result.publication_allowed)))
        return result

    def test_exact_four_get_plan(self):
        actual = tuple((r.method, r.url) for r in PLAN)
        self.assertEqual(actual, (("GET", BASE + "?f=json"), ("GET", BASE + "/0?f=json"),
                                 ("GET", BASE + "/1?f=json"), ("GET", BASE + "/2?f=json")))
        self.assertTrue(all(r.headers == (("Accept", "application/json"),
                                          ("Accept-Encoding", "identity")) for r in PLAN))

    def test_positive_original_bytes_receipts_no_live_authority(self):
        f = fixtures()
        got = rehearse(f)
        self.assertEqual(got.decision, "SYNTHETIC_PASS")
        self.assertEqual((got.attempts, got.elapsed_ms), (4, 160))
        self.assertEqual(tuple(r.scope for r in got.receipts), ("root", "0", "1", "2"))
        self.assertEqual(got.counted_body_bytes, sum(len(c.data) for x in f for c in x.chunks))
        for r, x in zip(got.receipts, f):
            b = b"".join(c.data for c in x.chunks)
            self.assertEqual((r.size, r.sha256), (len(b), hashlib.sha256(b).hexdigest()))
            self.assertNotIn("raw", vars(r))
        self.assertEqual(got.receipts[2].schema[1:4], (1, "Linje", "esriGeometryPolyline"))
        self.assertFalse(any((got.live_acquisition_allowed, got.source_schema_verified,
                              got.custody_verified, got.publication_allowed)))

    def test_scope_and_order_never_retry(self):
        f = fixtures()
        for bad in (f[:-1], f + (f[0],), f[::-1]):
            self.assert_hold(bad)
        self.assertEqual(self.assert_hold(changed(1, status=503)).attempts, 2)

    def test_request_variants_denied(self):
        for req in (replace(PLAN[0], method="POST"), replace(PLAN[0], url=BASE + "/query?f=json"),
                    replace(PLAN[0], url=BASE + "?f=json&returnCountOnly=true"),
                    replace(PLAN[0], url=BASE.replace("https:", "http:") + "?f=json"),
                    replace(PLAN[0], headers=(("Authorization", "synthetic"),))):
            self.assertEqual(self.assert_hold(changed(0, request=req), "request_identity").attempts, 0)

    def test_wrong_response_url_and_status(self):
        self.assert_hold(changed(0, response_url=BASE + "/0?f=json"), "response_url")
        for status in (301, 302, 401, 403, 429, 500, True):
            self.assert_hold(changed(0, status=status), "http_status")

    def test_header_rejections(self):
        for headers in ((("Content-Type", "text/html"),),
                        (("Content-Type", "application/json"), ("content-type", "application/json")),
                        (("Content-Type", "application/json"), ("Location", "synthetic")),
                        (("Content-Type", "application/json"), ("Content-Encoding", "gzip")),
                        (("Content-Type", "application/json"), ("Content-Length", "-1")),
                        (("Content-Type", "application/json"), ("Content-Length", "01"))):
            self.assert_hold(changed(0, headers=headers))

    def test_missing_optional_length_and_charset(self):
        result = rehearse(changed(0, headers=(("Content-Type", "application/json; charset=utf-8"),)))
        self.assertEqual(result.decision, "SYNTHETIC_PASS")

    def test_declared_cap_before_body(self):
        result = self.assert_hold(changed(0, headers=(("Content-Type", "application/json"),
                                        ("Content-Length", str(PER_RESPONSE + 1)))),
                                  "declared_body_cap")
        self.assertEqual(result.counted_body_bytes, 0)

    def test_observed_cap_before_copy_no_partial_receipt(self):
        result = self.assert_hold(changed(2, headers=(("Content-Type", "application/json"),),
                                         chunks=(Chunk(0, b"x" * PER_RESPONSE), Chunk(0, b"x"))),
                                  "observed_body_cap")
        self.assertEqual(result.attempts, 3)
        self.assertGreater(result.counted_body_bytes, PER_RESPONSE)

    def test_exact_aggregate_and_per_response_boundary(self):
        padded = tuple(exchange(i, raw(v).ljust(PER_RESPONSE, b" "))
                       for i, v in enumerate([root(), *(layer(i) for i in range(3))]))
        got = rehearse(padded)
        self.assertEqual((got.decision, got.counted_body_bytes), ("SYNTHETIC_PASS", TOTAL_BYTES))
        self.assertTrue(all(r.size == PER_RESPONSE for r in got.receipts))

    def test_time_boundaries_and_negative_or_boolean_delays(self):
        f = fixtures()
        exact = f[:-1] + (replace(f[-1], eof_delay_ms=TOTAL_MS - 150),)
        self.assertEqual(rehearse(exact).elapsed_ms, TOTAL_MS)
        self.assertEqual(rehearse(exact).decision, "SYNTHETIC_PASS")
        self.assert_hold(f[:-1] + (replace(f[-1], eof_delay_ms=TOTAL_MS - 149),), "deadline")
        for delay in (-1, True, TOTAL_MS+1):
            self.assert_hold(changed(0, header_delay_ms=delay))
        self.assert_hold(changed(2, chunks=(Chunk(TOTAL_MS, b"{}"),)), "deadline")

    def test_incomplete_and_wrong_length(self):
        self.assert_hold(changed(2, eof=False), "incomplete_body")
        self.assert_hold(changed(0, headers=(("Content-Type", "application/json"),
                                             ("Content-Length", "1"))), "content_length_mismatch")
        self.assert_hold(changed(0, chunks=(Chunk(0, b""),) * 4097), "chunk_count")

    def test_json_duplicate_nonfinite_error_and_invalid_encoding(self):
        for b in (b'{"layers":[],"layers":[]}', b'{"a":NaN}', b'{"error":{"code":403}}',
                  b'\xff', b'{}{}', b'[]', b'{"a":' + b'['*2000 + b']'*2000 + b'}'):
            self.assert_hold(body_at(0, b))

    def test_root_wrong_layer_set_id_name_crs_version(self):
        base = root()
        variants = [dict(base, layers=base["layers"][:-1]),
                    dict(base, layers=base["layers"][::-1]),
                    dict(base, spatialReference={"wkid": 4326}),
                    dict(base, currentVersion=True)]
        for v in variants:
            self.assert_hold(body_at(0, raw(v)))

    def test_layer_schema_identity_geometry_oid_fields(self):
        base = layer(0)
        for v in (dict(base, id=True), dict(base, id=1), dict(base, name="Linje"),
                  dict(base, geometryType="esriGeometryPolygon"),
                  dict(base, spatialReference={"wkid": 4326}),
                  dict(base, objectIdField="Absent"), dict(base, maxRecordCount=True),
                  dict(base, fields=base["fields"] + [{"name":"inventedoid","type":"esriFieldTypeString"}]),
                  dict(base, fields=base["fields"] + [{"name":"Unknown","type":"unknown"}])):
            self.assert_hold(body_at(1, raw(v)))

    def test_actual_features_coordinates_or_extra_schema_not_accepted(self):
        for key in ("features", "geometry", "coordinates", "records", "count", "attachments", "unknown"):
            self.assert_hold(body_at(2, raw(dict(layer(1), **{key: []}))), "schema_unknown_or_missing")
        v = layer(1)
        v["fields"][0]["attributes"] = {"x": 1}
        self.assert_hold(body_at(2, raw(v)), "schema_unknown_or_missing")

    def test_last_layer_failure_quarantines_all_prior_receipts(self):
        r = self.assert_hold(body_at(3, b"{}"))
        self.assertEqual(r.attempts, 4)
        self.assertGreater(r.counted_body_bytes, 0)


if __name__ == "__main__":
    unittest.main()
