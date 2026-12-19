import copy
import json
import unittest

from scripts.monitor_national import canonical_hash
from scripts.national_archive_record_census import census_restored_records
from test_national_archive_record_normalizer import feature, fixture


def census(*features, max_records=100, max_positions=1000):
    return census_restored_records(*fixture(*features),
                                   max_records=max_records, max_positions=max_positions)


class CensusTests(unittest.TestCase):
    def test_complete_but_hold_and_no_raw_values(self):
        f = feature(987654321)
        f["properties"]["Beteckn"] = "PRIVATE-SYNTHETIC"
        state, report = fixture(f)
        before = copy.deepcopy(state)
        r = census_restored_records(state, report, max_records=1, max_positions=4)
        self.assertEqual(state, before)
        self.assertEqual(r["status"], "complete")
        self.assertEqual(r["state_sha256"], report["canonical_sha256"])
        self.assertEqual(r["record_count"], 1)
        self.assertEqual(r["identity"]["both_agree"], 1)
        self.assertEqual(r["geometry_structure"]["polygon_structural_ok"], 1)
        self.assertEqual(r["visited_positions"], 4)
        self.assertEqual(r["disposition"], "hold")
        for field in ("topology", "date_semantics", "cross_snapshot_identity", "customer_visibility"):
            self.assertEqual(r[field], "not_assessed")
        self.assertIsNone(r["rights_evidence_ref"])
        self.assertNotIn("PRIVATE-SYNTHETIC", json.dumps(r))
        self.assertNotIn("987654321", json.dumps(r))

    def test_identity_census_includes_duplicates_and_fallback(self):
        a,b,c,d,e,f,g,h = [feature(i) for i in (1,1,2,3,4,5,6,7)]
        c.pop("id")
        d["properties"].pop("OBJECTID")
        e["properties"]["OBJECTID"] = 9
        f["id"] = "05"
        g.pop("id")
        g["properties"].pop("OBJECTID")
        h.pop("id")
        h["properties"].clear()
        r = census(a,b,c,d,e,f,g,h)
        self.assertEqual(r["identity"], {"both_agree":2,"id_only":1,"objectid_only":1,
                         "missing":1,"fallback_only":1,"invalid":1,"conflict":1,"producer_mismatch":0})
        self.assertEqual(r["duplicate_id_groups"], 1)
        self.assertEqual(r["duplicate_extra_records"], 1)
        self.assertEqual(sum(r["identity"].values()), 8)

    def test_duplicate_group_counts_excess_not_all_members(self):
        r = census(feature(1), feature(1), feature(1), feature(2), feature(2))
        self.assertEqual((r["duplicate_id_groups"], r["duplicate_extra_records"]), (2,3))

    def test_unsupported_format_and_invalid_properties_not_silently_normalized(self):
        r = census(None, {"attributes":{"OBJECTID":1},"geometry":{"rings":[]}},
                   {"type":"Feature","id":2,"properties":[],"geometry":None})
        self.assertEqual(r["format"], {"geojson_feature":1,"arcgis_candidate":1,"other":1})
        self.assertEqual(r["malformed_properties"], 3)
        self.assertEqual(r["geometry_structure"]["missing"], 2)
        self.assertEqual(r["geometry_structure"]["unsupported"], 1)
        self.assertEqual(r["disposition"], "hold")

    def test_structure_ranges_and_no_topology_claim(self):
        fixtures = []
        for i,coords in enumerate((
            [[[1,1],[1,2],[2,1],[1,1]]],
            [[[1,1],[1,2],[2,1],[2,2]]],
            [[[1,1],[1,2],[1,1],[1,1]]],
            [[[181,1],[181,2],[182,1],[181,1]]],
            [[[1,1,0],[1,2],[2,1],[1,1]]],
            [[[True,1],[1,2],[2,1],[True,1]]],
            [[[1,1],[2,2],[1,2],[2,1],[1,1]]], # bow tie: structural only
            []
        ), 1):
            f=feature(i)
            f["geometry"]["coordinates"]=coords
            fixtures.append(f)
        r = census(*fixtures)
        self.assertEqual(r["geometry_structure"]["polygon_structural_ok"], 2)
        self.assertEqual(r["geometry_structure"]["invalid_structure"], 5)
        self.assertEqual(r["geometry_structure"]["out_of_range"], 1)
        self.assertEqual(r["topology"], "not_assessed")
        self.assertEqual(r["disposition"], "hold")

    def test_multipolygon_and_crs_declarations_are_not_proof(self):
        f = feature()
        f["geometry"] = {"type":"MultiPolygon","coordinates":[f["geometry"]["coordinates"]],
                         "spatialReference":{"wkid":3006}}
        state, report = fixture(f)
        state["crs"] = {"name":"synthetic"}
        report["canonical_sha256"] = canonical_hash(state)
        r = census_restored_records(state,report,max_records=1,max_positions=4)
        self.assertEqual(r["geometry_structure"]["multipolygon_structural_ok"],1)
        self.assertEqual(r["crs"]["records_with_declaration"],1)
        self.assertTrue(r["crs"]["state_or_collection_declaration_present"])
        self.assertEqual(r["crs"]["assessment"],"not_assessed")

    def test_date_representation_not_semantics(self):
        vals = [None,True,123,1.5,"","2026-12-02","2026-12-02T18:07:27Z",
                "2026-02-30","2026-12-02T18:07:27", "2026-12-02T18:07:27+00:99",{}, "2026-12-02T18:07:27+01:00"]
        fs = []
        for i,val in enumerate(vals,1):
            f=feature(i)
            f["properties"]["Avvdatum"]=val
            f["properties"].pop("Inkomdatum")
            fs.append(f)
        r = census(*fs)
        self.assertEqual(r["date_representations"]["Avvdatum"],
            {"missing":0,"null":1,"boolean":1,"integer":1,"number":1,"empty_string":1,
             "calendar_date":1,"offset_timestamp":2,"other_string":3,"other_type":1})
        self.assertEqual(r["date_representations"]["Inkomdatum"]["missing"],len(vals))
        self.assertEqual(r["date_semantics"],"not_assessed")

    def test_exact_restore_binding_and_no_partial_output(self):
        for patch in ({"status":"partial"},{"record_count":2},{"network_requests":1},
                      {"canonical_sha256":"0"*64},{"source_snapshot_id":"20261203T180727Z"}):
            state,report=fixture(feature())
            report.update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                census_restored_records(state,report,max_records=100,max_positions=100)
        state,report=fixture(feature())
        state["cutting_notifications"]["features"][0]["properties"]["Avvdatum"]=999
        with self.assertRaisesRegex(ValueError,"restored_state_hash_mismatch"):
            census_restored_records(state,report,max_records=100,max_positions=100)

    def test_budget_boundaries_and_zero_not_promoted(self):
        for max_records,max_positions in ((1,8),(2,7),(True,8),(2,0)):
            with self.subTest(limits=(max_records,max_positions)), self.assertRaises(ValueError):
                census(feature(1),feature(2),max_records=max_records,max_positions=max_positions)
        self.assertEqual(census(feature(1),feature(2),max_records=2,max_positions=8)["record_count"],2)
        with self.assertRaises(ValueError):
            census()

    def test_nonfinite_rejects_complete_report_before_census(self):
        f=feature()
        f["geometry"]["coordinates"][0][0][0]=float("nan")
        with self.assertRaises(ValueError):
            census(f)

    def test_counts_reconcile_and_report_determinism(self):
        fs=[feature(1),feature(2),feature(2),{}]
        r=census(*fs)
        self.assertEqual(census(*fs),r)
        for group in (r["identity"],r["format"],r["geometry_structure"],*r["date_representations"].values()):
            self.assertEqual(sum(group.values()),r["record_count"])


if __name__ == "__main__":
    unittest.main()
