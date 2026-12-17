"""Synthetic ArcGIS response sequences; no authority or remote Git access."""
import json
import unittest
from unittest.mock import patch

from scripts import rewetting_collection_candidate as candidate
from scripts import rewetting_publication_contract as contract
from scripts import rewetting_synthetic_publication as pub

T1 = "2026-12-17T10:00:00+00:00"
T2 = "2026-12-18T10:00:00+00:00"


def feature(oid, uuid):
    return {"attributes": {"OBJECTID": oid, "Uuid": uuid}, "geometry": {"rings": []}}


def metadata():
    return {"id": 0, "name": candidate.LAYER_NAME, "type": "Feature Layer",
            "geometryType": "esriGeometryPolygon",
            "fields": [{"name": name, "type": "esriFieldTypeOID" if name == "OBJECTID"
                        else "esriFieldTypeString"} for name in sorted(candidate.legacy.REQUIRED_FIELDS)]}


def inventory(ids):
    return {"objectIdFieldName": "OBJECTID", "objectIds": ids}


def batch(rows):
    return {"spatialReference": {"wkid": 3006}, "features": rows}


class Transport:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def __call__(self, url, params):
        self.calls.append((url, params))
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


def sequence(ids=(1, 2), after=None):
    rows = [feature(i, str(i)) for i in ids]
    return [metadata(), inventory(list(ids)), batch(rows),
            inventory(list(ids) if after is None else after)]


class AcquisitionCandidateTests(unittest.TestCase):
    def setUp(self):
        for name in ("request_json", "request_post_json", "fetch_features", "query_endpoint"):
            guard = patch.object(candidate.legacy, name, side_effect=AssertionError("Live access forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def test_exact_layer_two_inventories_and_bounded_batches(self):
        transport = Transport([metadata(), inventory([3, 1, 2]),
                               batch([feature(2, "B"), feature(1, "A")]),
                               batch([feature(3, "C")]), inventory([2, 1, 3])])
        result = candidate.collect_candidate(transport, batch_size=2)
        self.assertEqual(result.before_ids, [1, 2, 3])
        self.assertEqual(result.after_ids, [1, 2, 3])
        self.assertEqual(result.request_count, 5)
        self.assertEqual(result.layer_name, candidate.LAYER_NAME)
        self.assertEqual([x["attributes"]["OBJECTID"] for x in result.features], [1, 2, 3])
        self.assertEqual(transport.calls[0], (contract.LAYER_URL, {"f": "pjson"}))
        self.assertTrue(all(u == contract.QUERY_URL for u, _ in transport.calls[1:]))
        self.assertEqual(transport.calls[1], transport.calls[-1])
        self.assertEqual(transport.calls[1][1]["where"], "1=1")
        self.assertNotIn("geometry", transport.calls[1][1])
        self.assertEqual([p["objectIds"] for _, p in transport.calls[2:-1]], ["1,2", "3"])
        self.assertTrue(all(p["outSR"] == "3006" for _, p in transport.calls[2:-1]))

    def test_layer_identity_fail_closed_before_id_requests(self):
        for overrides in ({"id": True}, {"name": "other"}, {"geometryType": "point"},
                          {"fields": []}, {"id": 1}, {"type": "Table"}):
            with self.subTest(overrides=overrides):
                transport = Transport([{**metadata(), **overrides}])
                with self.assertRaises(ValueError):
                    candidate.collect_candidate(transport)
                self.assertEqual(len(transport.calls), 1)

    def test_bad_inventory_stops_before_batch(self):
        for value in (inventory([]), inventory([1, 1]), inventory([True]),
                      inventory([0]), inventory(["1"]), inventory(list(range(1, 10002))),
                      {"objectIds": [1]}, {"error": {}},
                      {**inventory([1]), "exceededTransferLimit": True}):
            with self.subTest(value=str(value)[:80]):
                transport = Transport([metadata(), value])
                with self.assertRaises(ValueError):
                    candidate.collect_candidate(transport)
                self.assertEqual(len(transport.calls), 2)

    def test_request_budget_rejects_before_feature_calls(self):
        transport = Transport([metadata(), inventory(list(range(1, 22)))])
        with self.assertRaises(ValueError):
            candidate.collect_candidate(transport, batch_size=1)
        self.assertEqual(len(transport.calls), 2)
        for size in (0, 501, True):
            with self.assertRaises(ValueError):
                candidate.collect_candidate(Transport([]), batch_size=size)

    def test_maximum_permitted_batch_count_uses_exactly_23_calls(self):
        ids = list(range(1, 21))
        transport = Transport([metadata(), inventory(ids),
                               *[batch([feature(i, str(i))]) for i in ids], inventory(ids)])
        result = candidate.collect_candidate(transport, batch_size=1)
        self.assertEqual(result.request_count, 23)
        self.assertEqual(len(result.features), 20)
        self.assertEqual(len(transport.calls), 23)

    def test_bad_batch_never_reaches_after_inventory(self):
        good = batch([feature(1, "A"), feature(2, "B")])
        for bad in (batch([feature(1, "A")]), batch([feature(1, "A"), feature(3, "B")]),
                    batch([feature(1, "A"), feature(1, "B")]),
                    batch([feature(1, "A"), feature(2, "{a}")]),
                    {**good, "spatialReference": {"wkid": 4326}},
                    {**good, "spatialReference": None},
                    {**good, "exceededTransferLimit": True}, {"error": {"code": 500}}):
            with self.subTest(bad=str(bad)[:70]):
                transport = Transport([metadata(), inventory([1, 2]), bad])
                with self.assertRaises(ValueError):
                    candidate.collect_candidate(transport)
                self.assertEqual(len(transport.calls), 3)

    def test_cross_batch_uuid_collision_stops(self):
        transport = Transport([metadata(), inventory([1, 2]), batch([feature(1, "A")]),
                               batch([feature(2, "{a}")])])
        with self.assertRaises(ValueError):
            candidate.collect_candidate(transport, batch_size=1)
        self.assertEqual(len(transport.calls), 4)

    def test_final_inventory_drift_duplicate_or_empty_rejected(self):
        for after in ([1], [1, 3], [1, 2, 2], []):
            with self.subTest(after=after):
                transport = Transport(sequence(after=after))
                with self.assertRaises(ValueError):
                    candidate.collect_candidate(transport)
                self.assertEqual(len(transport.calls), 4)

    def test_transport_failure_has_no_retry_or_fallback(self):
        transport = Transport([metadata(), inventory([1, 2]), TimeoutError("synthetic")])
        with self.assertRaises(TimeoutError):
            candidate.collect_candidate(transport)
        self.assertEqual(len(transport.calls), 3)
        self.assertTrue(all(url in (contract.LAYER_URL, contract.QUERY_URL) for url, _ in transport.calls))

    def test_complete_acquisition_stages_and_publishes_only_in_synthetic_repo(self):
        with pub.SyntheticRepository() as repo:
            base = repo.head()
            staged, evidence = candidate.stage_mocked_observation(repo, Transport(sequence()), observed_at=T1)
            self.assertEqual(repo.head(), base)
            self.assertEqual(evidence.request_count, 4)
            commit = repo.publish(staged)
            report = json.loads(repo.files_at(commit)[contract.REPORT])
            self.assertEqual(report["layer_name"], candidate.LAYER_NAME)
            self.assertEqual(report["completeness"]["expected_ids"], 2)
            self.assertEqual(report["change_counts"]["history_events_written"], 0)
            pending, _ = candidate.stage_mocked_observation(repo, Transport(sequence()), observed_at=T2)
            next_commit = repo.publish(pending)
            self.assertEqual(repo.files_at(commit)[contract.SNAPSHOT],
                             repo.files_at(next_commit)[contract.SNAPSHOT])

    def test_failed_acquisition_cannot_stage_or_modify_published_generation(self):
        with pub.SyntheticRepository() as repo:
            staged, _ = candidate.stage_mocked_observation(repo, Transport(sequence()), observed_at=T1)
            head = repo.publish(staged)
            before = repo.files_at(head)
            with self.assertRaises(ValueError):
                candidate.stage_mocked_observation(repo, Transport(sequence(after=[1])), observed_at=T2)
            self.assertEqual(repo.head(), head)
            self.assertEqual(repo.files_at(head), before)
        with self.assertRaises(ValueError):
            candidate.stage_mocked_observation(object(), Transport([]), observed_at=T1)


if __name__ == "__main__":
    unittest.main()
