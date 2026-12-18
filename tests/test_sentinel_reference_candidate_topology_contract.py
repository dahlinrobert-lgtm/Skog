from dataclasses import replace
import hashlib
import unittest

from scripts import sentinel_reference_candidate_topology_contract as t


def owner_report():
    # Independent literal transcription of the reported aggregate.
    return {
        "status":"completed_backup_candidate_wkb_structure_census_complete",
        "sha256":"029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5",
        "member_sha256":"bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558",
        "archive_bytes":2690834814,"member_bytes_read":7546355712,"member_crc32":"b511bb82",
        "gpkg_member_crc_verified":True,"national_rows_read":1385498,"feature_rows_read":1385498,
        "candidate_rows_read":2677,"geometry_header_issue_rows":1027,"geometry_structure_issue_rows":0,
        "geometry_structure_verified":True,"full_wkb_decoded":True,"geometry_values_read":"full_wkb",
        "prior_geometry_prefix_census_reconciled":True,"prior_root_type_census_reconciled":True,
        "written_anchor_census_reconciled":True,"original_file_preserved":True,
        "two_local_hash_reads_equal":True,"temporary_cleanup_complete":True,"network_requests":0,
        "azure_writes":0,"geometry_verified":False,"schema_conformance_verified":False,
        "topology_verified":False,"geographic_containment_verified":False,
        "actual_reference_verified":False,"actual_selection_verified":False,"model_evaluation_authorized":False,
        "customer_publication":False,"assets_requested":False,"area_calculated":False,
        "candidate_wkb_by_municipality":{
            "2580":{"rows":1028,"clean_by_type":{"multipolygon_2d":393,"prior_polygon_prefix_pass":635},
                    "issues":{},"issues_by_type":{},"envelopes":{"xy":1028},
                    "polygon_parts_in_clean_rows":1716,"rings_in_clean_rows":2539,"coordinate_pairs_in_clean_rows":720060},
            "2582":{"rows":1649,"clean_by_type":{"multipolygon_2d":634,"prior_polygon_prefix_pass":1015},
                    "issues":{},"issues_by_type":{},"envelopes":{"xy":1649},
                    "polygon_parts_in_clean_rows":2914,"rings_in_clean_rows":4661,"coordinate_pairs_in_clean_rows":1446026}},
        "candidate_geometry_by_municipality":{
            "2580":{"rows":1028,"envelopes":{"xy":635},"issues":{"root_not_2d_polygon":393},"max_blob_bytes":130723},
            "2582":{"rows":1649,"envelopes":{"xy":1015},"issues":{"root_not_2d_polygon":634},"max_blob_bytes":216226}},
        "root_type_categories_by_municipality":{
            "2580":{"multipolygon_2d":393,"prior_polygon_prefix_pass":635},
            "2582":{"multipolygon_2d":634,"prior_polygon_prefix_pass":1015}}}


def outcomes():
    return tuple(t.SyntheticOutcome(f.token,hashlib.sha256(f.wkb).hexdigest(),"decoded",
                                    f.geometry_type,False,f.expected_valid) for f in t.fixtures())


class TopologyContractTests(unittest.TestCase):
    def test_owner_aggregate(self):
        r=t.reconcile_owner_census(owner_report())
        self.assertEqual((r["polygon_parts"],r["rings"],r["coordinate_pairs"]),(4630,7200,2166086))
        self.assertFalse(r["original_independently_accessed"])
        self.assertFalse(r["native_execution_authorized"])

    def test_pins_and_claims(self):
        for key,value in (("sha256","bad"),("candidate_rows_read",2676),("topology_verified",True),
                          ("network_requests",False),("geometry_structure_issue_rows",0.0)):
            r=owner_report();r[key]=value
            with self.assertRaisesRegex(ValueError,"pin_mismatch"):
                t.reconcile_owner_census(r)

    def test_changed_municipal_parts(self):
        r=owner_report()
        r["candidate_wkb_by_municipality"]["2580"]["polygon_parts_in_clean_rows"] += 1
        r["candidate_wkb_by_municipality"]["2582"]["polygon_parts_in_clean_rows"] -= 1
        with self.assertRaisesRegex(ValueError,"pin_mismatch"):
            t.reconcile_owner_census(r)

    def test_fixture_controls(self):
        r=t.review_synthetic_outcomes(outcomes(),confirm_synthetic=True)
        self.assertEqual(r["synthetic_outcome_counts"],{"valid":2,"invalid":2})
        self.assertTrue(r["synthetic_expectations_met"])
        self.assertFalse(r["topology_verified"])
        self.assertFalse(r["actual_engine_executed"])

    def test_false_acceptance_and_rejection_retained(self):
        o=outcomes()
        r=t.review_synthetic_outcomes((replace(o[0],valid=False),replace(o[1],valid=True),*o[2:]),confirm_synthetic=True)
        self.assertEqual(r["fixture_expectation_mismatches"],2)
        self.assertFalse(r["synthetic_expectations_met"])

    def test_engine_failure_and_empty_retained(self):
        o=outcomes()
        r=t.review_synthetic_outcomes((replace(o[0],status="engine_failure",geometry_type=None,valid=None,empty=None),
                                       replace(o[1],empty=True),*o[2:]),confirm_synthetic=True)
        self.assertEqual(r["synthetic_outcome_counts"],{"engine_failure":1,"empty":1,"valid":1,"invalid":1})

    def test_coverage_and_digest(self):
        o=outcomes()
        for bad in (o[:-1],(*o[:-1],o[0]),(replace(o[0],wkb_sha256="bad"),*o[1:])):
            with self.assertRaises(ValueError):
                t.review_synthetic_outcomes(bad,confirm_synthetic=True)

    def test_wrong_type_and_malformed_result(self):
        o=outcomes()
        for first in (replace(o[0],geometry_type="MultiPolygon"),replace(o[0],valid=1),
                      replace(o[0],status="engine_failure")):
            with self.assertRaisesRegex(ValueError,"outcome_invalid"):
                t.review_synthetic_outcomes((first,*o[1:]),confirm_synthetic=True)

    def test_confirmation(self):
        with self.assertRaisesRegex(ValueError,"confirmation_required"):
            t.review_synthetic_outcomes(outcomes())


if __name__=="__main__":
    unittest.main()
