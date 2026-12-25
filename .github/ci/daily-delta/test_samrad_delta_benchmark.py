import copy
import unittest

from samrad_delta_benchmark import benchmark, dump, split, sha, identity_census


def observation(rows, scope="a"):
    return {"schema_version": 1, "source_id": "skogsstyrelsen.samrad",
            "status": "success", "scope_hash": scope,
            "layers": {name: {"status": "success", "features": rows if name == "areas" else []}
                       for name in ("points", "lines", "areas")}}


def feature(i, value, geometry=None):
    return {"id": i, "geometry": geometry or {"type": "Point", "coordinates": [i, i]},
            "properties": {"value": value}}


def entries(values):
    return [(f"fixture-{i}", dump(value), 1, sha(dump(value)))
            for i, value in enumerate(values)]


class BenchmarkTests(unittest.TestCase):
    def test_change_add_remove_reorder_geometry_reuse(self):
        a,b,c = feature(1,"a"),feature(2,"b"),feature(3,"c")
        changed = copy.deepcopy(a)
        changed["properties"]["value"] = "new"
        xs = entries([observation([a,b]),observation([b,changed,c]),
                      observation([c,changed]),observation([changed,c])])
        for pooled in (False,True):
            result = benchmark(xs, 2, pooled)
            self.assertEqual(result["reconstructed"], 4)
            self.assertEqual(result["checkpoints"], 2)
            self.assertEqual(result["adjacent_feature_counts"], {"added": 1, "removed": 1, "changed": 1, "unchanged": 5})
            self.assertEqual(result["unique_geometries"], 3 if pooled else None)

    def test_return_and_geometry_change(self):
        old = feature(1,"a")
        new = feature(1,"a", {"type": "Point", "coordinates": [8, 9]})
        xs = entries([observation([old]), observation([]),
                      observation([old]), observation([new])])
        r = benchmark(xs, 15, True)
        self.assertEqual(r["reconstructed"], 4)
        self.assertEqual(r["unique_geometries"], 2)
        self.assertEqual(r["adjacent_feature_counts"], {"added": 1, "removed": 1, "changed": 1, "unchanged": 0})

    def test_uuid_diagnostic_separates_oid_churn(self):
        a,b = feature(1,"a"),feature(2,"a", {"type":"Point","coordinates":[1,1]})
        for row in (a,b):
            row["properties"]["UUID"] = "synthetic-uuid"
            row["properties"]["ObjectId"] = row["id"]
        result = identity_census(entries([observation([a]),observation([b])]))
        self.assertEqual(result["unique_layer_uuid"], 1)
        self.assertEqual(result["counts"]["oid_changed_on_uuid"], 1)
        self.assertEqual(result["counts"]["geometry_changed_on_uuid"], 0)
        self.assertEqual(result["counts"]["non_oid_properties_changed_on_uuid"], 0)
        with self.assertRaises(ValueError):
            identity_census(entries([observation([a,b])]))

    def test_scope_transition_no_inferred_changes(self):
        xs = entries([observation([feature(1,"a")]), observation([], "b")])
        r = benchmark(xs, 15, False)
        self.assertEqual(r["checkpoints"], 2)
        self.assertEqual(r["adjacent_feature_counts"], {"scope_transitions": 1})

    def test_ambiguous_feature_ids(self):
        with self.assertRaises(ValueError):
            split(dump(observation([feature(1,"a"),feature("1","b")])))

    def test_exact_input_roundtrip_and_duplicate_keys(self):
        raw = dump(observation([]))
        for bad in (raw+b" ", raw.replace(b'"status":"success"', b'"status":"success","status":"success"',1)):
            with self.assertRaises(ValueError):
                split(bad)

    def test_failed_or_wrong_source_not_admitted(self):
        for key,value in (("status","failed"),("source_id","other")):
            x = observation([])
            x[key] = value
            with self.assertRaises(ValueError):
                split(dump(x))


if __name__ == "__main__":
    unittest.main()
