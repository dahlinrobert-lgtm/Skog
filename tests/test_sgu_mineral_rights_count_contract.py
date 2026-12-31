import json
import unittest

from scripts.sgu_mineral_rights_count_contract import (
    COLLECTIONS, MAX_COUNT, MAX_FIXTURE_BYTES, rehearse,
)


def body(**changes):
    value = dict(type="FeatureCollection", features=[], numberMatched=17,
                 numberReturned=0)
    value.update(changes)
    return json.dumps(value).encode()


def rows():
    return [(name, 200, True, body(numberMatched=i))
            for i, name in enumerate(COLLECTIONS)]


class CountContractTest(unittest.TestCase):
    def assert_hold(self, data, **kwargs):
        result = rehearse(data, **kwargs)
        self.assertEqual(result, dict(result="HOLD", counts=None,
                                     source_activation=False, live_authorized=False))

    def test_exact_four_counts_including_zero(self):
        result = rehearse(rows(), synthetic_scope_bound=True)
        self.assertEqual(result["result"], "SYNTHETIC_PASS")
        self.assertEqual(result["counts"], dict(zip(COLLECTIONS, range(4))))
        self.assertFalse(result["source_activation"])
        self.assertFalse(result["live_authorized"])
        self.assertNotIn("total", result)

    def test_unbound_scope(self):
        for flag in (False, None, 1, "true"):
            self.assert_hold(rows(), synthetic_scope_bound=flag)

    def test_partial_duplicate_reordered_extra(self):
        good = rows()
        for bad in (good[:3], good + good[:1], good[::-1],
                    good[:3] + good[:1], tuple(good)):
            self.assert_hold(bad, synthetic_scope_bound=True)

    def test_http_and_completeness(self):
        good = rows()
        for status, complete in ((206, True), (302, True), (500, True),
                                 (200, False), (200, 1), ("200", True)):
            bad = good[:3] + [(COLLECTIONS[3], status, complete, body())]
            self.assert_hold(bad, synthetic_scope_bound=True)

    def test_body_rejections(self):
        mutations = [
            body(features=[{"type": "Feature"}]), body(numberReturned=1),
            body(numberReturned=False), body(numberMatched=True),
            body(numberMatched=-1), body(numberMatched=None),
            body(numberMatched=1.5), body(numberMatched="4"),
            body(numberMatched=MAX_COUNT + 1), body(numberMatched=float("nan")),
            body(type="Other"), body(links=[{"rel": "next"}]),
            b'{"type":"FeatureCollection","features":[],"numberReturned":0}',
            b'{"type":"FeatureCollection","features":[],"numberReturned":0,"numberMatched":0,"numberMatched":1}',
            b"<html>", b"\xff", b"", b" " * (MAX_FIXTURE_BYTES + 1),
            "not bytes", b"[]" ,
        ]
        for payload in mutations:
            with self.subTest(payload=repr(payload)[:120]):
                self.assert_hold(rows()[:3] + [(COLLECTIONS[3], 200, True, payload)],
                                 synthetic_scope_bound=True)

    def test_no_partial_output_from_late_failure(self):
        bad = rows()
        bad[-1] = (COLLECTIONS[-1], 200, True, body(numberMatched=None))
        self.assert_hold(bad, synthetic_scope_bound=True)

    def test_count_bound(self):
        data = rows()
        data[-1] = (COLLECTIONS[-1], 200, True, body(numberMatched=MAX_COUNT))
        self.assertEqual(rehearse(data, synthetic_scope_bound=True)["counts"][COLLECTIONS[-1]],
                         MAX_COUNT)
