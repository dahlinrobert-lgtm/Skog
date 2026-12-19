import copy
import json
import unittest
from unittest.mock import patch

from scripts.monitor_national import canonical_hash
from scripts.national_archive_record_topology import assess_restored_topology, _load_engine
from test_national_archive_record_normalizer import feature, fixture


def pin(report):
    return {"source_snapshot_id":report["source_snapshot_id"],
            "source_captured_at_utc":report["source_captured_at_utc"],
            "state_sha256":report["canonical_sha256"],"record_count":report["record_count"],
            "producer_revision":"1"*40,"evidence_sha256":"2"*64,
            "coordinate_reference":"OGC:CRS84","axis_order":"longitude_latitude",
            "encoding":"geojson","query_out_sr":4326}


def run(*features, max_records=100, max_positions=1000):
    state, report = fixture(*features)
    return assess_restored_topology(state, report, pin(report),
                                    max_records=max_records, max_positions=max_positions)


def square(x=15, y=64, size=1):
    return [[x,y],[x+size,y],[x+size,y+size],[x,y+size],[x,y]]


def geometry_cases():
    # Coordinates intentionally synthetic; no actual archive features.
    shell = square(size=4)
    small = square(16,65,1)
    outside = square(25,65,1)
    overlapping = square(17,66,4)
    touching_edge = square(19,64,1)
    cases = [
        ("valid shell", {"type":"Polygon","coordinates":[shell]}, True),
        ("valid hole", {"type":"Polygon","coordinates":[shell, small]}, True),
        ("self intersection", {"type":"Polygon","coordinates":[[[15,64],[19,68],[15,68],[19,64],[15,64]]]}, False),
        ("hole outside", {"type":"Polygon","coordinates":[shell,outside]}, False),
        ("nested holes", {"type":"Polygon","coordinates":[shell,square(15.5,64.5,3),small]}, False),
        ("collinear ring", {"type":"Polygon","coordinates":[[[15,64],[16,65],[17,66],[15,64]]]}, False),
        ("disjoint multi", {"type":"MultiPolygon","coordinates":[[shell],[outside]]}, True),
        ("overlapping multi", {"type":"MultiPolygon","coordinates":[[shell],[overlapping]]}, False),
        ("shared line multi", {"type":"MultiPolygon","coordinates":[[shell],[touching_edge]]}, False),
    ]
    return cases


class TopologyContractTests(unittest.TestCase):
    def setUp(self):
        self.engine = patch("scripts.national_archive_record_topology._load_engine",
                            return_value=(lambda geometry: True,
                                          {"shapely_version":"synthetic","geos_version":"synthetic"}))
        self.mock_engine = self.engine.start()
        self.addCleanup(self.engine.stop)

    def test_exact_pin_and_restore_content(self):
        state, report = fixture(feature())
        before = copy.deepcopy(state)
        r = assess_restored_topology(state,report,pin(report),max_records=1,max_positions=4)
        self.assertEqual(state,before)
        self.assertEqual(r["crs_pin_sha256"],canonical_hash(pin(report)))
        self.assertEqual(r["state_sha256"],report["canonical_sha256"])
        self.assertEqual(r["topology"]["valid_planar"],1)
        self.assertEqual(r["topology_assessment"],"all_records_valid_planar_conditional")
        self.assertEqual(r["disposition"],"hold")
        for key in ("actual_axis_order","geodetic_topology","cross_feature_overlap","customer_visibility"):
            self.assertEqual(r[key],"not_assessed")
        self.assertIsNone(r["rights_evidence_ref"])
        self.assertNotIn("producer_revision",r)
        self.assertNotIn("coordinates",json.dumps(r))

    def test_pin_mandatory_strict_match(self):
        state,report=fixture(feature())
        mutations=[{"source_snapshot_id":"20261203T180727Z"},{"state_sha256":"3"*64},
                   {"source_captured_at_utc":"2026-12-03T18:07:27Z"},{"record_count":True},
                   {"producer_revision":"fake"},{"evidence_sha256":"fake"},
                   {"axis_order":"latitude_longitude"},{"coordinate_reference":"EPSG:3006"},
                   {"encoding":"arcgis"},{"query_out_sr":"4326"},{"extra":1}]
        for patch_values in mutations:
            value=pin(report)
            value.update(patch_values)
            with self.subTest(patch=patch_values),self.assertRaisesRegex(ValueError,"topology_crs_provenance_invalid"):
                assess_restored_topology(state,report,value,max_records=1,max_positions=4)
        self.mock_engine.assert_not_called()

    def test_partial_or_tampered_restore_rejected(self):
        state,report=fixture(feature())
        p=pin(report)
        report["status"]="partial"
        with self.assertRaises(ValueError):
            assess_restored_topology(state,report,p,max_records=10,max_positions=10)
        state,report=fixture(feature())
        p=pin(report)
        state["cutting_notifications"]["features"][0]["properties"]["Beteckn"]="changed"
        with self.assertRaisesRegex(ValueError,"restored_state_hash_mismatch"):
            assess_restored_topology(state,report,p,max_records=10,max_positions=10)
        self.mock_engine.assert_not_called()

    def test_collection_crs_even_if_declared_lonlat_not_silently_overridden(self):
        for root in ("state","cuts"):
            state,report=fixture(feature())
            obj=state if root=="state" else state["cutting_notifications"]
            obj["crs"]={"name":"OGC:CRS84"}
            report["canonical_sha256"]=canonical_hash(state)
            with self.assertRaisesRegex(ValueError,"topology_collection_crs_declaration_unsupported"):
                assess_restored_topology(state,report,pin(report),max_records=1,max_positions=4)
        self.mock_engine.assert_not_called()

    def test_skipped_categories_are_not_valid(self):
        a,b,c,d,e,f,g=[feature(i) for i in range(1,8)]
        a.pop("type")
        b["crs"]=None
        c["geometry"]["spatialReference"]={"wkid":4326}
        d["geometry"]["coordinates"]=[[[15,64],[16,65],[15,66],[15,67]]]
        e["geometry"]["coordinates"]=[[[179,64],[-179,64],[-179,65],[179,64]]]
        f["geometry"]["coordinates"]=[[[15,90],[16,89],[17,89],[15,90]]]
        r=run(a,b,c,d,e,f,g)
        self.assertEqual(r["topology"], {"valid_planar":1,"invalid_planar":0,
            "not_assessed_format":1,"not_assessed_crs_declaration":2,
            "not_assessed_structure":1,"not_assessed_extent":2})
        self.assertEqual(sum(r["topology"].values()),r["record_count"])
        self.assertEqual(r["topology_assessment"],"invalid_or_not_assessed_records")

    def test_invalid_engine_result_or_engine_error_never_complete(self):
        self.mock_engine.return_value=(lambda g: False, {})
        r=run(feature())
        self.assertEqual(r["topology"]["invalid_planar"],1)
        self.mock_engine.return_value=(lambda g: None,{})
        with self.assertRaisesRegex(ValueError,"topology_engine_invalid_result"):
            run(feature())
        self.mock_engine.side_effect=ValueError("topology_engine_unavailable")
        with self.assertRaisesRegex(ValueError,"topology_engine_unavailable"):
            run(feature())

    def test_budgets_and_nonfinite_and_zero(self):
        for mr,mp in ((1,8),(2,7),(True,8),(2,0)):
            with self.subTest(mr=mr,mp=mp),self.assertRaises(ValueError):
                run(feature(1),feature(2),max_records=mr,max_positions=mp)
        self.assertEqual(run(feature(1),feature(2),max_records=2,max_positions=8)["visited_positions"],8)
        f=feature()
        f["geometry"]["coordinates"][0][0][0]=float("nan")
        with self.assertRaises(ValueError):
            run(f)
        with self.assertRaises(ValueError):
            run()

    def test_duplicate_features_no_cross_feature_overlap_claim(self):
        r=run(feature(1),feature(2))
        self.assertEqual(r["topology"]["valid_planar"],2)
        self.assertEqual(r["cross_feature_overlap"],"not_assessed")


class PinnedShapelyTopologyTests(unittest.TestCase):
    # This class intentionally fails if the pinned dependency is absent.
    # Run in the existing pinned geometry QA CI, never skip on hosted CI.
    def test_actual_planar_geos_cases(self):
        valid, engine=_load_engine()
        self.assertEqual(engine["shapely_version"],"2.2.0")
        for name,geometry,expected in geometry_cases():
            with self.subTest(name=name):
                self.assertIs(valid(geometry),expected)

    def test_actual_aggregate_with_no_repair(self):
        cases=geometry_cases()
        fs=[]
        for i,(_,geometry,_) in enumerate(cases,1):
            f=feature(i)
            f["geometry"]=geometry
            fs.append(f)
        state,report=fixture(*fs)
        before=copy.deepcopy(state)
        r=assess_restored_topology(state,report,pin(report),max_records=9,max_positions=1000)
        self.assertEqual(state,before)
        self.assertEqual(r["topology"]["valid_planar"],3)
        self.assertEqual(r["topology"]["invalid_planar"],6)
        self.assertEqual(r["disposition"],"hold")
        self.assertEqual(sum(r["topology"].values()),9)


if __name__ == "__main__":
    unittest.main()
