"""No-provider preflight: synthetic parser cases and actual local observation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import metadata_runner_preflight as p

RELEASE = 'ID=ubuntu\nVERSION_ID="24.04"\n'
STATUS = "NoNewPrivs:\t1\nSeccomp:\t2\nCapEff:\t0000000000000000\n"
V4 = "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
V6 = "0"*32+" 00 "+"0"*32+" 00 "+"0"*32+" 00000000 00000000 00000000 00000000 lo\n"

@unittest.skipUnless(sys.platform == "linux", "Linux-only candidate")
class RunnerTests(unittest.TestCase):
    def assert_hold(self, report):
        self.assertEqual(report["status"],"hold")
        for key in ("runner_identity_verified","runtime_trust_verified","dependency_closure_verified",
                    "process_isolation_verified","network_isolation_verified","hard_deadline_verified",
                    "network_bytes_verified","transport_verified","acquisition_authorized","execution_authorized"):
            self.assertIs(report[key],False)

    def fake(self, overrides=None, env=None):
        data = dict(release=RELEASE,status=STATUS,ipv4=V4,ipv6=V6)
        data.update(overrides or {})
        from types import SimpleNamespace
        with patch.object(p,"read_fixed",side_effect=lambda name:data[name]), \
             patch.object(p.os,"uname",return_value=SimpleNamespace(machine="x86_64")), \
             patch.object(p.os,"geteuid",return_value=1000), \
             patch.object(p.sys,"version_info",(3,12,16)), \
             patch.object(p.sys,"flags",SimpleNamespace(isolated=1,no_site=1,dont_write_bytecode=1,ignore_environment=1)), \
             patch.dict(os.environ,env or {},clear=True), \
             patch("socket.socket",side_effect=AssertionError), patch("subprocess.Popen",side_effect=AssertionError):
            return p.preflight()

    def test_all_indicators_match_still_hold(self):
        r=self.fake()
        self.assert_hold(r)
        self.assertEqual(r["observation_status"],"complete")
        self.assertTrue(r["candidate_indicators_match"])
        self.assertEqual(r["reason"],"independent_runner_evidence_required")

    def test_os_and_status_mismatch(self):
        for overrides in ({"release":"ID=debian\nVERSION_ID=12\n"},
                          {"status":STATUS.replace("NoNewPrivs:\t1","NoNewPrivs:\t0")},
                          {"status":STATUS.replace("CapEff:\t0000000000000000","CapEff:\t0000000000000001")},
                          {"status":STATUS.replace("Seccomp:\t2","Seccomp:\t0")}):
            r=self.fake(overrides)
            self.assert_hold(r)
            self.assertFalse(r["candidate_indicators_match"])
            self.assertEqual(r["reason"],"candidate_indicators_not_met")

    def test_environment_presence_not_values(self):
        for name in ("GITHUB_TOKEN","HTTPS_PROXY","PYTHONPATH","SSL_CERT_FILE"):
            r=self.fake(env={name:"PRIVATE_FIXTURE"})
            self.assert_hold(r)
            self.assertFalse(r["forbidden_env_names_absent"])
            self.assertNotIn("PRIVATE_FIXTURE",json.dumps(r))

    def test_routes_no_addresses_reported(self):
        r=self.fake({"ipv4":V4+"eth0 00000000 01020304 0003 0 0 0 00000000 0 0 0\n",
                     "ipv6":V6.replace(" lo"," eth0")})
        self.assert_hold(r)
        self.assertEqual(r["ipv4_nonloopback_routes"],1)
        self.assertEqual(r["ipv6_nonloopback_routes"],1)
        self.assertFalse(r["candidate_indicators_match"])
        self.assertNotIn("01020304",json.dumps(r))
        self.assertNotIn("eth0",json.dumps(r))

    def test_release_duplicate_or_missing(self):
        for raw in (RELEASE+"ID=ubuntu\n","ID=ubuntu\n",'ID="private value"\nVERSION_ID=24.04\n'):
            r=self.fake({"release":raw})
            self.assert_hold(r)
            self.assertEqual(r["observation_status"],"incomplete")

    def test_status_and_route_malformed(self):
        for overrides in ({"status":STATUS+"Seccomp: 2\n"},
                          {"status":STATUS.replace("Seccomp:\t2","Seccomp:\t9")},
                          {"ipv4":"malformed"},
                          {"ipv4":V4+"eth0 malformed\n"},
                          {"ipv6":"malformed"}):
            r=self.fake(overrides)
            self.assert_hold(r)
            self.assertEqual(r["observation_status"],"incomplete")

    def test_unavailable_sanitized(self):
        with patch.object(p,"read_fixed",side_effect=OSError("PRIVATE_FIXTURE")):
            r=p.preflight()
        self.assert_hold(r)
        self.assertEqual(r["reason"],"observation_unavailable")
        self.assertNotIn("PRIVATE_FIXTURE",json.dumps(r))

    def test_unknown_path_rejected(self):
        with patch.object(os,"open",side_effect=AssertionError):
            with self.assertRaisesRegex(p.PreflightHold,"file_scope"):
                p.read_fixed("arbitrary")

    def test_fixed_reader_byte_limit_and_close(self):
        from types import SimpleNamespace
        import stat
        with patch.object(p.os,"open",return_value=9) as opened, \
             patch.object(p.os,"fstat",return_value=SimpleNamespace(st_mode=stat.S_IFREG,st_size=0)), \
             patch.object(p.os,"read",side_effect=lambda fd,count:b"x"*count), \
             patch.object(p.os,"close") as closed:
            with self.assertRaisesRegex(p.PreflightHold,"file_bound"):
                p.read_fixed("release")
            self.assertEqual(opened.call_args.args[0],"/usr/lib/os-release")
            closed.assert_called_once_with(9)

    def test_fixed_reader_nonregular_refused(self):
        from types import SimpleNamespace
        import stat
        with patch.object(p.os,"open",return_value=9), \
             patch.object(p.os,"fstat",return_value=SimpleNamespace(st_mode=stat.S_IFIFO,st_size=0)), \
             patch.object(p.os,"read",side_effect=AssertionError), patch.object(p.os,"close") as closed:
            with self.assertRaisesRegex(p.PreflightHold,"file_type_or_size"):
                p.read_fixed("status")
            closed.assert_called_once_with(9)

    def test_actual_local_isolated_cli(self):
        file=Path(p.__file__).resolve()
        result=subprocess.run([sys.executable,"-I","-S","-B",str(file)],
                              env={"LANG":"C","LC_ALL":"C"},capture_output=True,timeout=10)
        self.assertEqual(result.returncode,0)
        self.assertEqual(result.stderr,b"")
        self.assertLess(len(result.stdout),4096)
        r=json.loads(result.stdout)
        self.assert_hold(r)
        self.assertTrue(r["isolated_flags_match"])
        self.assertTrue(r["forbidden_env_names_absent"])

    def test_cli_no_activation_arguments(self):
        file=Path(p.__file__).resolve()
        result=subprocess.run([sys.executable,"-I","-S","-B",str(file),"run"],
                              env={"LANG":"C","LC_ALL":"C"},capture_output=True,timeout=10)
        self.assertEqual(result.returncode,2)
        r=json.loads(result.stdout)
        self.assertEqual(r["status"],"hold")
        self.assertFalse(r["execution_authorized"])

if __name__ == "__main__":
    unittest.main()
