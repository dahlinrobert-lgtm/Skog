import copy
import unittest

from scripts.monitor_national import BASE_URL, canonical_hash
from scripts.national_archive_record_normalizer import normalize_restored_records


def feature(i=1):
    return {"type": "Feature", "id": i,
            "properties": {"OBJECTID": i, "Beteckn": "synthetic", "Avvdatum": 123, "Inkomdatum": 456},
            "geometry": {"type": "Polygon", "coordinates": [[[1, 1], [1, 2], [2, 1], [1, 1]]]}}


def fixture(*features):
    captured = "2026-12-02T18:07:27.261546Z"
    state = {"checked_at": captured, "source": BASE_URL, "cutting_notifications": {
        "status": "ok", "url": BASE_URL,
        "query_scope": {"where": "1=1", "coverage": "entire source layer; no spatial filter"},
        "count": len(features), "features": list(features)}}
    report = {"status": "complete", "read_only": True, "source_archive_modified": False,
              "customer_publication": False, "azure_writes": 0, "network_requests": 0,
              "source_snapshot_id": "20261202T180727Z", "source_captured_at_utc": captured,
              "source_archive_path": "data/national/snapshots/20261202T180727Z.json.gz",
              "record_count": len(features), "canonical_sha256": canonical_hash(state)}
    return state, report


class NationalArchiveRecordNormalizerTests(unittest.TestCase):
    def test_hash_exact_producer_and_no_payload_or_inferred_dates(self):
        f = feature()
        state, report = fixture(f)
        before = copy.deepcopy(state)
        self.assertEqual(normalize_restored_records(state, report), [{
            "source_id": "1", "content_hash": canonical_hash(f),
            "source_event_at": None, "source_published_at": None}])
        self.assertEqual(state, before)

    def test_stable_order_and_hash(self):
        a,b = feature(1),feature(2)
        self.assertEqual(normalize_restored_records(*fixture(a,b)),
                         normalize_restored_records(*fixture(b,a)))
        shuffled = dict(reversed(list(a.items())))
        self.assertEqual(normalize_restored_records(*fixture(a)),
                         normalize_restored_records(*fixture(shuffled)))

    def test_geometry_and_property_changes_affect_hash_not_identity(self):
        original = feature()
        baseline = normalize_restored_records(*fixture(original))[0]
        for field in ("geometry", "properties"):
            f = copy.deepcopy(original)
            if field == "geometry":
                f[field]["coordinates"][0][1] = [1, 3]
            else:
                f[field]["Beteckn"] = "changed"
            r = normalize_restored_records(*fixture(f))[0]
            self.assertEqual(r["source_id"], baseline["source_id"])
            self.assertNotEqual(r["content_hash"], baseline["content_hash"])

    def test_accepts_single_explicit_object_id(self):
        for remove in ("id", "OBJECTID"):
            f=feature()
            if remove=="id":
                del f["id"]
            else:
                del f["properties"]["OBJECTID"]
            self.assertEqual(normalize_restored_records(*fixture(f))[0]["source_id"], "1")

    def test_missing_conflicting_or_noncanonical_id_rejected(self):
        mutations = [lambda f: f["properties"].update(OBJECTID=2),
                     lambda f: (f.pop("id"), f["properties"].pop("OBJECTID")),
                     lambda f: f.update(id=True), lambda f: f.update(id="01"),
                     lambda f: f.update(id=0), lambda f: f.update(id=1.0),
                     lambda f: f.update(id=None)]
        for mutate in mutations:
            f=feature()
            mutate(f)
            with self.subTest(f=f), self.assertRaises(ValueError):
                normalize_restored_records(*fixture(f))

    def test_duplicate_rejected_no_partial_output(self):
        with self.assertRaisesRegex(ValueError, "duplicate_object_identity"):
            normalize_restored_records(*fixture(feature(),feature()))

    def test_bad_shape_and_nonfinite_rejected(self):
        for patch in ({"geometry": None}, {"type": "other"}, {"properties": None},
                      {"geometry": {"type":"Point", "coordinates":[1,2]}},
                      {"geometry":{"type":"Polygon", "coordinates":[]}}):
            f=feature()
            f.update(patch)
            with self.assertRaises(ValueError):
                normalize_restored_records(*fixture(f))
        f=feature()
        f["properties"]["bad"]=float("nan")
        with self.assertRaises(ValueError):
            normalize_restored_records(*fixture(f))

    def test_exact_hash_binding(self):
        state, report=fixture(feature())
        state["cutting_notifications"]["features"][0]["properties"]["Beteckn"]="tampered"
        with self.assertRaisesRegex(ValueError,"restored_state_hash_mismatch"):
            normalize_restored_records(state,report)

    def test_receipt_identity_count_scope_and_safety(self):
        for patch in ({"status":"partial"},{"record_count":2},{"record_count":True},
                      {"source_snapshot_id":"20261203T180727Z"},
                      {"source_archive_path":"other"},{"source_captured_at_utc":"2026-02-30T00:00:00Z"},
                      {"read_only":False},{"source_archive_modified":True},
                      {"customer_publication":True},{"azure_writes":1},{"network_requests":False}):
            state, report=fixture(feature())
            report.update(patch)
            with self.assertRaises(ValueError):
                normalize_restored_records(state,report)
        state,report=fixture(feature())
        state["source"]="https://example.invalid"
        report["canonical_sha256"]=canonical_hash(state)
        with self.assertRaisesRegex(ValueError,"restored_state_scope_or_count_mismatch"):
            normalize_restored_records(state,report)

    def test_zero_snapshot_not_promoted(self):
        with self.assertRaises(ValueError):
            normalize_restored_records(*fixture())


if __name__ == "__main__":
    unittest.main()
