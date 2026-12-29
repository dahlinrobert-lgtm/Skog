"""Offline regression for sealed private host candidate, no GitHub execution."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
T = runpy.run_path(str(HERE / "pm035-offline-supervisor-host-01.py"))
G = T["guard"].__globals__
R = runpy.run_path(str(HERE / "pm035-offline-supervisor-host-01-render.py"))
SOURCES = {p:(HERE/p).read_bytes() for p in R["PINS"]}
WORKER = SOURCES["pm035-runtime-evidence-supervisor-worker.py"]
SUPERVISOR = SOURCES["pm035-runtime-evidence-supervisor-rehearsal.py"]
YAML = (HERE / "pm035-offline-supervisor-host-01.yml.txt").read_bytes()
HEAD = "a"*40
ENV = dict(T["GUARD"], PM_HEAD=HEAD, PM_WORKFLOW_SHA=HEAD,
           PM_CONFIRM="RUN-OFFLINE-SUPERVISOR:"+HEAD)


class Tests(unittest.TestCase):
    def assert_hold(self, report):
        self.assertEqual(report["decision"], "HOLD")
        for key in T["FALSE_FIELDS"] + ("system_trust_verified", "network_egress_verified",
                                       "whole_workload_enforced"):
            self.assertIs(report[key], False)
        self.assertEqual(report["actual_provider_requests"], 0)
        self.assertIsNone(report["actual_wire_bytes"])

    def test_exact_dispatch_guard(self):
        self.assertTrue(T["guard"](ENV))
        for key in ENV:
            invalid = dict(ENV, **{key: "wrong"})
            self.assertFalse(T["guard"](invalid), key)
            invalid = ENV.copy()
            del invalid[key]
            self.assertFalse(T["guard"](invalid), key)
        for key in ("PM_RUN", "PM_ATTEMPT"):
            self.assertFalse(T["guard"](dict(ENV, **{key:"2"})))
        self.assertFalse(T["guard"](dict(ENV, PM_CONFIRM="DO-NOT-RUN")))

    def test_rejected_guard_never_observes(self):
        with patch.dict(os.environ, {}, clear=True), patch.dict(G, {"observe":lambda *_: self.fail("observed")}):
            self.assertEqual(T["candidate"](WORKER,SUPERVISOR),2)

    def test_source_pins_before_host_observation(self):
        with patch.dict(G, {"census":lambda: self.fail("census")}):
            for w,s in [(WORKER+b" ",SUPERVISOR),(WORKER,SUPERVISOR+b" "),(b"",b"")]:
                with self.assertRaises(ValueError):
                    T["observe"](w,s)

    def test_cgroup_mount_and_finite_values_are_observation_only(self):
        fixture = {"/proc/self/cgroup":"0::/a/b\n",
                   "/proc/self/mountinfo":"1 2 0:27 / /sys/fs/cgroup ro - cgroup2 cgroup rw\n",
                   "/sys/fs/cgroup/a/b/memory.max":"268435456\n",
                   "/sys/fs/cgroup/a/b/memory.swap.max":"0\n",
                   "/sys/fs/cgroup/a/b/pids.max":"16\n"}
        o = T["census"](lambda p,*_: fixture.get(p))
        self.assertTrue(o["cgroup2_membership_parsed"] and o["cgroup2_root_mount_observed"])
        self.assertEqual(o["memory_max_observed"], 268435456)
        self.assertEqual(o["memory_swap_max_observed"], 0)
        self.assertEqual(o["pids_max_observed"], 16)
        self.assertFalse(o["dedicated_workload_enforced"])
        self.assertFalse(o["disk_quota_verified"])
        self.assertNotIn("/a/b",str(o))

    def test_mapped_or_ambiguous_cgroup_blocks_controller_reads(self):
        for member,mount in [("0::/../x\n","1 2 0:27 / /sys/fs/cgroup ro - cgroup2 cgroup rw"),
                             ("0::/a\n0::/b","1 2 0:27 / /sys/fs/cgroup ro - cgroup2 cgroup rw"),
                             ("0::/a","1 2 0:27 /other /sys/fs/cgroup ro - cgroup2 cgroup rw"),
                             ("0::/a",None)]:
            def read(path,*_):
                if path == "/proc/self/cgroup": return member
                if path == "/proc/self/mountinfo": return mount
                self.fail("unexpected controller read")
            o = T["census"](read)
            for k in ("memory_max_observed","memory_swap_max_observed","pids_max_observed"):
                self.assertIsNone(o[k])

    def test_controller_scalar_and_identity_sanitation(self):
        for v in ("-1","1 2","01","9999999999999999999999","123\n123",None):
            self.assertIsNone(T["scalar"](v))
        self.assertEqual(T["scalar"]("max\n"),"max")
        self.assertEqual(T["scalar"]("0\n"),0)
        self.assertIsNone(T["host_identity"]({"ImageVersion":"host/path/token","ImageOS":"other"})["image_version_observed"])
        self.assertEqual(T["host_identity"]({"ImageVersion":"20261229.1.0","ImageOS":"ubuntu24"})["image_version_observed"],"20261229.1.0")

    def test_unsupported_host_does_not_execute_worker(self):
        with patch.dict(G, {"actual_host":lambda: False}):
            report=T["observe"](WORKER,SUPERVISOR)
        self.assert_hold(report)
        self.assertEqual(report["modes"],[])
        self.assertEqual(report["transport_outcome"],"HOST_OBSERVATION_HOLD")

    def test_real_fixed_modes_and_synthetic_receipt(self):
        report=T["observe"](WORKER,SUPERVISOR)
        self.assert_hold(report)
        self.assertEqual(report["transport_outcome"],"OFFLINE_SUPERVISOR_OBSERVED_NO_RELEASE")
        self.assertEqual([x["mode"] for x in report["modes"]],list(T["MODES"]))
        self.assertTrue(all(x["matched"] is True for x in report["modes"]))
        self.assertLessEqual(len(T["receipt_bytes"](report)),T["MAX_RECEIPT"])
        self.assertEqual(json.loads(T["receipt_bytes"](report)),report)

    def test_first_failure_no_fallthrough(self):
        with patch.dict(G, {"check_case": lambda *_: False}):
            r=T["observe"](WORKER,SUPERVISOR)
        self.assert_hold(r)
        self.assertEqual(r["modes"],[{"mode":"OK","matched":False}])
        self.assertEqual(r["transport_outcome"],"HOST_OBSERVATION_HOLD")

    def test_wrong_exit_cleanup_or_provider_authority_rejected(self):
        s=runpy.run_path(str(HERE/"pm035-runtime-evidence-supervisor-rehearsal.py"))
        r=s["rehearse"](WORKER,"OK")
        self.assertTrue(T["check_case"]("OK",r))
        for key,val in (("child_reaped",False),("actual_provider_requests",1),
                        ("real_host_qualified",True),("actual_wire_bytes",0),
                        ("child_maxrss_kib",999999),("cleanup_elapsed_ms",1501),
                        ("stdout_bytes",225),("artifact_bytes",31),("exit_code",3)):
            self.assertFalse(T["check_case"]("OK",dict(r,**{key:val})),key)

    def test_exclusive_artifact_and_size(self):
        with tempfile.TemporaryDirectory() as d:
            raw=b"{}\n"
            p=T["write_receipt"](raw,d)
            self.assertEqual(p.read_bytes(),raw)
            self.assertEqual(p.stat().st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError):
                T["write_receipt"](raw,d)
            self.assertEqual(p.read_bytes(),raw)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                T["write_receipt"](b"x"*(T["MAX_RECEIPT"]+1),d)

    def test_symlink_artifact_denied(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"other"
            target.write_bytes(b"untouched")
            (Path(d)/T["FILE"]).symlink_to(target)
            with self.assertRaises(OSError):
                T["write_receipt"](b"x",d)
            self.assertEqual(target.read_bytes(),b"untouched")

    def test_exact_renderer_and_no_extra_sources(self):
        self.assertEqual(R["render"](SOURCES),YAML)
        for name in SOURCES:
            with self.assertRaises(ValueError):
                R["render"](dict(SOURCES,**{name:SOURCES[name]+b" "}))
        with self.assertRaises(ValueError):
            R["render"](dict(SOURCES,extra=b""))
        self.assertEqual(YAML.count(b"uses:"),1)
        self.assertNotIn(b"actions/checkout",YAML)
        self.assertIn(b"timeout-minutes: 3",YAML)
        self.assertIn(b"permissions: {}",YAML)

    def test_sealed_shell_with_simulated_local_dispatch(self):
        # Actual rendered shell/Python in local scratch; not a GitHub event.
        script=YAML.decode().split("        run: |\n",1)[1].split("      - name: Upload",1)[0]
        script="\n".join(line[10:] for line in script.splitlines())+"\n"
        self.assertEqual(subprocess.run(["bash","-n"],input=script,text=True,capture_output=True).returncode,0)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"output"
            out.touch(mode=0o600)
            env=dict(ENV,PATH=os.environ["PATH"],RUNNER_TEMP=d,GITHUB_OUTPUT=str(out))
            result=subprocess.run(["bash"],input=script,text=True,capture_output=True,env=env,timeout=50)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            report=json.loads((Path(d)/T["FILE"]).read_bytes())
            self.assert_hold(report)
            self.assertEqual(report["transport_outcome"],"OFFLINE_SUPERVISOR_OBSERVED_NO_RELEASE")
            self.assertIn("packaged=true",out.read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
