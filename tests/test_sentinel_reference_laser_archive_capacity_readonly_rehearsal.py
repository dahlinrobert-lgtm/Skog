import ctypes as C
import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_archive_capacity_readonly_rehearsal as r

G = r.GIB


class Method:
    def __init__(self, function):
        self.function = function

    def __call__(self, *args):
        return self.function(*args)


class Fake:
    def __init__(self, kinds=(3, 3), rows=((80*G, 100*G, 140*G), (70*G, 100*G, 130*G)),
                 results=(1, 1)):
        self.kinds, self.rows, self.results = iter(kinds), iter(rows), iter(results)
        self.calls = []
        self.GetDriveTypeW = Method(self.kind)
        self.GetDiskFreeSpaceExW = Method(self.free)

    def kind(self, path):
        self.calls.append(("kind", path))
        return next(self.kinds)

    def free(self, path, *pointers):
        self.calls.append(("free", path))
        for value, pointer in zip(next(self.rows), pointers):
            if value is not None:
                C.cast(pointer, C.POINTER(r.U64)).contents.value = value
        return next(self.results)


def quota():
    return dict(synthetic_only=True, private_account_selected=True,
        display_kind="exact_bytes", quota_state="normal", total_bytes=100*G,
        used_bytes=20*G, remaining_bytes=60*G+G//2)


class CapacityReadonly(unittest.TestCase):
    def held(self, report, reason):
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(report["reason"], reason)
        self.assertIsNone(report["synthetic_local_available_floor_gib"])
        self.assertIsNone(report["synthetic_cloud_remaining_floor_gib"])
        self.assertIsNone(report["synthetic_capacity_plan"])
        self.assertFalse(report["capacity_plan_authorized"])
        self.assertFalse(report["actual_target_volume_verified"])
        self.assertEqual(report["network_requests"], 0)

    def test_exact_abi_and_call_order(self):
        f = Fake()
        result = r.rehearse_local_root(f)
        self.assertEqual(result["reason"], "synthetic_root_capacity_complete")
        self.assertEqual(result["synthetic_local_available_floor_gib"], 70)
        self.assertEqual(f.calls, [("kind", "C:\\"), ("free", "C:\\"),
                                   ("kind", "C:\\"), ("free", "C:\\")])
        self.assertEqual(f.GetDriveTypeW.argtypes, [C.c_wchar_p])
        self.assertIs(f.GetDriveTypeW.restype, C.c_uint32)
        self.assertEqual(f.GetDiskFreeSpaceExW.argtypes, [C.c_wchar_p]+[C.POINTER(C.c_uint64)]*3)
        self.assertIs(f.GetDiskFreeSpaceExW.restype, C.c_int32)

    def test_caller_quota_semantics(self):
        # Raw volume free legitimately exceeds caller total.
        result = r.rehearse_local_root(Fake())
        self.assertEqual(result["synthetic_local_available_floor_gib"], 70)
        self.assertIsNone(result["synthetic_capacity_plan"])

    def test_round_down(self):
        f = Fake(rows=((3*G-1,4*G,5*G),(3*G-1,4*G,5*G)))
        self.assertEqual(r.rehearse_local_root(f)["synthetic_local_available_floor_gib"], 2)

    def test_zero_available(self):
        f = Fake(rows=((0,G,5*G),(0,G,5*G)))
        self.assertEqual(r.rehearse_local_root(f)["synthetic_local_available_floor_gib"], 0)

    def test_nonfixed_short_circuit(self):
        for kind in (0,1,2,4,5,6,True,None):
            f = Fake(kinds=(kind, 3))
            self.held(r.rehearse_local_root(f), "root_not_fixed")
            self.assertEqual(f.calls, [("kind",r.ROOT)])

    def test_type_changed(self):
        f = Fake(kinds=(3,4))
        self.held(r.rehearse_local_root(f), "root_not_fixed")
        self.assertEqual(len(f.calls), 3)

    def test_first_call_failure(self):
        f = Fake(results=(0,1))
        self.held(r.rehearse_local_root(f), "root_capacity_query_failed")
        self.assertEqual(len(f.calls), 2)

    def test_second_call_failure_suppresses_result(self):
        self.held(r.rehearse_local_root(Fake(results=(1,0))), "root_capacity_query_failed")

    def test_malformed_bool(self):
        for x in (True, None, 2**31):
            self.held(r.rehearse_local_root(Fake(results=(x,1))), "root_capacity_query_failed")

    def test_unwritten_pointer(self):
        for index in range(3):
            values = [G,2*G,3*G]; values[index] = None
            self.held(r.rehearse_local_root(Fake(rows=(values,values))), "root_capacity_inconsistent")

    def test_counter_bound(self):
        self.held(r.rehearse_local_root(Fake(rows=((G,2**50+1,3*G),)*2)),
                  "root_capacity_inconsistent")

    def test_available_exceeds_caller_total(self):
        self.held(r.rehearse_local_root(Fake(rows=((3*G,2*G,4*G),)*2)), "root_capacity_inconsistent")

    def test_available_exceeds_raw_free(self):
        self.held(r.rehearse_local_root(Fake(rows=((3*G,4*G,2*G),)*2)), "root_capacity_inconsistent")

    def test_zero_total(self):
        self.held(r.rehearse_local_root(Fake(rows=((0,0,G),)*2)), "root_capacity_inconsistent")

    def test_changed_caller_total(self):
        self.held(r.rehearse_local_root(Fake(rows=((G,2*G,3*G),(G,3*G,3*G)))),
                  "caller_total_changed")

    def test_binding_missing(self):
        self.held(r.rehearse_local_root(object()), "root_binding_unavailable")

    def test_fixture_exception(self):
        self.held(r.rehearse_local_root(Fake(rows=())), "root_capacity_fixture_failure")

    def test_privacy_and_no_authority(self):
        result = r.rehearse_local_root(Fake())
        for key in ("actual_root_capacity_verified","actual_cloud_quota_verified",
                    "actual_target_volume_verified","actual_clock_verified",
                    "actual_capacity_reserved","capacity_plan_authorized",
                    "download_authorized","storage_write_authorized","retry_authorized"):
            self.assertIs(result[key], False)
        self.assertNotIn(r.ROOT, str(result))

    def test_quota_exact(self):
        result = r.rehearse_manual_quota_display(quota())
        self.assertEqual(result["reason"], "synthetic_manual_quota_display_complete")
        self.assertEqual(result["synthetic_cloud_remaining_floor_gib"], 60)
        self.assertIsNone(result["synthetic_capacity_plan"])
        self.assertFalse(result["actual_cloud_quota_verified"])

    def test_quota_rounded(self):
        q = quota(); q["display_kind"] = "rounded_or_unknown"
        self.held(r.rehearse_manual_quota_display(q), "quota_display_not_exact")

    def test_quota_missing_remaining(self):
        q = quota(); q["remaining_bytes"] = None
        self.held(r.rehearse_manual_quota_display(q), "quota_display_bytes")

    def test_quota_account(self):
        q = quota(); q["private_account_selected"] = False
        self.held(r.rehearse_manual_quota_display(q), "quota_account_unverified")

    def test_quota_not_synthetic(self):
        q = quota(); q["synthetic_only"] = False
        self.held(r.rehearse_manual_quota_display(q), "quota_display_not_synthetic")

    def test_quota_status(self):
        q = quota(); q["quota_state"] = "restricted"
        self.held(r.rehearse_manual_quota_display(q), "quota_display_state")

    def test_quota_bad_types(self):
        for value in (True,1.0,-1,2**50+1):
            q = quota(); q["total_bytes"] = value
            self.held(r.rehearse_manual_quota_display(q), "quota_display_bytes")

    def test_quota_overclaimed(self):
        q = quota(); q["remaining_bytes"] = 81*G
        self.held(r.rehearse_manual_quota_display(q), "quota_display_inconsistent")

    def test_quota_used_exceeds_total(self):
        q = quota(); q["used_bytes"] = 101*G
        self.held(r.rehearse_manual_quota_display(q), "quota_display_inconsistent")

    def test_quota_extra_private_field(self):
        q = quota(); q["email"] = "example@example.org"
        result = r.rehearse_manual_quota_display(q)
        self.held(result, "quota_display_shape")
        self.assertNotIn(q["email"],str(result))

    def test_quota_unknown_display_kind(self):
        q = quota(); q["display_kind"] = "GB"
        self.held(r.rehearse_manual_quota_display(q), "quota_display_kind")

    def test_cli_inert(self):
        for args in ([],["--live"]):
            p = subprocess.run([sys.executable,"-I","-S","-B",r.__file__,*args],
                               capture_output=True,text=True,timeout=5)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stderr,"")
            self.assertEqual(json.loads(p.stdout),{"status":"blocked",
                "reason":"capacity_readonly_activation_not_implemented","network_requests":0})
