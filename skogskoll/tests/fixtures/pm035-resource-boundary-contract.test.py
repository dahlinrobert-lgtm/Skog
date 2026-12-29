"""Pure synthetic fixture mutations, no host jobs or live resource controls."""
import copy
import hashlib
from pathlib import Path
import runpy
import unittest

T = runpy.run_path(str(Path(__file__).with_name("pm035-resource-boundary-contract.py")))
M, C = T["MODEL_LIMITS"], T["CONTEXT"]
RECEIPT = T["RECEIPT"]


def packet():
    p = {"schema": "pm035-resource-boundary-synthetic-v1", "context": dict(C),
         "model_limits": dict(M), "actual_selections": {k: None for k in T["UNSELECTED"]},
         "authority": {k: False for k in T["FALSE"]}, "phases": [], "synthetic_receipt": RECEIPT,
         "timeline": {"bootstrap_start_ms": 100, "bootstrap_ready_ms": 1000,
                      "slots": [{"slot": i, "start_ms": 1000+(i-1)*3000,
                                 "end_ms": 1000+i*3000, "synthetic_only": True} for i in range(1,5)],
                      "cleanup_start_ms": 18000, "cleanup_complete_ms": 19000,
                      "deadline_latched": False}}
    for i, name in enumerate(T["PHASES"]):
        active, done = i == 1, i == 2
        r = {"phase": name, "seq": i, "at_ms": (0,18000,19500)[i],
             "context_id": C["context_id"], "observer": C["external_control"],
             "control": {"outside_workload": True, "mock_feature_reviewed": True, "mock_scope_reviewed": True,
                         "bounded": True, "writable_from_w": False, "stoppable_from_w": False,
                         "impersonable_from_w": False, "memory_peak": 4096*(i+1), "cpu_total": i*100,
                         "task_peak": 1, "scratch_peak": 0 if i == 0 else 8192,
                         "fd_peak": 2, "inode_peak": 2,
                         "attempt_scratch_current": len(RECEIPT) if active else 0,
                         "attempt_fd_current": 1 if active else 0, "attempt_inode_current": 1 if active else 0,
                         "attempt_cleanup_verified": done},
             "membership": {"workload": C["workload"], "ancestor": C["ancestor"], "dedicated": True,
                            "all_admitted_before_bootstrap": True, "all_descendants_accounted": True,
                            "controller_write_denied": True, "migrated": False, "escaped": False},
             "cpu": {"quota_us": M["cpu_quota_us"], "period_us": M["cpu_period_us"],
                     "total_ms": i*1000, "external_timer": True, "counter_reset": False,
                     "deadline_hit": False, "mock_overlimit_denied": True},
             "scratch": {"scratch": C["scratch"], "hard_total_limit": M["scratch_bytes"],
                         "persistent_bytes": 64 if active else 0, "metadata_bytes": 32 if active else 0,
                         "temporary_bytes": 128 if active else 0, "deleted_open_bytes": 8 if active else 0,
                         "overlay_bytes": 16 if active else 0, "peak_bytes": 0 if i == 0 else 512,
                         "inodes": 3 if active else 0, "inode_peak": 0 if i == 0 else 4,
                         "fds": 4 if active else 0, "fd_peak": 0 if i == 0 else 5,
                         "all_writes_in_scope": True, "inherited_writable_handle": False,
                         "mock_overlimit_denied": True},
             "output": {"stdout_total": i*50, "stderr_total": 0, "staged_bytes": len(RECEIPT) if active else 0,
                        "stage_peak": 0 if i == 0 else len(RECEIPT), "artifact_objects": int(done),
                        "artifact_bytes": len(RECEIPT) if done else 0,
                        "artifact_destination": C["artifact_destination"],
                        "receipt_digest": hashlib.sha256(RECEIPT.encode("ascii")).hexdigest() if done else None,
                        "write_once": done, "readback_match": done, "identity_match": done,
                        "uncontrolled_copy": False},
             "teardown": {"full_workload_stopped": done, "no_remaining_handles": done,
                          "cleanup_verified": done, "unrelated_signal": False,
                          "cleanup_uncertain": False, "external_control_available": True}}
        for key, cap, semantics, peak, current in (
                ("memory", M["memory_bytes"], "aggregate-charged", 1024, 512),
                ("swap", 0, "aggregate-swap", 0, 0),
                ("tasks", M["tasks"], "aggregate-tasks-including-threads", 4, 2)):
            r[key] = {"effective_limit": cap, "ancestor_limit": cap, "semantics": semantics,
                      "independently_enforced": True, "current": current if active else 0,
                      "peak": 0 if i == 0 else peak, "mock_overlimit_denied": True}
        p["phases"].append(r)
    return p


class Tests(unittest.TestCase):
    def assert_hold(self, r):
        self.assertEqual(r["decision"], "HOLD")
        self.assertEqual(r["actual_host_tests"], "NOT_RUN")
        self.assertEqual(r["actual_network_tests"], "NOT_RUN")
        self.assertEqual(r["actual_provider_requests"], 0)
        self.assertIsNone(r["actual_wire_bytes"])
        self.assertTrue(all(r[k] is False for k in T["FALSE"]))
        self.assertTrue(all(v is None for v in r["actual_selections"].values()))

    def verdict(self, p, expected):
        r = T["evaluate"](T["canonical"](p)); self.assert_hold(r)
        self.assertIs(r["synthetic_match"], expected == "SYNTHETIC_MATCH_NO_AUTHORITY")
        self.assertEqual(r["reason"], expected)
        if r["synthetic_match"]:
            self.assertEqual(r["matched_gates"], list(T["GATES"]))
        else:
            self.assertNotEqual(r["matched_gates"], list(T["GATES"]))
        return r

    def reject(self, path, value, gate):
        p = packet(); x=p
        for k in path[:-1]: x=x[k]
        x[path[-1]]=value
        self.verdict(p,gate)

    def test_exact_mock_match_is_still_hold(self):
        self.verdict(packet(), "SYNTHETIC_MATCH_NO_AUTHORITY")

    def test_inclusive_finite_boundaries(self):
        p=packet(); r=p["phases"][1]; end=p["phases"][2]
        for key, maximum in (("memory", M["memory_bytes"]),("tasks", M["tasks"])):
            r[key]["current"]=r[key]["peak"]=end[key]["peak"]=maximum
        r["scratch"]["persistent_bytes"]=M["scratch_bytes"]-sum(r["scratch"][k] for k in T["SCRATCH"][1:])
        r["scratch"]["peak_bytes"]=end["scratch"]["peak_bytes"]=M["scratch_bytes"]
        r["output"]["stdout_total"]=end["output"]["stdout_total"]=M["stdout_bytes"]
        p["timeline"]["cleanup_complete_ms"]=19500
        end["at_ms"]=30000
        self.verdict(p,"SYNTHETIC_MATCH_NO_AUTHORITY")

    def test_packet_encoding_duplicate_fields_and_constants(self):
        good=T["canonical"](packet())
        for raw in (b"", good[:-1], b" "+good, good.replace(b'"schema":',b'"schema":"duplicate","schema":',1),
                    good.replace(b'"memory_bytes":268435456',b'"memory_bytes":NaN',1), b'\xff',
                    b' '*32769, bytearray(good), b'['*2000+b']'*2000):
            with self.subTest(raw_type=type(raw).__name__,length=len(raw)):
                r=T["evaluate"](raw); self.assert_hold(r); self.assertFalse(r["synthetic_match"])
                self.assertEqual(r["reason"],"PACKET")

    def test_actual_authority_denied(self):
        for k in T["FALSE"]:
            self.reject(("authority",k),True,"AUTHORITY")
        for k in T["UNSELECTED"]:
            self.reject(("actual_selections",k),1,"AUTHORITY")

    def test_context_and_pin_binding(self):
        for k in C:
            self.reject(("context",k),"OTHER","R01")
        self.reject(("phases",1,"context_id"),"OTHER","PHASE")
        self.reject(("phases",1,"observer"),"SYNTHETIC-W","R01")

    def test_budget_not_caller_configurable(self):
        for k,v in M.items(): self.reject(("model_limits",k),v+1,"BUDGET")
        self.reject(("model_limits","swap_bytes"),False,"BUDGET")

    def test_phase_order_missing_duplicate_and_extra(self):
        p=packet(); p["phases"].reverse(); self.verdict(p,"PHASE")
        p=packet(); p["phases"].pop(); self.verdict(p,"PHASE")
        p=packet(); p["phases"][1]=copy.deepcopy(p["phases"][0]); self.verdict(p,"PHASE")
        p=packet(); p["phases"][1]["extra"]=True; self.verdict(p,"PHASE")
        self.reject(("phases",1,"at_ms"),True,"R06")

    def test_control_plane_independent_and_bounded(self):
        for k in ("outside_workload","mock_feature_reviewed","mock_scope_reviewed","bounded"):
            self.reject(("phases",1,"control",k),False,"R01")
        for k in ("writable_from_w","stoppable_from_w","impersonable_from_w"):
            self.reject(("phases",1,"control",k),True,"R01")
        for key,cap in (("memory_peak","e_memory_bytes"),("cpu_total","e_cpu_ms"),("task_peak","e_tasks"),
                        ("scratch_peak","e_scratch_bytes"),("fd_peak","e_fd_count"),("inode_peak","e_inodes")):
            self.reject(("phases",1,"control",key),M[cap]+1,"R01")
        self.reject(("phases",2,"control","attempt_cleanup_verified"),False,"R01")
        self.reject(("phases",2,"control","attempt_fd_current"),1,"R01")

    def test_membership_and_unconfined_bootstrap(self):
        for k in ("dedicated","all_admitted_before_bootstrap","all_descendants_accounted","controller_write_denied"):
            self.reject(("phases",0,"membership",k),False,"R02")
        for k in ("migrated","escaped"):
            self.reject(("phases",2,"membership",k),True,"R02")
        self.reject(("phases",1,"membership","ancestor"),"OTHER","R02")

    def test_memory_hard_limit_and_aggregate_peak(self):
        for v in ("max",None,True,M["memory_bytes"]+1):
            self.reject(("phases",1,"memory","effective_limit"),v,"R03")
        self.reject(("phases",1,"memory","ancestor_limit"),M["memory_bytes"]-1,"R03")
        self.reject(("phases",1,"memory","semantics"),"child-rss","R03")
        self.reject(("phases",1,"memory","peak"),M["memory_bytes"]+1,"R03")
        self.reject(("phases",2,"memory","peak"),0,"R03")

    def test_swap_unknown_nonzero_or_boolean(self):
        for v in ("max",None,1,False): self.reject(("phases",1,"swap","effective_limit"),v,"R04")
        self.reject(("phases",1,"swap","current"),1,"R04")

    def test_task_aggregate_limit_and_thread_count(self):
        self.reject(("phases",1,"tasks","peak"),17,"R05")
        self.reject(("phases",1,"tasks","semantics"),"direct-child-count","R05")
        self.reject(("phases",2,"tasks","current"),1,"R05")
        self.reject(("phases",1,"tasks","mock_overlimit_denied"),False,"R05")

    def test_external_cpu_counter_and_wall(self):
        for k,v in (("total_ms",M["cpu_total_ms"]+1),("external_timer",False),("counter_reset",True),
                    ("deadline_hit",True),("quota_us",0),("period_us",0)):
            self.reject(("phases",1,"cpu",k),v,"R06")
        self.reject(("phases",2,"cpu","total_ms"),0,"R06")
        self.reject(("phases",2,"at_ms"),30001,"R06")

    def test_timeline_start_slots_and_cleanup(self):
        for k,v in (("bootstrap_start_ms",0),("bootstrap_ready_ms",18001),
                    ("cleanup_start_ms",12000),("cleanup_complete_ms",19501),("deadline_latched",True)):
            self.reject(("timeline",k),v,"R06")
        self.reject(("timeline","slots",1,"start_ms"),3999,"R06")
        self.reject(("timeline","slots",0,"end_ms"),8501,"R06")
        self.reject(("timeline","slots",3,"slot"),3,"R06")
        self.reject(("timeline","slots",0,"synthetic_only"),False,"R06")
        p=packet(); p["timeline"]["slots"].pop(); self.verdict(p,"R06")

    def test_scratch_total_not_single_file(self):
        self.reject(("phases",1,"scratch","persistent_bytes"),M["scratch_bytes"],"R07")
        self.reject(("phases",1,"scratch","peak_bytes"),1,"R07")
        self.reject(("phases",1,"scratch","all_writes_in_scope"),False,"R07")
        self.reject(("phases",1,"scratch","inherited_writable_handle"),True,"R07")
        self.reject(("phases",2,"scratch","deleted_open_bytes"),1,"R07")
        self.reject(("phases",1,"scratch","inode_peak"),65,"R07")
        self.reject(("phases",1,"scratch","fd_peak"),33,"R07")

    def test_output_custody_and_separate_staging(self):
        for k,v in (("stdout_total",4097),("stderr_total",1),("staged_bytes",8193),
                    ("artifact_objects",1),("artifact_destination","OTHER"),("uncontrolled_copy",True)):
            self.reject(("phases",1,"output",k),v,"R08")
        self.reject(("phases",1,"control","attempt_scratch_current"),0,"R08")
        p=packet(); p["phases"][1]["control"]["scratch_peak"]=0
        p["phases"][1]["control"]["attempt_scratch_current"]=0; self.verdict(p,"R08")
        for k,v in (("receipt_digest","0"*64),("write_once",False),("readback_match",False),
                    ("identity_match",False),("artifact_objects",2),("artifact_bytes",len(RECEIPT)+1)):
            self.reject(("phases",2,"output",k),v,"R08")
        self.reject(("synthetic_receipt",),"other","R08")

    def test_external_teardown_and_failure_latch(self):
        for k in ("full_workload_stopped","no_remaining_handles","cleanup_verified","external_control_available"):
            self.reject(("phases",2,"teardown",k),False,"R09")
        for k in ("unrelated_signal","cleanup_uncertain"):
            self.reject(("phases",2,"teardown",k),True,"R09")
        p=packet(); p["phases"][1]["memory"]["peak"]=M["memory_bytes"]+1
        p["phases"][2]["teardown"]["cleanup_verified"]=False
        self.assertEqual(self.verdict(p,"R03")["matched_gates"],["R01","R02"])

    def test_no_unknown_evidence_or_wrong_types(self):
        for k in ("control","membership","memory","swap","tasks","cpu","scratch","output","teardown"):
            p=packet(); p["phases"][1][k]["unknown"]=1
            self.verdict(p, {"control":"R01","membership":"R02","memory":"R03","swap":"R04","tasks":"R05",
                            "cpu":"R06","scratch":"R07","output":"R08","teardown":"R09"}[k])
        self.reject(("phases",1,"tasks","current"),True,"R05")
        p=packet(); del p["phases"][2]["teardown"]["cleanup_verified"]; self.verdict(p,"R09")


if __name__ == "__main__":
    unittest.main()
