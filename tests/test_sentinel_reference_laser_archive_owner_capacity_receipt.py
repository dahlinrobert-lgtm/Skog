import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_archive_owner_capacity_receipt as r
from scripts import sentinel_reference_laser_archive_capacity_owner_candidate as c


def positive(floor=100):
    return c._report("root_capacity_observed",True,1,floor)


def manual():
    g=1<<30
    return dict(private_account_selected=True,display_kind="exact_bytes",quota_state="normal",
                total_bytes=100*g,used_bytes=20*g,remaining_bytes=70*g+g//2)


class Receipt(unittest.TestCase):
    def assert_hold(self, result, reason):
        self.assertEqual(result["status"],"blocked")
        self.assertEqual(result["reason"],reason)
        for key in ("owner_reported_root_floor_gib","hypothetical_local_original_ceiling_gib",
                    "hypothetical_local_screen_passed","owner_reported_cloud_floor_gib"):
            self.assertIsNone(result[key])
        self.assertFalse(result["download_authorized"])
        self.assertFalse(result["capacity_plan_authorized"])

    def test_exact_positive(self):
        result=r.classify_root_receipt(positive(),2)
        self.assertEqual(result["reason"],"owner_reported_root_capacity_consistent")
        self.assertEqual(result["owner_reported_root_floor_gib"],100)
        self.assertFalse(result["independent_host_execution_verified"])
        self.assertFalse(result["actual_current_capacity_verified"])
        self.assertFalse(result["actual_target_volume_verified"])

    def test_wrong_exit(self):
        for v in (0,True,"2",2.0):
            self.assert_hold(r.classify_root_receipt(positive(),v),"unexpected_exit_code")

    def test_invalid_floors(self):
        for v in (-1,True,1.0,None,c.MAX_GIB+1):
            self.assert_hold(r.classify_root_receipt(positive(v),2),"positive_root_receipt_required")

    def test_stop_not_positive(self):
        self.assert_hold(r.classify_root_receipt(c._report("deadline",True,1),2),
                         "positive_root_receipt_required")

    def test_approval_not_consumed(self):
        x=positive();x["approval_consumed"]=False
        self.assert_hold(r.classify_root_receipt(x,2),"receipt_mismatch")

    def test_counter_tamper(self):
        for k,v in (("disk_capacity_queries_upper_bound",3),("drive_type_queries_upper_bound",1),
                    ("network_requests",1),("cloud_requests",1),("capacity_worker_attempts_upper_bound",True)):
            x=positive();x[k]=v
            self.assert_hold(r.classify_root_receipt(x,2),"receipt_mismatch")

    def test_authority_tamper(self):
        x=positive();x["download_authorized"]=True
        self.assert_hold(r.classify_root_receipt(x,2),"receipt_mismatch")

    def test_extra_field(self):
        x=positive();x["private_path"]="not accepted"
        out=r.classify_root_receipt(x,2)
        self.assert_hold(out,"receipt_mismatch")
        self.assertNotIn("not accepted",str(out))

    def test_missing_field(self):
        x=positive();del x["root_capacity_observed"]
        self.assert_hold(r.classify_root_receipt(x,2),"receipt_mismatch")

    def test_wrong_reason(self):
        x=positive();x["reason"]="deadline"
        self.assert_hold(r.classify_root_receipt(x,2),"receipt_mismatch")

    def test_local_hypothetical_exact_boundary(self):
        result=r.screen_hypothetical_local(positive(),2,10,30)
        self.assertEqual(result["hypothetical_local_original_ceiling_gib"],30)
        self.assertIs(result["hypothetical_local_screen_passed"],True)
        self.assertFalse(result["capacity_plan_authorized"])
        self.assertFalse(result["actual_cloud_quota_verified"])

    def test_local_hypothetical_above_ceiling(self):
        result=r.screen_hypothetical_local(positive(),2,11,30)
        self.assertEqual(result["hypothetical_local_original_ceiling_gib"],29)
        self.assertIs(result["hypothetical_local_screen_passed"],False)

    def test_local_reserve_exceeds_floor(self):
        result=r.screen_hypothetical_local(positive(),2,101,1)
        self.assertEqual(result["hypothetical_local_original_ceiling_gib"],0)
        self.assertIs(result["hypothetical_local_screen_passed"],False)

    def test_invalid_hypothetical_inputs(self):
        for reserve,original in ((0,1),(True,1),(1,0),(1,1.0),(c.MAX_GIB+1,1)):
            self.assert_hold(r.screen_hypothetical_local(positive(),2,reserve,original),
                             "hypothetical_budget_invalid")

    def test_zero_floor(self):
        self.assertEqual(r.classify_root_receipt(positive(0),2)["owner_reported_root_floor_gib"],0)

    def test_quota_exact_owner_report(self):
        out=r.classify_manual_quota_report(manual())
        self.assertEqual(out["reason"],"owner_reported_quota_display_consistent")
        self.assertEqual(out["owner_reported_cloud_floor_gib"],70)
        self.assertFalse(out["actual_cloud_quota_verified"])
        self.assertFalse(out["capacity_plan_authorized"])

    def test_quota_rounded(self):
        x=manual();x["display_kind"]="rounded_or_unknown"
        self.assert_hold(r.classify_manual_quota_report(x),"quota_display_not_exact")

    def test_quota_missing_remaining(self):
        x=manual();x["remaining_bytes"]=None
        self.assert_hold(r.classify_manual_quota_report(x),"quota_display_bytes")

    def test_quota_mismatch(self):
        x=manual();x["remaining_bytes"]=81*(1<<30)
        self.assert_hold(r.classify_manual_quota_report(x),"quota_display_inconsistent")

    def test_quota_identity_field_rejected(self):
        x=manual();x["email"]="not accepted"
        self.assert_hold(r.classify_manual_quota_report(x),"quota_report_shape")

    def test_quota_private_account_required(self):
        x=manual();x["private_account_selected"]=False
        self.assert_hold(r.classify_manual_quota_report(x),"quota_account_unverified")

    def test_quota_restricted(self):
        x=manual();x["quota_state"]="restricted"
        self.assert_hold(r.classify_manual_quota_report(x),"quota_display_state")

    def test_cli_inert(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",r.__file__,"--live"],capture_output=True,text=True,timeout=5)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stderr,"")
        self.assertEqual(json.loads(p.stdout),{"status":"blocked","reason":"capacity_receipt_activation_not_implemented","network_requests":0})
