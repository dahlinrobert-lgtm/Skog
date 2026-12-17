"""Local config fixtures only; no source DNS, network or execution permission."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_egress_observation as obs
from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_plan_only as base

REV = "a"*40
ROUTE_HEADER = "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\n"
IPV6_ZERO = "0"*32
ROWS = {
    obs.FILES["ipv4"]: (ROUTE_HEADER+
      "private-interface 00000000 0100000A 0003 0 0 100 00000000 0 0 0\n").encode(),
    obs.FILES["ipv6"]: (f"{IPV6_ZERO} 00 {IPV6_ZERO} 00 {IPV6_ZERO} 00000000 00000000 00000000 00000001 eth0\n").encode(),
    obs.FILES["resolver"]: b"nameserver 127.0.0.53\nnameserver 10.1.2.3\nsearch private-domain.invalid\n",
    obs.FILES["nss"]: b"hosts: files dns resolve [!UNAVAIL=return]\n",
    obs.FILES["capabilities"]: b"Name:\tsecret-process\nCapEff:\t0000000000001000\n",
}


class ObservationTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard = patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def test_exact_local_census_redacts_identifiers(self):
        with patch.object(obs,"_read",side_effect=lambda path:ROWS[path]):
            result = obs.observe()
        self.assertEqual(result["ipv4"]["up_nonreject_default_entries"],1)
        self.assertEqual(result["ipv6"]["up_nonreject_unqualified_default_entries"],1)
        self.assertEqual(result["resolver"]["address_classes"]["loopback"],1)
        self.assertEqual(result["resolver"]["address_classes"]["other"],1)
        self.assertIs(result["nss"]["dns_token"],True)
        self.assertIs(result["capabilities"]["effective_cap_net_admin"],True)
        raw=json.dumps(result)
        for val in ("private-interface","0100000A","127.0.0.53","10.1.2.3","private-domain","secret-process"):
            self.assertNotIn(val,raw)

    def test_missing_and_malformed_files_unknown(self):
        for raw in (b"malformed\xff",b"x"*(obs.MAX_FILE+1)):
            with patch.object(obs,"_read",return_value=raw):
                self.assertTrue(all(x=={"status":"unknown"} for x in obs.observe().values()))
        with patch.object(obs,"_read",side_effect=OSError("secret")):
            self.assertTrue(all(x=={"status":"unknown"} for x in obs.observe().values()))

    def test_no_default_vs_unknown(self):
        self.assertEqual(obs._ipv4(ROUTE_HEADER)["up_nonreject_default_entries"],0)
        self.assertEqual(obs._ipv6("")["up_nonreject_unqualified_default_entries"],0)
        with self.assertRaises(ValueError):
            obs._ipv4("")

    def test_reject_and_down_default_not_counted(self):
        for flags in ("0201","0000"):
            row=f"eth0 00000000 0100000A {flags} 0 0 0 00000000 0 0 0\n"
            self.assertEqual(obs._ipv4(ROUTE_HEADER+row)["up_nonreject_default_entries"],0)

    def test_ipv6_reject_not_counted(self):
        row=f"{IPV6_ZERO} 00 {IPV6_ZERO} 00 {IPV6_ZERO} 0 0 0 00000201 eth0"
        self.assertEqual(obs._ipv6(row)["up_nonreject_unqualified_default_entries"],0)

    def test_resolver_classification_and_bad_address(self):
        result=obs._resolver("nameserver 1.1.1.1\nnameserver fe80::1\nnameserver ::1\n")
        self.assertEqual(result["address_classes"],{"global_unicast":1,"link_local":1,"loopback":1,"other":0})
        with self.assertRaises(ValueError):
            obs._resolver("nameserver hostname.invalid")

    def test_caps_not_admin_no_firewall_inference(self):
        self.assertFalse(obs._caps("CapEff:\t0000000000000000")["effective_cap_net_admin"])
        with self.assertRaises(ValueError):
            obs._caps("CapEff: bad")

    def env(self,root,temp):
        return {"REVIEW_PLAN_REVISION":REV,"REVIEW_PLAN_SHA256":base.sha256(gate.canonical_plan(REV)),
                "GITHUB_WORKFLOW_REF":f"{base.REPOSITORY}/{obs.WORKFLOW}@{base.REF}",
                "GITHUB_WORKFLOW_SHA":REV,"GITHUB_RUN_ID":"12","GITHUB_RUN_ATTEMPT":"1",
                "RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux","RUNNER_ARCH":"X64",
                "RUNNER_TEMP":str(temp)}

    def test_census_receipt_always_denies_execution(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";root.mkdir()
            temp=Path(td)/"runner";temp.mkdir()
            env=self.env(root,temp)
            with patch.object(obs,"_context",return_value=REV),patch.object(base,"verify_checkout"), \
                 patch.object(obs,"_read",side_effect=lambda path:ROWS[path]):
                digest=obs.generate(root,env)
            raw=(temp/obs.OUTPUT/"egress-observation.json").read_bytes()
            self.assertEqual(base.sha256(raw),digest)
            self.assertEqual((temp/obs.OUTPUT/"SHA256SUMS").read_text(),
                             digest+"  egress-observation.json\n")
            result=json.loads(raw)
            self.assertTrue(result["all_local_observations_available"])
            for key in ("dns_queries_performed","network_probes_performed","source_contact_performed",
                        "firewall_policy_verified","runner_egress_verified","same_host_for_future_run_verified",
                        "owner_approval_verified","execution_allowed","live_enabled","publication_allowed",
                        "plan_artifact_retrieved_by_this_job"):
                self.assertIs(result[key],False)

    def test_invalid_plan_rejected_before_observation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";root.mkdir()
            temp=Path(td)/"runner";temp.mkdir()
            env={**self.env(root,temp),"REVIEW_PLAN_SHA256":"b"*64}
            with patch.object(obs,"_context",return_value=REV),patch.object(obs,"observe") as probe:
                with self.assertRaises(gate.PilotRejected):
                    obs.generate(root,env)
                probe.assert_not_called()

    def test_live_candidate_rejected_before_observation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(obs,"_context",return_value=REV),patch.object(obs.live,"LIVE_ENABLED",True), \
                 patch.object(obs,"observe") as probe:
                with self.assertRaises(base.PlanOnlyRejected):
                    obs.generate(root,self.env(root,root))
                probe.assert_not_called()

    def test_wrong_workflow_ref_rejected(self):
        with self.assertRaises(base.PlanOnlyRejected):
            obs._context(Path("."),{"GITHUB_WORKFLOW_REF":"other"})

    def test_wrong_candidate_authority_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(obs,"_context",return_value=REV),patch.object(obs.live,"PORT",80), \
                 patch.object(obs,"observe") as probe:
                with self.assertRaisesRegex(base.PlanOnlyRejected,"candidate_authority_mismatch"):
                    obs.generate(root,self.env(root,root))
                probe.assert_not_called()

    def test_cli_clean_checkout_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";root.mkdir()
            temp=Path(td)/"runner";temp.mkdir()
            def git(*args):
                return subprocess.check_output(["git","-C",str(root),*args],text=True,
                                               stderr=subprocess.DEVNULL).strip()
            git("init","--quiet")
            git("config","user.email","fixture@example.invalid")
            git("config","user.name","Fixture")
            target=root/"scripts";target.mkdir()
            for name in ("rewetting_pilot_egress_observation.py","rewetting_pilot_plan_only.py",
                         "rewetting_pilot_gate.py","rewetting_live_exchange_candidate.py",
                         "rewetting_https_loopback.py","rewetting_bounded_transport.py",
                         "rewetting_collection_candidate.py","rewetting_publication_contract.py",
                         "collect_skogsstyrelsen_rewetting.py"):
                shutil.copyfile(Path(obs.__file__).parent/name,target/name)
            git("add","scripts");git("commit","-qm","fixture")
            revision=git("rev-parse","HEAD")
            env={**os.environ,**self.env(root,temp),"GITHUB_ACTIONS":"true",
                 "GITHUB_REPOSITORY":base.REPOSITORY,"GITHUB_EVENT_NAME":"workflow_dispatch",
                 "GITHUB_REF":base.REF,"GITHUB_SHA":revision,"GITHUB_WORKFLOW_SHA":revision,
                 "GITHUB_WORKSPACE":str(root)}
            result=subprocess.run([sys.executable,"-B","-E","-s","-m",
                                   "scripts.rewetting_pilot_egress_observation"],
                                  cwd=root,env=env,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            raw=(temp/obs.OUTPUT/"egress-observation.json").read_bytes()
            report=json.loads(raw)
            self.assertEqual(report["checkout_revision"],revision)
            self.assertEqual(report["declared_plan_revision"],REV)
            self.assertFalse(report["execution_allowed"])
            self.assertFalse(report["runner_egress_verified"])
            self.assertEqual(git("status","--porcelain"),"")

    def test_no_override_can_enable_execution(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"repo";root.mkdir()
            temp=Path(td)/"runner";temp.mkdir()
            env={**self.env(root,temp),"HTTPS_PROXY":"secret","LIVE_ENABLED":"true"}
            with patch.object(obs,"_context",return_value=REV),patch.object(base,"verify_checkout"), \
                 patch.object(obs,"_read",side_effect=OSError):
                obs.generate(root,env)
            raw=(temp/obs.OUTPUT/"egress-observation.json").read_bytes()
            result=json.loads(raw)
            self.assertTrue(result["environment_override_present"]["HTTPS_PROXY"])
            self.assertFalse(result["all_local_observations_available"])
            self.assertFalse(result["execution_allowed"])
            self.assertNotIn(b"secret",raw)


if __name__=="__main__":
    unittest.main()
